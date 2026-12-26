# SPDX-License-Identifier: AGPL-3.0-or-later
"""Fetch GitHub Actions runs and logs into ``.config/zfr/ci/``."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from ci_store import (
    CiError,
    excerpt_errors,
    is_failure_conclusion,
    load_status,
    merge_previous_flags,
    run_dir,
    save_status,
    write_text,
    errors_path,
)
from issues_github import github_repo_for

_WORKFLOW = "release-packages.yml"
_RUN_JSON = (
    "databaseId,conclusion,status,workflowName,url,headBranch,"
    "displayTitle,createdAt,updatedAt,event,name"
)
_VIEW_JSON = "jobs,conclusion,status,url,workflowName,displayTitle,event,headBranch"


def fetch_disabled() -> bool:
    raw = (os.environ.get("ZFR_CI_NO_FETCH") or "").strip().lower()
    return raw in {"1", "true", "yes", "on"}


def _gh(args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    if not shutil.which("gh"):
        raise CiError("gh CLI not found")
    proc = subprocess.run(
        ["gh", *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if check and proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "gh failed").strip()
        raise CiError(err)
    return proc


def list_runs(repo: str, *, limit: int = 8) -> list[dict[str, Any]]:
    cmd = [
        "run",
        "list",
        "-R",
        repo,
        "--limit",
        str(limit),
        "--json",
        _RUN_JSON,
        "--workflow",
        _WORKFLOW,
    ]
    proc = _gh(cmd, check=False)
    items = _parse_run_list(proc)
    if items:
        return items
    proc = _gh(
        [
            "run",
            "list",
            "-R",
            repo,
            "--limit",
            str(limit),
            "--json",
            _RUN_JSON,
        ]
    )
    return _parse_run_list(proc, require_ok=True)


def _parse_run_list(
    proc: subprocess.CompletedProcess[str],
    *,
    require_ok: bool = False,
) -> list[dict[str, Any]]:
    if proc.returncode != 0:
        if require_ok:
            err = (proc.stderr or proc.stdout or "gh run list failed").strip()
            raise CiError(err)
        return []
    try:
        raw = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError as exc:
        raise CiError(f"invalid gh run list JSON: {exc}") from exc
    if not isinstance(raw, list):
        raise CiError("gh run list did not return a JSON array")
    return [item for item in raw if isinstance(item, dict)]


def view_run(repo: str, run_id: int) -> dict[str, Any]:
    proc = _gh(
        [
            "run",
            "view",
            str(run_id),
            "-R",
            repo,
            "--json",
            _VIEW_JSON,
        ]
    )
    try:
        raw = json.loads(proc.stdout or "{}")
    except json.JSONDecodeError as exc:
        raise CiError(f"invalid gh run view JSON: {exc}") from exc
    if not isinstance(raw, dict):
        raise CiError("gh run view did not return a JSON object")
    return raw


def failed_log(repo: str, run_id: int) -> str:
    proc = _gh(
        ["run", "view", str(run_id), "-R", repo, "--log-failed"],
        check=False,
    )
    if proc.returncode == 0 and (proc.stdout or "").strip():
        return proc.stdout
    proc = _gh(
        ["run", "view", str(run_id), "-R", repo, "--log"],
        check=False,
    )
    if proc.returncode == 0:
        return proc.stdout or ""
    err = (proc.stderr or proc.stdout or "gh run view --log failed").strip()
    raise CiError(err)


def slim_jobs(jobs: Any) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for job in jobs or []:
        if not isinstance(job, dict):
            continue
        steps = []
        for step in job.get("steps") or []:
            if isinstance(step, dict):
                steps.append(
                    {
                        "name": step.get("name"),
                        "conclusion": step.get("conclusion"),
                    }
                )
        out.append(
            {
                "name": job.get("name"),
                "conclusion": job.get("conclusion"),
                "steps": steps,
            }
        )
    return out


def _jobs_text(view: dict[str, Any]) -> str:
    parts: list[str] = []
    for job in view.get("jobs") or []:
        if not isinstance(job, dict):
            continue
        name = str(job.get("name") or "")
        conclusion = str(job.get("conclusion") or "")
        parts.append(f"job {name}: {conclusion}")
        for step in job.get("steps") or []:
            if not isinstance(step, dict):
                continue
            parts.append(
                f"  step {step.get('name') or ''}: {step.get('conclusion') or ''}"
            )
    return "\n".join(parts)


def fetch_and_store(
    start: Path | None = None,
    *,
    limit: int = 8,
    quiet: bool = False,
) -> dict[str, Any]:
    """Download recent Actions runs and failed logs into the project store."""
    del quiet
    repo = github_repo_for(start)
    if not repo:
        raise CiError("cannot resolve GitHub owner/name for this project")
    previous = load_status(start)
    runs = list_runs(repo, limit=limit)
    failures: list[dict[str, Any]] = []
    error_blobs: list[str] = []
    stored_runs: list[dict[str, Any]] = []
    for run in runs:
        run_id = int(run.get("databaseId") or run.get("id") or 0)
        if not run_id:
            continue
        stored_runs.append(run)
        dest = run_dir(start, run_id)
        write_text(dest / "meta.json", json.dumps(run, ensure_ascii=False, indent=2) + "\n")
        conclusion = str(run.get("conclusion") or "")
        status = str(run.get("status") or "")
        if status and status.lower() != "completed":
            continue
        if not is_failure_conclusion(conclusion):
            continue
        view = view_run(repo, run_id)
        write_text(dest / "jobs.json", json.dumps(view, ensure_ascii=False, indent=2) + "\n")
        try:
            log = failed_log(repo, run_id)
        except CiError:
            log = ""
        write_text(dest / "failed.log", log)
        jobs_blob = _jobs_text(view)
        excerpt = excerpt_errors("\n".join(p for p in (jobs_blob, log) if p))
        write_text(dest / "errors.txt", excerpt + ("\n" if excerpt else ""))
        workflow = str(
            run.get("workflowName") or view.get("workflowName") or run.get("name") or ""
        )
        item = {
            "run_id": run_id,
            "conclusion": conclusion,
            "status": status,
            "workflow": workflow,
            "title": str(run.get("displayTitle") or view.get("displayTitle") or ""),
            "url": str(run.get("url") or view.get("url") or ""),
            "event": str(run.get("event") or view.get("event") or ""),
            "jobs": slim_jobs(view.get("jobs") or []),
            "errors": excerpt,
            "log_path": str(dest / "failed.log"),
            "jobs_path": str(dest / "jobs.json"),
            "common_ci": False,
            "local_ok": None,
            "reported": False,
            "handled": False,
        }
        failures.append(item)
        header = f"run {run_id} {workflow} {conclusion} {item['url']}".strip()
        error_blobs.append(header + "\n" + (excerpt or log or jobs_blob))
    failures = merge_previous_flags(previous, failures)
    from ci_store import _now

    data = {
        "fetched_at": _now(),
        "repo": repo,
        "runs": stored_runs,
        "failures": failures,
    }
    save_status(start, data)
    blob = "\n\n".join(error_blobs).rstrip()
    write_text(errors_path(start), blob + ("\n" if blob else ""))
    write_text(
        Path(errors_path(start).parent / "runs.json"),
        json.dumps(stored_runs, ensure_ascii=False, indent=2) + "\n",
    )
    return data
