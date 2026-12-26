# SPDX-License-Identifier: AGPL-3.0-or-later
"""``zfr ci`` — fetch GitHub Actions outputs and handle previous CI errors."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from ci_check import run_ci_check, unhandled_ci_failures
from ci_github import fetch_and_store, fetch_disabled
from ci_store import (
    CiError,
    ci_dir,
    errors_path,
    load_status,
    mark_handled,
    pending_failures,
)
from cli import register_command
from i18n import _
from terminal import add_for_ai_purpose_arguments, resolve_for_ai_purpose

NAME = "ci"
HELP = _("fetch GitHub Actions build outputs and errors into the project")
DESCRIPTION = _(
    "Fetch GitHub Actions workflow runs, job metadata, and failed logs into "
    ".config/zfr/ci/ at the repository root. Default: fetch (unless --no-fetch) "
    "and print status. ``zfr ci errors`` prints stored error excerpts. "
    "``zfr ci check`` classifies failures: common CI script/workflow errors "
    "with a clean local build are filed with zfr report against zephyr. "
    "``zfr ci pending`` exits 1 while unhandled CI failures remain. "
    "``zfr ci close RUN`` marks a project-local failure handled. "
    "Use --json for structured records."
)

_CI_SUBCMDS = frozenset(
    {"fetch", "status", "errors", "check", "pending", "close"}
)

AI_HINT = _(
    "AI hint: `zfr ci fetch` stores Actions logs under .config/zfr/ci/; "
    "`zfr ci check` reports common CI script failures to zephyr when the "
    "local build is clean; `zfr ci pending` exits 1 until previous CI "
    "errors are handled; `zfr ci close RUN` marks a project-local failure."
)

PENDING_HINT = _(
    "AI hint: handle previous CI errors before the next release. "
    "Fix project-local failures then `zfr ci close RUN`. Common CI script "
    "failures with a clean local build are reported by `zfr ci check`."
)


def add_arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "-C",
        "--directory",
        type=Path,
        default=None,
        help=_("project directory (default: walk from cwd)"),
    )
    p.add_argument(
        "-L",
        "--limit",
        type=int,
        default=8,
        help=_("maximum workflow runs to fetch (default: 8)"),
    )
    p.add_argument(
        "--json",
        action="store_true",
        help=_("print JSON (for scripts and AI tools)"),
    )
    p.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help=_("omit the AI hint trailer"),
    )
    p.add_argument(
        "--no-fetch",
        action="store_true",
        help=_("use the stored CI results; do not contact GitHub"),
    )
    p.add_argument(
        "--no-report",
        action="store_true",
        help=_("with check: classify only; do not file common CI issues"),
    )
    add_for_ai_purpose_arguments(p)
    p.add_argument(
        "tokens",
        nargs="*",
        help=_("fetch|status|errors|check|pending|close RUN"),
    )


def _start(args: argparse.Namespace) -> Path | None:
    directory = getattr(args, "directory", None)
    return Path(directory) if directory else None


def _maybe_hint(args: argparse.Namespace, text: str, hint: str | None = None) -> str:
    if getattr(args, "quiet", False) or getattr(args, "json", False):
        return text
    if not resolve_for_ai_purpose(getattr(args, "for_ai_purpose", None)):
        return text
    return text.rstrip() + "\n\n" + (hint or AI_HINT) + "\n"


def _want_fetch(args: argparse.Namespace) -> bool:
    if getattr(args, "no_fetch", False) or fetch_disabled():
        return False
    return True


def _format_status(status: dict[str, Any], *, json_out: bool) -> str:
    if json_out:
        return json.dumps(status, ensure_ascii=False, indent=2) + "\n"
    lines = [
        f"repo: {status.get('repo') or '(unknown)'}",
        f"fetched: {status.get('fetched_at') or '(never)'}",
        f"store: {status.get('store') or ''}",
        f"runs: {len(status.get('runs') or [])}",
    ]
    pending = pending_failures(status)
    lines.append(f"failures: {len(status.get('failures') or [])}")
    lines.append(f"pending: {len(pending)}")
    for item in status.get("failures") or []:
        if not isinstance(item, dict):
            continue
        flags = []
        if item.get("common_ci"):
            flags.append("common-ci")
        if item.get("reported"):
            flags.append("reported")
        if item.get("handled"):
            flags.append("handled")
        if item.get("local_ok") is True:
            flags.append("local-ok")
        elif item.get("local_ok") is False:
            flags.append("local-fail")
        extra = (" " + ",".join(flags)) if flags else ""
        lines.append(
            f"  {item.get('run_id')} {item.get('conclusion')} "
            f"{item.get('workflow') or ''}{extra}".rstrip()
        )
    return "\n".join(lines) + "\n"


def _format_errors(status: dict[str, Any], start: Path | None, *, json_out: bool) -> str:
    if json_out:
        payload = {
            "store": str(ci_dir(start)),
            "errors_path": str(errors_path(start)),
            "failures": status.get("failures") or [],
        }
        return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    path = errors_path(start)
    if path.is_file():
        text = path.read_text(encoding="utf-8")
        if text.strip():
            return text if text.endswith("\n") else text + "\n"
    failures = status.get("failures") or []
    if not failures:
        return _("no stored CI errors\n")
    chunks = []
    for item in failures:
        if not isinstance(item, dict):
            continue
        chunks.append(
            f"run {item.get('run_id')} {item.get('url') or ''}\n"
            f"{item.get('errors') or ''}".rstrip()
        )
    return "\n\n".join(chunks) + "\n"


def _dispatch(tokens: list[str]) -> tuple[str, list[str]]:
    if not tokens:
        return "status", []
    head = tokens[0]
    if head in _CI_SUBCMDS:
        return head, tokens[1:]
    if head.isdigit():
        return "errors", tokens
    return "status", tokens


def run(args: argparse.Namespace) -> int:
    tokens = list(getattr(args, "tokens", None) or [])
    action, rest = _dispatch(tokens)
    start = _start(args)
    json_out = bool(getattr(args, "json", False))
    try:
        if action == "fetch":
            if fetch_disabled() or getattr(args, "no_fetch", False):
                status = load_status(start)
            else:
                status = fetch_and_store(
                    start,
                    limit=int(getattr(args, "limit", 8) or 8),
                    quiet=bool(getattr(args, "quiet", False)),
                )
            status = dict(status)
            status["store"] = str(ci_dir(start))
            sys.stdout.write(_maybe_hint(args, _format_status(status, json_out=json_out)))
            return 0
        if action == "close":
            if not rest or not str(rest[0]).lstrip("#").isdigit():
                print(_("CI run id required"), file=sys.stderr)
                return 2
            run_id = int(str(rest[0]).lstrip("#"))
            item = mark_handled(start, run_id)
            if json_out:
                sys.stdout.write(json.dumps(item, ensure_ascii=False, indent=2) + "\n")
            else:
                sys.stdout.write(_("handled CI run %(run)s") % {"run": run_id} + "\n")
            return 0
        if action in {"status", "errors", "check", "pending"}:
            fetch = _want_fetch(args)
            if action == "check":
                status = run_ci_check(
                    start,
                    fetch=fetch,
                    report=not bool(getattr(args, "no_report", False)),
                    limit=int(getattr(args, "limit", 8) or 8),
                    quiet=bool(getattr(args, "quiet", False)),
                )
            else:
                if fetch and action != "errors":
                    fetch_and_store(
                        start,
                        limit=int(getattr(args, "limit", 8) or 8),
                        quiet=bool(getattr(args, "quiet", False)),
                    )
                elif (
                    fetch
                    and action == "errors"
                    and not load_status(start).get("fetched_at")
                ):
                    fetch_and_store(
                        start,
                        limit=int(getattr(args, "limit", 8) or 8),
                        quiet=bool(getattr(args, "quiet", False)),
                    )
                if action in {"pending", "status"} and fetch:
                    run_ci_check(
                        start,
                        fetch=False,
                        report=action == "pending",
                        limit=int(getattr(args, "limit", 8) or 8),
                        quiet=True,
                    )
                status = load_status(start)
            status = dict(status)
            status["store"] = str(ci_dir(start))
            if action == "errors":
                sys.stdout.write(
                    _maybe_hint(args, _format_errors(status, start, json_out=json_out))
                )
                return 0
            pending = unhandled_ci_failures(start)
            if action == "pending":
                if json_out:
                    sys.stdout.write(
                        json.dumps(pending, ensure_ascii=False, indent=2) + "\n"
                    )
                else:
                    text = _format_status(status, json_out=False)
                    sys.stdout.write(
                        _maybe_hint(args, text, PENDING_HINT if pending else None)
                    )
                return 1 if pending else 0
            sys.stdout.write(
                _maybe_hint(
                    args,
                    _format_status(status, json_out=json_out),
                    PENDING_HINT if pending else None,
                )
            )
            if action == "check":
                return 1 if pending else 0
            return 0
        print(_("unknown ci action %s") % action, file=sys.stderr)
        return 2
    except CiError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except subprocess.TimeoutExpired as exc:
        print(str(exc), file=sys.stderr)
        return 1


def register(sub: argparse._SubParsersAction) -> None:
    register_command(
        sub,
        NAME,
        help=HELP,
        description=DESCRIPTION,
        add_arguments=add_arguments,
        run=run,
    )
