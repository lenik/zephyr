# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0007: layout.pre-commit"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0007"
CODE = 'layout.pre-commit'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/.githooks/', '/.git/hooks/', '/VERSION', '/debian/changelog']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0006', 'ZI0007']
TITLE = "Git pre-commit hook syncs VERSION"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    del pathname, session
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []

    from finding import Finding
    from i18n import _
    from lint.layout import (
        _core_hooks_dir,
        _find_git_root,
        _hook_label,
        _pre_commit_syncs_version,
    )

    root = session.root
    git_root = _find_git_root(root)
    seen: set[Path] = set()
    candidates: list[Path] = []

    def _add(path: Path) -> None:
        try:
            key = path.resolve()
        except OSError:
            key = path
        if key in seen:
            return
        seen.add(key)
        candidates.append(path)

    if git_root is not None:
        _add(_core_hooks_dir(git_root) / "pre-commit")
        _add(git_root / ".githooks" / "pre-commit")
    _add(root / ".githooks" / "pre-commit")

    chosen: Path | None = None
    for path in candidates:
        if path.is_file():
            chosen = path
            break

    if chosen is None:
        loc = ".githooks/pre-commit"
        if git_root is not None:
            loc = str((_core_hooks_dir(git_root) / "pre-commit"))
        return [
            Finding(
                "note",
                CODE,
                _("no .githooks/pre-commit to sync VERSION from debian/changelog"),
                loc,
                fix=_(
                    "Run `zfr ize` (or `zfr create`) to install `.githooks/pre-commit` "
                    "and set `git config core.hooksPath .githooks`. "
                    "The hook syncs VERSION from debian/changelog."
                ),
            )
        ]

    label = _hook_label(root, chosen)
    if _pre_commit_syncs_version(chosen):
        return [
            Finding(
                "ok",
                CODE,
                _("pre-commit syncs VERSION from debian/changelog (%s)") % label,
                label,
            )
        ]
    return [
        Finding(
            "warn",
            CODE,
            _("%s exists but does not sync VERSION from debian/changelog") % label,
            label,
            fix=_(
                "Run `zfr ize` to reset the standard pre-commit hook "
                "(reads debian/changelog, writes VERSION)."
            ),
        )
    ]
