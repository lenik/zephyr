# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0065: lang.tests"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0065"
CODE = 'lang.tests'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = False
IZE_TARGETS = []
TITLE = "tests/ directory for C/C++ templates"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None or session.lang not in ('c', 'cpp', 'clib', 'cpplib', 'gcc', 'as', 'bison', 'antlr'):
        return []
    from finding import Finding
    from i18n import _

    if (session.root / "tests").is_dir():
        return [Finding("ok", CODE, _("tests/ present"))]
    return [
        Finding(
            "note",
            CODE,
            _("no tests/ directory"),
            "tests/",
            fix=_("Add tests/ and meson test() entries like the C family templates."),
        )
    ]
