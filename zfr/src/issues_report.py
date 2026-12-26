# SPDX-License-Identifier: AGPL-3.0-or-later
"""Report filing and GitHub-backed ``zfr issues -r/--repo`` actions."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any

from i18n import _
from issues_fmt import format_issue_list, format_issue_view, read_issue_body as _read_body
from issues_github import (
    close_github_issue,
    comment_github_issue,
    create_github_issue,
    fetch_github_issues,
    filter_github_issues,
    is_zephyr_self_project,
    local_zephyr_source,
    sync_disabled,
    view_github_issue,
    zephyr_github_repo,
)
from issues_store import IssuesError, create_issue, issues_db_path


def _print_created(args: argparse.Namespace, created: dict[str, Any]) -> None:
    if getattr(args, "json", False):
        sys.stdout.write(json.dumps(created, ensure_ascii=False, indent=2) + "\n")
        return
    url = created.get("url")
    if url:
        sys.stdout.write(_("created %(url)s") % {"url": url} + "\n")
        return
    sys.stdout.write(_("created #%(num)s") % {"num": created.get("number")} + "\n")


def file_on_zephyr(
    start: Path | None,
    *,
    title: str,
    body: str,
    labels: list[str] | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """File an issue on zephyr: GitHub when possible, else local zephyr SQLite."""
    labels = list(labels or [])
    dest_repo = zephyr_github_repo()
    use_github = bool(dest_repo and shutil.which("gh") and not sync_disabled())
    if dry_run:
        preview: dict[str, Any] = {
            "title": title,
            "body": body,
            "labels": labels,
            "dry_run": True,
            "github_repo": dest_repo or "",
            "destination": "github" if use_github else "sqlite",
        }
        if not use_github:
            src = local_zephyr_source()
            if src is None and is_zephyr_self_project(start):
                src = start
            if src is not None:
                preview["db"] = str(issues_db_path(src))
        return preview
    if use_github:
        if not dest_repo:
            raise IssuesError(_("cannot resolve the zephyr GitHub repository"))
        created = create_github_issue(
            dest_repo, title=title, body=body, labels=labels
        )
        created["destination"] = "github"
        return created
    src = local_zephyr_source()
    if src is None and is_zephyr_self_project(start):
        src = start
    if src is None:
        raise IssuesError(
            _("cannot file on zephyr: gh unavailable and no local zephyr source")
        )
    db = issues_db_path(src)
    created = create_issue(db, title=title, body=body, labels=labels)
    created["destination"] = "zephyr-sqlite"
    created["db"] = str(db)
    return created


def run_github_query(
    args: argparse.Namespace,
    repo: str,
    action: str,
    rest: list[str],
    *,
    parse_number,
    maybe_hint,
    pending_hint: str,
) -> int:
    if action in {"view", "show"}:
        if not rest:
            print(_("issue number required"), file=sys.stderr)
            return 2
        issue = view_github_issue(repo, parse_number(rest[0]))
        text = format_issue_view(issue, json_out=bool(getattr(args, "json", False)))
        sys.stdout.write(maybe_hint(args, text))
        return 0
    if action == "close":
        if not rest:
            print(_("issue number required"), file=sys.stderr)
            return 2
        note = " ".join(rest[1:]).strip()
        if not note and getattr(args, "body", None):
            note = str(args.body)
        number = parse_number(rest[0])
        close_github_issue(repo, number, comment=note)
        issue = view_github_issue(repo, number)
        if getattr(args, "json", False):
            sys.stdout.write(json.dumps(issue, ensure_ascii=False, indent=2) + "\n")
        else:
            sys.stdout.write(_("closed #%(num)s") % {"num": number} + "\n")
        return 0
    if action == "comment":
        if not rest:
            print(_("issue number required"), file=sys.stderr)
            return 2
        body = " ".join(rest[1:]).strip() or _read_body(
            body=getattr(args, "body", None),
            body_file=getattr(args, "body_file", None),
        )
        if not (body or "").strip():
            print(_("comment body required"), file=sys.stderr)
            return 1
        number = parse_number(rest[0])
        comment_github_issue(repo, number, body)
        issue = view_github_issue(repo, number)
        text = format_issue_view(issue, json_out=bool(getattr(args, "json", False)))
        sys.stdout.write(text)
        return 0
    if action == "pending":
        pending = fetch_github_issues(repo, state="open")
        text = format_issue_list(
            pending,
            json_out=bool(getattr(args, "json", False)),
            tty=sys.stdout.isatty(),
        )
        sys.stdout.write(maybe_hint(args, text, pending_hint if pending else None))
        return 1 if pending else 0
    search_bits = [getattr(args, "search", "") or ""]
    search_bits.extend(rest)
    search = " ".join(s for s in search_bits if s).strip()
    state = getattr(args, "state", "open") or "open"
    issues = filter_github_issues(
        fetch_github_issues(repo, state="all" if state == "all" else state),
        state=state,
        limit=int(getattr(args, "limit", 30) or 30),
        labels=list(getattr(args, "label", None) or []),
        search=search,
    )
    text = format_issue_list(
        issues,
        json_out=bool(getattr(args, "json", False)),
        tty=sys.stdout.isatty(),
    )
    sys.stdout.write(maybe_hint(args, text))
    return 0


def run_report(
    args: argparse.Namespace,
    *,
    title_words: list[str] | None = None,
) -> int:
    from issues import _db, _remote_repo, _start_dir

    words = title_words
    if words is None:
        words = list(
            getattr(args, "title_words", None) or getattr(args, "tokens", None) or []
        )
        if words and words[0] == "report":
            words = words[1:]
    title = (getattr(args, "title", "") or "").strip() or " ".join(words).strip()
    if not title:
        print(_("issue title required (-t or arguments)"), file=sys.stderr)
        return 2
    try:
        body = _read_body(
            body=getattr(args, "body", None),
            body_file=getattr(args, "body_file", None),
        )
        start = _start_dir(args)
        labels = list(getattr(args, "label", None) or [])
        remote = _remote_repo(args)
        if remote:
            zephyr_repo = zephyr_github_repo()
            if zephyr_repo and remote == zephyr_repo:
                preview_or_created = file_on_zephyr(
                    start,
                    title=title,
                    body=body,
                    labels=labels,
                    dry_run=bool(getattr(args, "dry_run", False)),
                )
            elif getattr(args, "dry_run", False):
                preview_or_created = {
                    "title": title,
                    "body": body,
                    "labels": labels,
                    "dry_run": True,
                    "github_repo": remote,
                    "destination": "github",
                }
            else:
                preview_or_created = create_github_issue(
                    remote, title=title, body=body, labels=labels
                )
                preview_or_created["destination"] = "github"
            if getattr(args, "dry_run", False):
                if getattr(args, "json", False):
                    sys.stdout.write(
                        json.dumps(preview_or_created, ensure_ascii=False, indent=2)
                        + "\n"
                    )
                else:
                    dest = preview_or_created.get(
                        "github_repo"
                    ) or preview_or_created.get("db")
                    sys.stdout.write(
                        f"{preview_or_created.get('destination')}: {dest}\n"
                    )
                    sys.stdout.write(f"title: {title}\n")
                    if labels:
                        sys.stdout.write("labels: " + ", ".join(labels) + "\n")
                    sys.stdout.write("\n" + (body or _("(no description)")) + "\n")
                return 0
            _print_created(args, preview_or_created)
            return 0
        db = _db(args)
        if getattr(args, "dry_run", False):
            preview = {
                "db": str(db),
                "title": title,
                "body": body,
                "labels": labels,
                "dry_run": True,
                "destination": "sqlite",
            }
            if getattr(args, "json", False):
                sys.stdout.write(json.dumps(preview, ensure_ascii=False, indent=2) + "\n")
            else:
                sys.stdout.write(f"db: {db}\ntitle: {title}\n")
                if labels:
                    sys.stdout.write("labels: " + ", ".join(labels) + "\n")
                sys.stdout.write("\n" + (body or _("(no description)")) + "\n")
            return 0
        created = create_issue(db, title=title, body=body, labels=labels)
        created["destination"] = "sqlite"
        _print_created(args, created)
        return 0
    except IssuesError as exc:
        print(str(exc), file=sys.stderr)
        return 1
