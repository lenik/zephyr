# SPDX-License-Identifier: AGPL-3.0-or-later
"""GitHub issues access, optional push/pull, and ``-r/--repo`` resolution."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from issues_store import IssuesError, issues_db_path, upsert_github_issue
from lib import _is_zfr_cli_package, _is_zfr_meta_repo, pkgdatadir
from shape import resolve_layout

_GH_REMOTE = re.compile(
    r"(?:github\.com[:/]|github\.com/)(?P<owner>[^/]+)/(?P<repo>[^/.]+)(?:\.git)?/?$",
    re.I,
)
_GH_HOME = re.compile(
    r"https?://github\.com/(?P<owner>[^/]+)/(?P<repo>[^/#?]+)",
    re.I,
)

ZEPHYR_SOURCE_REL = Path("tasks") / "cursor" / "zephyr"


def sync_disabled() -> bool:
    raw = (os.environ.get("ZFR_ISSUES_NO_SYNC") or "").strip().lower()
    return raw in {"1", "true", "yes", "on"}


def local_zephyr_source() -> Path | None:
    """Canonical local zephyr checkout, if present."""
    override = (os.environ.get("ZFR_ZEPHYR_SOURCE") or "").strip()
    cand = Path(override).expanduser() if override else Path.home() / ZEPHYR_SOURCE_REL
    if _looks_like_zephyr_source(cand):
        return cand.resolve()
    return None


def _looks_like_zephyr_source(path: Path) -> bool:
    if not path.is_dir():
        return False
    nested = path / "zfr"
    return _is_zfr_cli_package(path) or (
        _is_zfr_meta_repo(path) and _is_zfr_cli_package(nested)
    )


def is_zephyr_self_project(start: Path | None = None) -> bool:
    layout = resolve_layout(start)
    if _is_zfr_cli_package(layout.packagedir) or _is_zfr_cli_package(layout.repodir):
        return True
    nested = layout.repodir / "zfr"
    return _is_zfr_meta_repo(layout.repodir) and _is_zfr_cli_package(nested)


def github_repo_for(start: Path | None = None) -> str | None:
    """``owner/name`` for *start*'s git remote or debian Homepage."""
    layout = resolve_layout(start)
    for root in (layout.repodir, layout.packagedir):
        repo = _repo_from_git(root) or _repo_from_homepage(root)
        if repo:
            return repo
    return None


def zephyr_github_repo() -> str | None:
    override = (os.environ.get("ZFR_ZEPHYR_GITHUB") or "").strip()
    if override and "/" in override:
        return override
    src = local_zephyr_source()
    if src is not None:
        repo = _repo_from_git(src) or _repo_from_homepage(src / "zfr") or _repo_from_homepage(src)
        if repo:
            return repo
    share = pkgdatadir()
    for root in (share, share / "zfr", share.parent):
        repo = _repo_from_git(root) or _repo_from_homepage(root)
        if repo:
            return repo
    return None


def github_login() -> str:
    override = (os.environ.get("ZFR_GITHUB_LOGIN") or "").strip()
    if override:
        return override
    if not shutil.which("gh"):
        return ""
    proc = _gh(["api", "user", "--jq", ".login"], check=False)
    if proc.returncode != 0:
        return ""
    return (proc.stdout or "").strip()


def is_zephyr_owner() -> bool:
    flag = (os.environ.get("ZFR_ZEPHYR_OWNER") or "").strip().lower()
    if flag in {"1", "true", "yes", "on"}:
        return True
    if flag in {"0", "false", "no", "off"}:
        return False
    repo = zephyr_github_repo()
    login = github_login()
    if not repo or not login:
        return False
    owner = repo.split("/", 1)[0]
    return login.lower() == owner.lower()


def resolve_repo_arg(raw: str | None, start: Path | None = None) -> str | None:
    """Return ``owner/name`` for ``-r/--repo``, or None for the local store."""
    text = (raw or "").strip()
    if not text:
        return None
    if text.lower() in {"zephyr", "zfr"}:
        repo = zephyr_github_repo()
        if not repo:
            raise IssuesError("cannot resolve the zephyr GitHub repository")
        return repo
    if "/" in text:
        owner, name = text.split("/", 1)
        if owner.strip() and name.strip() and "/" not in name:
            return f"{owner.strip()}/{name.strip()}"
        raise IssuesError(f"invalid --repo {raw!r} (want zephyr or owner/name)")
    current = github_repo_for(start)
    if current and current.split("/", 1)[-1].lower() == text.lower():
        return current
    raise IssuesError(f"invalid --repo {raw!r} (want zephyr or owner/name)")


