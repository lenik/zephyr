# SPDX-License-Identifier: AGPL-3.0-or-later
"""Classify GitHub Actions failures, probe the local build, report common CI."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from ci_github import fetch_and_store, fetch_disabled
from ci_store import (
    CiError,
    load_status,
    pending_failures,
    repo_root,
    save_status,
)
from issues_store import IssuesError
from lint.ci import _REQUIRED_SCRIPTS

COMMON_MARKERS = (
    "scripts/ci/",
    "scripts\\ci\\",
    ".github/workflows",
    "release-packages.yml",
    "overlay ci scripts",
    "apply ci script overlay",
    "install_templates.py",
    *_REQUIRED_SCRIPTS,
    "scripts/ci/fetch-dep.sh",
    "scripts/ci/filter-build-depends.py",
    "scripts/ci/patch-py39-aliases.py",
    "scripts/ci/deps.conf.example",
)


def is_common_ci_text(*parts: str) -> bool:
    blob = "\n".join(p for p in parts if p).lower()
    if not blob:
        return False
    for marker in COMMON_MARKERS:
        if marker.lower() in blob:
            return True
    return False


def _jobs_blob(item: dict[str, Any]) -> str:
    jobs = item.get("jobs") or []
    jobs_path = item.get("jobs_path")
    if (not jobs) and jobs_path:
        path = Path(str(jobs_path))
        if path.is_file():
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    jobs = raw.get("jobs") or []
            except (OSError, ValueError):
                jobs = []
    parts: list[str] = []
    for job in jobs:
        if not isinstance(job, dict):
            continue
        parts.append(str(job.get("name") or ""))
        for step in job.get("steps") or []:
            if isinstance(step, dict):
                parts.append(str(step.get("name") or ""))
    return "\n".join(parts)


def classify_failure(item: dict[str, Any]) -> bool:
    log = ""
    log_path = item.get("log_path")
    if log_path:
        path = Path(str(log_path))
        if path.is_file():
            try:
                log = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                log = ""
    return is_common_ci_text(
        str(item.get("workflow") or ""),
        str(item.get("title") or ""),
        str(item.get("errors") or ""),
        _jobs_blob(item),
        log,
    )


def local_build_ok(projectdir: Path) -> bool:
    """True when a local compile succeeds (override with ``ZFR_CI_LOCAL_OK``)."""
    override = (os.environ.get("ZFR_CI_LOCAL_OK") or "").strip().lower()
    if override in {"1", "true", "yes", "on"}:
        return True
    if override in {"0", "false", "no", "off"}:
        return False
    custom = (os.environ.get("ZFR_CI_LOCAL_CMD") or "").strip()
    timeout_raw = (os.environ.get("ZFR_CI_BUILD_TIMEOUT") or "600").strip()
    try:
        timeout = max(1, int(timeout_raw))
    except ValueError:
        timeout = 600
    if custom:
        proc = subprocess.run(
            custom,
            shell=True,
            cwd=projectdir,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return proc.returncode == 0
    zfr = Path(__file__).resolve().parent / "zfr"
    proc = subprocess.run(
        [sys.executable, str(zfr), "build", "-C", str(projectdir)],
        cwd=projectdir,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    return proc.returncode == 0


def _report_body(item: dict[str, Any], *, repo: str) -> str:
    lines = [
        "GitHub Actions failed in common CI scripts copied from the zephyr template.",
        f"Repository: {repo or '(unknown)'}",
        f"Workflow: {item.get('workflow') or ''}",
        f"Run: {item.get('run_id')} ({item.get('conclusion')})",
        f"URL: {item.get('url') or ''}",
        "",
        "Local `zfr build` succeeded, so this looks like a shared CI / template issue.",
        "",
        str(item.get("errors") or "(no error excerpt)"),
    ]
    return "\n".join(lines).strip() + "\n"


def file_common_ci_report(
    start: Path | None,
    item: dict[str, Any],
    *,
    repo: str = "",
) -> dict[str, Any]:
    """File the common CI failure against zephyr (``zfr report`` destination)."""
    title = (
        f"CI common scripts failed: {item.get('workflow') or 'workflow'} "
        f"run {item.get('run_id')}"
    )
    body = _report_body(item, repo=repo)
    labels = ["ci"]
    from issues_report import file_on_zephyr

    try:
        return file_on_zephyr(start, title=title, body=body, labels=labels)
    except IssuesError as exc:
        raise CiError(str(exc)) from exc


def classify_and_report(
    start: Path | None = None,
    *,
    report: bool = True,
) -> dict[str, Any]:
    """Mark common-CI failures and report those with a clean local build."""
    status = load_status(start)
    layout_root = repo_root(start)
    pending_ids = {
        int(item.get("run_id") or 0) for item in pending_failures(status)
    }
    changed = False
    for item in status.get("failures") or []:
        if not isinstance(item, dict):
            continue
        common = classify_failure(item)
        if item.get("common_ci") != common:
            item["common_ci"] = common
            changed = True
        if int(item.get("run_id") or 0) not in pending_ids:
            continue
        if not common or item.get("handled") or item.get("reported"):
            continue
        if not report:
            continue
        if item.get("local_ok") is None:
            item["local_ok"] = local_build_ok(layout_root)
            changed = True
        if not item.get("local_ok"):
            continue
        created = file_common_ci_report(
            start, item, repo=str(status.get("repo") or "")
        )
        item["reported"] = True
        item["report"] = {
            "destination": created.get("destination"),
            "number": created.get("number") or created.get("github_number"),
            "url": created.get("url") or "",
        }
        changed = True
    if changed:
        save_status(start, status)
    return status


def run_ci_check(
    start: Path | None = None,
    *,
    fetch: bool = True,
    report: bool = True,
    limit: int = 8,
    quiet: bool = False,
) -> dict[str, Any]:
    """Fetch (optional), classify, maybe report, return status."""
    if fetch and not fetch_disabled():
        try:
            fetch_and_store(start, limit=limit, quiet=quiet)
        except CiError:
            if not load_status(start).get("fetched_at"):
                raise
    return classify_and_report(start, report=report)


def unhandled_ci_failures(start: Path | None = None) -> list[dict[str, Any]]:
    return pending_failures(start=start)
