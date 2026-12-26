# SPDX-License-Identifier: AGPL-3.0-or-later
"""On-disk store for GitHub Actions runs under ``.config/zfr/ci/``."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from shape import resolve_layout

CI_DIR_REL = Path(".config") / "zfr" / "ci"
STATUS_NAME = "status.json"
ERRORS_NAME = "errors.txt"
FAILURE_CONCLUSIONS = frozenset(
    {
        "failure",
        "cancelled",
        "timed_out",
        "startup_failure",
        "action_required",
    }
)
ERROR_EXCERPT_LIMIT = 8000


class CiError(Exception):
    """User-facing failure fetching or reading GitHub Actions results."""


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def repo_root(start: Path | None = None) -> Path:
    layout = resolve_layout(start)
    return layout.repodir if layout.repodir else layout.packagedir


def ci_dir(start: Path | None = None) -> Path:
    """Actions cache directory at the git/meta *repodir*."""
    return repo_root(start) / CI_DIR_REL


def status_path(start: Path | None = None) -> Path:
    return ci_dir(start) / STATUS_NAME


def errors_path(start: Path | None = None) -> Path:
    return ci_dir(start) / ERRORS_NAME


def run_dir(start: Path | None, run_id: int | str) -> Path:
    return ci_dir(start) / "runs" / str(run_id)


def has_ci_scaffold(start: Path | None = None) -> bool:
    """True when the tree has the shipped Actions workflow or ``scripts/ci``."""
    layout = resolve_layout(start)
    for root in (layout.repodir, layout.packagedir):
        if (root / ".github" / "workflows" / "release-packages.yml").is_file():
            return True
        if (root / "scripts" / "ci" / "build-deb.sh").is_file():
            return True
    return False


def empty_status() -> dict[str, Any]:
    return {
        "fetched_at": "",
        "repo": "",
        "runs": [],
        "failures": [],
    }


def load_status(start: Path | None = None) -> dict[str, Any]:
    path = status_path(start)
    if not path.is_file():
        return empty_status()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CiError(f"invalid CI status {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise CiError(f"invalid CI status {path}: expected an object")
    data = empty_status()
    data.update(raw)
    if not isinstance(data.get("runs"), list):
        data["runs"] = []
    if not isinstance(data.get("failures"), list):
        data["failures"] = []
    return data


def save_status(start: Path | None, data: dict[str, Any]) -> Path:
    dest = ci_dir(start)
    dest.mkdir(parents=True, exist_ok=True)
    path = status_path(start)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def excerpt_errors(text: str, *, limit: int = ERROR_EXCERPT_LIMIT) -> str:
    blob = (text or "").strip()
    if not blob:
        return ""
    lines = blob.splitlines()
    interesting = [
        line
        for line in lines
        if any(
            token in line.lower()
            for token in ("error", "fail", "fatal", "traceback", "exception")
        )
    ]
    chosen = interesting[-40:] if interesting else lines[-40:]
    out = "\n".join(chosen).strip()
    if len(out) > limit:
        out = out[-limit:]
    return out


def is_failure_conclusion(conclusion: str | None) -> bool:
    return (conclusion or "").strip().lower() in FAILURE_CONCLUSIONS


def failure_is_handled(item: dict[str, Any]) -> bool:
    if item.get("handled"):
        return True
    return bool(item.get("common_ci") and item.get("reported"))


def latest_completed_run(status: dict[str, Any]) -> dict[str, Any] | None:
    """Newest completed run; ``gh run list`` is newest-first."""
    for run in status.get("runs") or []:
        if not isinstance(run, dict):
            continue
        state = str(run.get("status") or "completed").strip().lower()
        if state in {"", "completed"}:
            return run
    return None


def pending_failures(
    status: dict[str, Any] | None = None,
    start: Path | None = None,
) -> list[dict[str, Any]]:
    """Unhandled failure of the latest completed run (older runs stay archived)."""
    data = status if status is not None else load_status(start)
    latest = latest_completed_run(data)
    latest_id = 0
    if latest is not None:
        latest_id = int(latest.get("databaseId") or latest.get("id") or 0)
        if latest_id and not is_failure_conclusion(str(latest.get("conclusion") or "")):
            return []
    out: list[dict[str, Any]] = []
    for item in data.get("failures") or []:
        if not isinstance(item, dict) or failure_is_handled(item):
            continue
        run_id = int(item.get("run_id") or 0)
        if latest_id and run_id != latest_id:
            continue
        out.append(item)
    return out


def find_failure(status: dict[str, Any], run_id: int) -> dict[str, Any] | None:
    for item in status.get("failures") or []:
        if isinstance(item, dict) and int(item.get("run_id") or 0) == run_id:
            return item
    return None


def mark_handled(start: Path | None, run_id: int) -> dict[str, Any]:
    status = load_status(start)
    item = find_failure(status, run_id)
    if item is None:
        raise CiError(f"CI run {run_id} is not a stored failure")
    item["handled"] = True
    item["handled_at"] = _now()
    save_status(start, status)
    return item


def mark_reported(
    start: Path | None,
    run_id: int,
    *,
    report: dict[str, Any] | None = None,
) -> dict[str, Any]:
    status = load_status(start)
    item = find_failure(status, run_id)
    if item is None:
        raise CiError(f"CI run {run_id} is not a stored failure")
    item["reported"] = True
    item["reported_at"] = _now()
    if report:
        item["report"] = report
    save_status(start, status)
    return item


def merge_previous_flags(
    previous: dict[str, Any],
    failures: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Keep handled/reported flags when the same run is fetched again."""
    old = {
        int(item.get("run_id") or 0): item
        for item in previous.get("failures") or []
        if isinstance(item, dict)
    }
    merged: list[dict[str, Any]] = []
    for item in failures:
        prev = old.get(int(item.get("run_id") or 0))
        if prev:
            for key in ("handled", "handled_at", "reported", "reported_at", "report", "local_ok"):
                if key in prev and key not in item:
                    item[key] = prev[key]
                elif key in prev and item.get(key) in (None, False, ""):
                    item[key] = prev[key]
        merged.append(item)
    return merged
