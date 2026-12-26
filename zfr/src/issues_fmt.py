# SPDX-License-Identifier: AGPL-3.0-or-later
"""Formatting and body input helpers for ``zfr issues`` / ``zfr report``."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from i18n import _
from issues_store import IssuesError


def label_names(issue: dict[str, Any]) -> list[str]:
    labels = issue.get("labels") or []
    names: list[str] = []
    for item in labels:
        if isinstance(item, dict):
            name = str(item.get("name") or "").strip()
        else:
            name = str(item).strip()
        if name:
            names.append(name)
    return names


def issue_state(issue: dict[str, Any]) -> str:
    return str(issue.get("state") or "").lower()


def format_issue_list(
    issues: list[dict[str, Any]],
    *,
    json_out: bool,
    tty: bool,
) -> str:
    if json_out:
        return json.dumps(issues, ensure_ascii=False, indent=2) + "\n"
    if not issues:
        return _("(no matching issues)") + "\n"
    lines: list[str] = []
    if tty:
        for issue in issues:
            num = issue.get("number", "")
            state = issue_state(issue)
            title = str(issue.get("title") or "")
            labels = ",".join(label_names(issue))
            extra = f"  [{labels}]" if labels else ""
            lines.append(f"#{num:<5} {state:<8} {title}{extra}")
    else:
        for issue in issues:
            num = issue.get("number", "")
            state = issue_state(issue)
            title = str(issue.get("title") or "").replace("\t", " ")
            labels = ",".join(label_names(issue))
            lines.append(f"{num}\t{state}\t{title}\t{labels}")
    return "\n".join(lines) + "\n"


def format_issue_view(issue: dict[str, Any], *, json_out: bool) -> str:
    if json_out:
        return json.dumps(issue, ensure_ascii=False, indent=2) + "\n"
    num = issue.get("number", "")
    title = str(issue.get("title") or "")
    lines = [
        f"#{num} {title}",
        f"state: {issue_state(issue)}",
    ]
    labels = label_names(issue)
    if labels:
        lines.append("labels: " + ", ".join(labels))
    created = issue.get("created_at")
    if created:
        lines.append(f"created: {created}")
    updated = issue.get("updated_at")
    if updated:
        lines.append(f"updated: {updated}")
    closed = issue.get("closed_at")
    if closed:
        lines.append(f"closed: {closed}")
    body = str(issue.get("body") or "").rstrip()
    lines.append("")
    lines.append(body if body else _("(no description)"))
    comments = issue.get("comments") or []
    if comments:
        lines.append("")
        lines.append(_("comments:"))
        for comment in comments:
            if not isinstance(comment, dict):
                continue
            who = str(comment.get("author") or "")
            when = comment.get("created_at") or comment.get("createdAt") or ""
            lines.append(f"--- {who} {when}".rstrip())
            lines.append(str(comment.get("body") or "").rstrip())
    return "\n".join(lines).rstrip() + "\n"


def read_issue_body(
    *,
    body: str | None,
    body_file: Path | None,
) -> str:
    if body is not None:
        return body
    if body_file is not None:
        if str(body_file) == "-":
            return sys.stdin.read()
        try:
            return body_file.read_text(encoding="utf-8")
        except OSError as exc:
            raise IssuesError(
                _("cannot read body file %(path)s: %(err)s")
                % {"path": body_file, "err": exc}
            ) from exc
    if not sys.stdin.isatty():
        return sys.stdin.read()
    return ""