def pull_github_issues(
    start: Path | None = None,
    *,
    repo: str | None = None,
) -> int:
    """Copy GitHub issues into the local SQLite store. Returns upsert count."""
    dest = repo or github_repo_for(start)
    if not dest:
        raise IssuesError("cannot resolve GitHub repository for pull")
    if not shutil.which("gh"):
        raise IssuesError("gh CLI not found")
    items = fetch_github_issues(dest)
    db = issues_db_path(start)
    n = 0
    for item in items:
        upsert_github_issue(
            db,
            github_repo=dest,
            github_number=int(item["number"]),
            title=str(item.get("title") or ""),
            body=str(item.get("body") or ""),
            state=str(item.get("state") or "open"),
            labels=_label_names(item.get("labels")),
            created_at=str(item.get("created_at") or ""),
            updated_at=str(item.get("updated_at") or ""),
            closed_at=item.get("closed_at"),
            comments=item.get("comments") or [],
        )
        n += 1
    return n


def push_github_issues(
    start: Path | None = None,
    *,
    repo: str | None = None,
) -> dict[str, int]:
    """Create or close GitHub issues to match the local SQLite store."""
    from issues_store import bind_github_issue, list_issues

    dest = repo or github_repo_for(start)
    if not dest:
        raise IssuesError("cannot resolve GitHub repository for push")
    if not shutil.which("gh"):
        raise IssuesError("gh CLI not found")
    db = issues_db_path(start)
    created = 0
    closed = 0
    for item in list_issues(db, state="all", limit=0):
        gh_repo = str(item.get("github_repo") or "")
        gh_num = item.get("github_number")
        if not gh_num:
            remote = create_github_issue(
                dest,
                title=str(item.get("title") or ""),
                body=str(item.get("body") or ""),
                labels=list(item.get("labels") or []),
            )
            bind_github_issue(
                db,
                int(item["number"]),
                github_number=int(remote["number"]),
                github_repo=dest,
            )
            created += 1
            gh_num = int(remote["number"])
            gh_repo = dest
            if str(item.get("state") or "") == "closed":
                close_github_issue(gh_repo, int(gh_num))
                closed += 1
            continue
        if gh_repo and gh_repo != dest:
            continue
        if str(item.get("state") or "") == "closed":
            try:
                remote = view_github_issue(gh_repo or dest, int(gh_num))
            except IssuesError:
                continue
            if str(remote.get("state") or "") != "closed":
                close_github_issue(gh_repo or dest, int(gh_num))
                closed += 1
    return {"created": created, "closed": closed}


def maybe_sync_github_issues(
    start: Path | None = None,
    *,
    quiet: bool = False,
    force: bool = False,
) -> int:
    """Deprecated automatic merge; kept for callers. No-op unless *force*."""
    del quiet
    if not force:
        return 0
    try:
        return pull_github_issues(start)
    except IssuesError:
        return 0


def fetch_github_issues(repo: str, *, state: str = "all") -> list[dict[str, Any]]:
    proc = _gh(
        [
            "issue",
            "list",
            "-R",
            repo,
            "--state",
            state if state in {"open", "closed", "all"} else "all",
            "--limit",
            "1000",
            "--json",
            "number,title,body,state,labels,createdAt,updatedAt,closedAt,comments",
        ]
    )
    try:
        raw = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError as exc:
        raise IssuesError(f"invalid gh issue list JSON: {exc}") from exc
    if not isinstance(raw, list):
        raise IssuesError("gh issue list did not return a JSON array")
    return [_normalize_issue(item) for item in raw if isinstance(item, dict)]


def create_github_issue(
    repo: str,
    *,
    title: str,
    body: str,
    labels: list[str] | None = None,
) -> dict[str, Any]:
    cmd = ["issue", "create", "-R", repo, "--title", title, "--body", body or ""]
    for label in labels or []:
        name = str(label).strip()
        if not name:
            continue
        # gh refuses --label when the repo has never defined that label.
        _gh(
            ["label", "create", name, "-R", repo, "--force", "--color", "ededed"],
            check=False,
        )
        cmd.extend(["--label", name])
    proc = _gh(cmd)
    url = (proc.stdout or "").strip().splitlines()[-1] if proc.stdout else ""
    number = _number_from_url(url)
    if number is None:
        raise IssuesError(f"gh issue create did not return an issue URL: {url!r}")
    viewed = view_github_issue(repo, number)
    viewed["url"] = url or viewed.get("url")
    return viewed


