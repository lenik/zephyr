# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0001: source.long — line count via Session.getTextFileLines."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from i18n import _

ID = "ZL0001"
CODE = "source.long"
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ["/{src,tests,apps,lib}/**/*"]
DEFAULT_SEVERITY = "varies"
IZEABLE = False
IZE_TARGETS = []
TITLE = "Source file length; extract to package subdirectory"
DETAIL = None

_WARN_LINES = 1000
_NOTE_LINES = 600
_DOC_SUFFIXES = {".adoc", ".md", ".txt", ".rst", ".bash"}
_DOC_NAMES = {
    "README",
    "README.md",
    "README-zh.md",
    "README-zh_CN.md",
    "CHANGELOG",
    "CHANGELOG.md",
    "NEWS",
    "NEWS.md",
}


def matches(pathname: str, session: Any = None) -> bool:
    del pathname, session
    return True


def _is_doc_or_completion(rel: str, path: Path) -> bool:
    parts = Path(rel).parts
    if parts and parts[0] in {"docs", "completions", "man"}:
        return True
    name = path.name
    if name in _DOC_NAMES or name.startswith("README"):
        return True
    suffix = path.suffix.lower()
    return suffix in _DOC_SUFFIXES


def _warn_limit(path: Path) -> int:
    return 2000 if path.suffix == ".java" else _WARN_LINES


def _extract_subdir_fix(rel: str) -> str:
    path = Path(rel)
    subdir = (path.parent / path.stem).as_posix() + "/"
    example = f"{subdir}{path.stem}_part.py"
    return _(
        "Split or extract cohesive sections (a package subdirectory %(subdir)s "
        "with a thin %(rel)s entry point is one option, e.g. %(example)s; "
        "externalizing helpers without a subdirectory is also fine when that fits)."
    ) % {"subdir": subdir, "example": example, "rel": rel}


def _skip(path: Path, session: Any) -> bool:
    if not path.is_file():
        return True
    from lint.lintignore import is_lint_ignored
    from lint.util import is_example_shared_src

    rel = session.rel(path)
    if not rel.startswith(("src/", "tests/", "apps/", "lib/")):
        return True
    if _is_doc_or_completion(rel, path):
        return True
    if is_lint_ignored(session.root, path):
        return True
    if is_example_shared_src(session.root, path):
        return True
    # NUL in the cached text means binary; do not open the file again.
    if "\0" in session.getTextFile(path)[:8192]:
        return True
    return False


def line_count(path: Path, session: Any) -> int:
    """Line count for this rule: ``len(session.getTextFileLines(path))``."""
    return len(session.getTextFileLines(path))


def exceeds_warn(path: Path, session: Any) -> bool:
    if _skip(path, session):
        return False
    return line_count(path, session) > _warn_limit(path)


def lint(files: list[Path], session: Any = None) -> list:
    from finding import Finding

    if session is None or getattr(session, "role", "") == "meta":
        return []
    out: list[Finding] = []
    for path in files:
        if _skip(path, session):
            continue
        lines = line_count(path, session)
        rel = session.rel(path)
        warn_limit = _warn_limit(path)
        if lines > warn_limit:
            out.append(
                Finding(
                    "warn",
                    CODE,
                    _("%(rel)s is %(lines)d lines (>%(limit)d); file is very long")
                    % {"rel": rel, "lines": lines, "limit": warn_limit},
                    rel,
                    line=warn_limit + 1,
                    fix=_extract_subdir_fix(rel),
                )
            )
        elif lines > _NOTE_LINES:
            out.append(
                Finding(
                    "note",
                    CODE,
                    _("%(rel)s is %(lines)d lines (>%(limit)d); consider splitting soon")
                    % {"rel": rel, "lines": lines, "limit": _NOTE_LINES},
                    rel,
                    line=_NOTE_LINES + 1,
                    fix=_extract_subdir_fix(rel),
                )
            )
    if not out:
        out.append(
            Finding(
                "ok",
                CODE,
                _("no source files exceed length thresholds"),
            )
        )
    return out
