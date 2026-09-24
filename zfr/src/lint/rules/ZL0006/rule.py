# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0006: layout.VERSION"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0006"
CODE = 'layout.VERSION'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/VERSION', '/debian/changelog', '/.githooks/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0006', 'ZI0007']
TITLE = "VERSION file synced with changelog"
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
    from lint.util import _has_file

    if _has_file(session.root, "VERSION"):
        return [Finding("ok", CODE, _("VERSION file present"), "VERSION")]
    return [
        Finding(
            "warn",
            CODE,
            _("no VERSION file (changelog snapshot for tarball builds)"),
            "VERSION",
            fix=_(
                "Create VERSION with the latest debian/changelog version "
                "(one line). Run `zfr ize` for `.githooks/pre-commit`, then "
                "`git config core.hooksPath .githooks`."
            ),
        )
    ]