def view_github_issue(repo: str, number: int) -> dict[str, Any]:
    proc = _gh(
        [
            "issue",
            "view",
            str(number),
            "-R",
            repo,
            "--json",
            "number,title,body,state,labels,createdAt,updatedAt,closedAt,comments,url",
        ]
    )
    try:
        raw = json.loads(proc.stdout or "{}")
    except json.JSONDecodeError as exc:
        raise IssuesError(f"invalid gh issue view JSON: {exc}") from exc
    if not isinstance(raw, dict):
        raise IssuesError("gh issue view did not return a JSON object")
    issue = _normalize_issue(raw)
    issue["github_number"] = issue["number"]
    issue["github_repo"] = repo
    issue["url"] = str(raw.get("url") or f"https://github.com/{repo}/issues/{number}")
    return issue


def close_github_issue(repo: str, number: int, *, comment: str = "") -> None:
    cmd = ["issue", "close", str(number), "-R", repo]
    if comment.strip():
        cmd.extend(["--comment", comment.strip()])
    _gh(cmd)


def comment_github_issue(repo: str, number: int, body: str) -> None:
    _gh(["issue", "comment", str(number), "-R", repo, "--body", body])


def _normalize_issue(item: dict[str, Any]) -> dict[str, Any]:
    comments_in = item.get("comments") or []
    comments: list[dict[str, Any]] = []
    if isinstance(comments_in, list):
        for raw in comments_in:
            if not isinstance(raw, dict):
                continue
            author = raw.get("author")
            if isinstance(author, dict):
                who = str(author.get("login") or author.get("name") or "")
            else:
                who = str(author or "")
            comments.append(
                {
                    "author": who,
                    "body": str(raw.get("body") or ""),
                    "created_at": str(raw.get("createdAt") or raw.get("created_at") or ""),
                }
            )
    state = str(item.get("state") or "open").lower()
    if state == "closed":
        state = "closed"
    else:
        state = "open"
    return {
        "number": int(item.get("number") or 0),
        "title": str(item.get("title") or ""),
        "body": str(item.get("body") or ""),
        "state": state,
        "labels": _label_names(item.get("labels")),
        "created_at": str(item.get("createdAt") or item.get("created_at") or ""),
        "updated_at": str(item.get("updatedAt") or item.get("updated_at") or ""),
        "closed_at": item.get("closedAt") or item.get("closed_at"),
        "comments": comments,
    }


def filter_github_issues(
    issues: list[dict[str, Any]],
    *,
    state: str = "open",
    limit: int = 30,
    labels: list[str] | None = None,
    search: str = "",
) -> list[dict[str, Any]]:
    want = [x.strip() for x in (labels or []) if x.strip()]
    needle = (search or "").strip().lower()
    out: list[dict[str, Any]] = []
    for issue in issues:
        st = str(issue.get("state") or "open").lower()
        if state and state != "all" and st != state:
            continue
        if needle:
            blob = f"{issue.get('title') or ''} {issue.get('body') or ''}".lower()
            if needle not in blob:
                continue
        have = list(issue.get("labels") or [])
        if want and not all(lbl in have for lbl in want):
            continue
        out.append(issue)
        if limit and limit > 0 and len(out) >= int(limit):
            break
    return out


def open_github_issues(repo: str) -> list[dict[str, Any]]:
    return fetch_github_issues(repo, state="open")


def _label_names(labels: Any) -> list[str]:
    names: list[str] = []
    if not isinstance(labels, list):
        return names
    for item in labels:
        if isinstance(item, dict):
            name = str(item.get("name") or "").strip()
        else:
            name = str(item).strip()
        if name:
            names.append(name)
    return names


def _repo_from_git(root: Path) -> str | None:
    try:
        url = subprocess.check_output(
            ["git", "-C", str(root), "remote", "get-url", "origin"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    match = _GH_REMOTE.search(url.replace("ssh://git@", "git@"))
    if not match:
        return None
    return f"{match.group('owner')}/{match.group('repo')}"


def _repo_from_homepage(root: Path) -> str | None:
    control = root / "debian" / "control"
    if not control.is_file():
        return None
    text = control.read_text(encoding="utf-8", errors="ignore")
    for line in text.splitlines():
        if line.lower().startswith("homepage:"):
            match = _GH_HOME.search(line.split(":", 1)[1].strip())
            if match:
                return f"{match.group('owner')}/{match.group('repo')}"
    return None


def _number_from_url(url: str) -> int | None:
    match = re.search(r"/issues/(\d+)\s*$", url.strip())
    if not match:
        return None
    return int(match.group(1))


def _gh(args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    if not shutil.which("gh"):
        raise IssuesError("gh CLI not found")
    proc = subprocess.run(
        ["gh", *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if check and proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "gh failed").strip()
        raise IssuesError(err)
    return proc
