# SPDX-License-Identifier: AGPL-3.0-or-later
"""``zfr issues`` — query the project SQLite issue store."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cli import register_command
from i18n import _
from issues_fmt import (
    format_issue_list,
    format_issue_view,
    read_issue_body as _read_body,
)
from issues_github import (
    pull_github_issues,
    push_github_issues,
    resolve_repo_arg,
)
from issues_report import run_github_query, run_report
from issues_store import (
    IssuesError,
    add_comment,
    close_issue,
    issues_db_path,
    list_issues,
    open_issues,
    view_issue,
)
from terminal import add_for_ai_purpose_arguments, resolve_for_ai_purpose

NAME = "issues"
HELP = _("query local project issues; -r/--repo talks to GitHub")
DESCRIPTION = _(
    "Query issues for the current project (walks parents from cwd). "
    "By default this is the SQLite file .config/zfr/issues.sqlite at the "
    "repository root. GitHub issues are not merged unless you run "
    "``zfr issues pull`` (GitHub → SQLite) or ``zfr issues push`` "
    "(SQLite → GitHub). "
    "-r / --repo selects another project's GitHub issues "
    "(``zephyr`` or ``owner/name``). "
    "Default: list open issues. A numeric argument shows one issue. "
    "Remaining words search titles and bodies. "
    "``zfr issues report`` files a local issue. "
    "``zfr report`` is ``zfr issues --repo zephyr report``. "
    "``zfr issues close N`` marks an issue processed. "
    "``zfr issues pending`` exits 1 while any open issue remains. "
    "Output is tab-separated when stdout is not a TTY so AI tools can parse it. "
    "Use --json for structured records."
)

REPORT_HELP = _("report an issue to zephyr (issues --repo zephyr report)")
REPORT_DESCRIPTION = _(
    "File an issue on the zephyr project. "
    "Same as ``zfr issues --repo zephyr report``. "
    "Title from -t or remaining arguments. "
    "Body from -b, --body-file, or stdin when stdin is not a TTY (AI-friendly). "
    "Zephyr-related reports (CI scripts, lint/ize rule suggestions) use this command. "
    "``zfr issues report`` without --repo files on the current project's SQLite store."
)

_ISSUE_SUBCMDS = frozenset(
    {
        "list",
        "query",
        "search",
        "view",
        "show",
        "report",
        "close",
        "comment",
        "pending",
        "push",
        "pull",
    }
)

_VALUE_FLAGS = frozenset(
    {
        "-C",
        "--directory",
        "--state",
        "-L",
        "--limit",
        "-l",
        "--label",
        "-s",
        "--search",
        "-t",
        "--title",
        "-b",
        "--body",
        "--body-file",
        "-r",
        "--repo",
    }
)


def reorder_cli_args(argv: list[str], *, cmd: str) -> list[str]:
    """Move known flags ahead of free-form query/title words."""
    if not argv:
        return argv
    rest = list(argv)
    globals_opts: list[str] = []
    while rest and rest[0] in {"--chat", "--no-chat"}:
        globals_opts.append(rest.pop(0))
    head: list[str] = []
    if rest and rest[0] == cmd:
        head.append(rest.pop(0))
    flags: list[str] = []
    words: list[str] = []
    i = 0
    while i < len(rest):
        tok = rest[i]
        if tok == "--":
            words.extend(rest[i + 1 :])
            break
        if tok.startswith("-") and tok != "-":
            name = tok.split("=", 1)[0]
            flags.append(tok)
            if "=" not in tok and name in _VALUE_FLAGS and i + 1 < len(rest):
                flags.append(rest[i + 1])
                i += 2
                continue
            i += 1
            continue
        words.append(tok)
        i += 1
    return [*globals_opts, *head, *flags, *words]


AI_HINT = _(
    "AI hint: `zfr issues` lists local open issues; `-r/--repo zephyr` "
    "queries GitHub. `zfr issues pull` / `push` sync with GitHub when you ask. "
    "`zfr issues report` files a local issue; `zfr report` files on zephyr. "
    "`zfr issues close N` marks it processed. Pass --json for structured output."
)

PENDING_HINT = _(
    "AI hint: process every open local issue, then `zfr issues close N`. "
    "Do not release while `zfr issues pending` still fails. "
    "Publish also requires GitHub issues processed (`zfr issues -r REPO pending`)."
)


def _start_dir(args: argparse.Namespace) -> Path | None:
    directory = getattr(args, "directory", None)
    if directory:
        return Path(directory)
    return None


def _db(args: argparse.Namespace) -> Path:
    return issues_db_path(_start_dir(args))


def _remote_repo(args: argparse.Namespace) -> str | None:
    return resolve_repo_arg(getattr(args, "repo", None), _start_dir(args))


def _maybe_hint(args: argparse.Namespace, text: str, hint: str | None = None) -> str:
    if getattr(args, "quiet", False):
        return text
    if getattr(args, "json", False):
        return text
    if not resolve_for_ai_purpose(getattr(args, "for_ai_purpose", None)):
        return text
    return text.rstrip() + "\n\n" + (hint or AI_HINT) + "\n"


def add_query_arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "-C",
        "--directory",
        type=Path,
        default=None,
        help=_("project directory (default: walk from cwd)"),
    )
    p.add_argument(
        "-r",
        "--repo",
        default=None,
        help=_("GitHub repo: zephyr or owner/name (default: local SQLite)"),
    )
    p.add_argument(
        "--state",
        choices=("open", "closed", "all"),
        default="open",
        help=_("issue state filter (default: open)"),
    )
    p.add_argument(
        "-L",
        "--limit",
        type=int,
        default=30,
        help=_("maximum issues to list (default: 30)"),
    )
    p.add_argument(
        "-l",
        "--label",
        action="append",
        default=[],
        help=_("filter by label (repeatable)"),
    )
    p.add_argument(
        "-s",
        "--search",
        default="",
        help=_("search query (also: remaining arguments)"),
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
        "--no-sync",
        action="store_true",
        help=_("ignored; GitHub sync is explicit via push/pull"),
    )
    add_for_ai_purpose_arguments(p)


def add_report_arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "-C",
        "--directory",
        type=Path,
        default=None,
        help=_("project directory (default: walk from cwd)"),
    )
    p.add_argument(
        "-r",
        "--repo",
        default=None,
        help=_("GitHub repo: zephyr or owner/name (zfr report defaults to zephyr)"),
    )
    p.add_argument(
        "-t",
        "--title",
        default="",
        help=_("issue title (default: remaining arguments)"),
    )
    p.add_argument(
        "-b",
        "--body",
        default=None,
        help=_("issue body (default: stdin when not a TTY)"),
    )
    p.add_argument(
        "--body-file",
        type=Path,
        default=None,
        help=_("read issue body from FILE (- for stdin)"),
    )
    p.add_argument(
        "-l",
        "--label",
        action="append",
        default=[],
        help=_("add label (repeatable)"),
    )
    p.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help=_("print the issue that would be filed, do not create it"),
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
        "--no-sync",
        action="store_true",
        help=_("ignored; GitHub sync is explicit via push/pull"),
    )
    add_for_ai_purpose_arguments(p)
    p.add_argument("title_words", nargs="*", help=_("issue title words"))


def add_arguments(p: argparse.ArgumentParser) -> None:
    add_query_arguments(p)
    p.add_argument(
        "-t",
        "--title",
        default="",
        help=_("with report: issue title (default: remaining arguments)"),
    )
    p.add_argument(
        "-b",
        "--body",
        default=None,
        help=_("with report: issue body (default: stdin when not a TTY)"),
    )
    p.add_argument(
        "--body-file",
        type=Path,
        default=None,
        help=_("with report: read issue body from FILE (- for stdin)"),
    )
    p.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help=_("with report: print the issue, do not create it"),
    )
    p.add_argument(
        "tokens",
        nargs="*",
        help=_("issue number, search words, or: report|close|comment|pending|push|pull …"),
    )


def _dispatch_tokens(tokens: list[str]) -> tuple[str, list[str]]:
    if not tokens:
        return "list", []
    head = tokens[0]
    if head in _ISSUE_SUBCMDS:
        return head, tokens[1:]
    if head.isdigit() or (head.startswith("#") and head[1:].isdigit()):
        return "view", tokens
    return "list", tokens


def _parse_number(raw: str) -> int:
    text = raw.lstrip("#")
    if not text.isdigit():
        raise IssuesError(_("invalid issue number %r") % raw)
    return int(text)


def run_query(args: argparse.Namespace, tokens: list[str] | None = None) -> int:
    tokens = list(tokens if tokens is not None else getattr(args, "tokens", []) or [])
    action, rest = _dispatch_tokens(tokens)
    if action == "report":
        return run_report(args, title_words=rest)
    try:
        start = _start_dir(args)
        remote = _remote_repo(args)
        if action == "pull":
            n = pull_github_issues(start, repo=remote)
            if getattr(args, "json", False):
                sys.stdout.write(
                    json.dumps({"pulled": n, "repo": remote or ""}, indent=2) + "\n"
                )
            else:
                sys.stdout.write(_("pulled %(n)s GitHub issue(s)") % {"n": n} + "\n")
            return 0
        if action == "push":
            stats = push_github_issues(start, repo=remote)
            if getattr(args, "json", False):
                sys.stdout.write(json.dumps(stats, indent=2) + "\n")
            else:
                sys.stdout.write(
                    _("pushed GitHub issues (created %(created)s, closed %(closed)s)")
                    % stats
                    + "\n"
                )
            return 0
        if remote:
            return run_github_query(
                args,
                remote,
                action,
                rest,
                parse_number=_parse_number,
                maybe_hint=_maybe_hint,
                pending_hint=PENDING_HINT,
            )
        db = _db(args)
        if action in {"view", "show"}:
            if not rest:
                print(_("issue number required"), file=sys.stderr)
                return 2
            issue = view_issue(db, _parse_number(rest[0]))
            text = format_issue_view(issue, json_out=bool(getattr(args, "json", False)))
            sys.stdout.write(_maybe_hint(args, text))
            return 0
        if action == "close":
            if not rest:
                print(_("issue number required"), file=sys.stderr)
                return 2
            note = " ".join(rest[1:]).strip()
            if not note and getattr(args, "body", None):
                note = str(args.body)
            issue = close_issue(db, _parse_number(rest[0]), comment=note)
            if getattr(args, "json", False):
                sys.stdout.write(json.dumps(issue, ensure_ascii=False, indent=2) + "\n")
            else:
                sys.stdout.write(_("closed #%(num)s") % {"num": issue["number"]} + "\n")
            return 0
        if action == "comment":
            if not rest:
                print(_("issue number required"), file=sys.stderr)
                return 2
            body = " ".join(rest[1:]).strip() or _read_body(
                body=getattr(args, "body", None),
                body_file=getattr(args, "body_file", None),
            )
            issue = add_comment(db, _parse_number(rest[0]), body)
            text = format_issue_view(issue, json_out=bool(getattr(args, "json", False)))
            sys.stdout.write(text)
            return 0
        if action == "pending":
            pending = open_issues(db)
            text = format_issue_list(
                pending,
                json_out=bool(getattr(args, "json", False)),
                tty=sys.stdout.isatty(),
            )
            sys.stdout.write(_maybe_hint(args, text, PENDING_HINT if pending else None))
            return 1 if pending else 0
        search_bits = [getattr(args, "search", "") or ""]
        search_bits.extend(rest)
        search = " ".join(s for s in search_bits if s).strip()
        issues = list_issues(
            db,
            state=getattr(args, "state", "open"),
            limit=int(getattr(args, "limit", 30) or 30),
            labels=list(getattr(args, "label", None) or []),
            search=search,
        )
        text = format_issue_list(
            issues,
            json_out=bool(getattr(args, "json", False)),
            tty=sys.stdout.isatty(),
        )
        sys.stdout.write(_maybe_hint(args, text))
        return 0
    except IssuesError as exc:
        msg = str(exc)
        if msg.startswith("issue ") and msg.endswith(" not found"):
            num = msg.split()[1]
            print(_("issue %s not found") % num, file=sys.stderr)
        elif msg == "comment body required":
            print(_("comment body required"), file=sys.stderr)
        else:
            print(msg, file=sys.stderr)
        return 1


def run(args: argparse.Namespace) -> int:
    return run_query(args)


def register(sub: argparse._SubParsersAction) -> None:
    register_command(
        sub,
        NAME,
        help=HELP,
        description=DESCRIPTION,
        add_arguments=add_arguments,
        run=run,
    )
