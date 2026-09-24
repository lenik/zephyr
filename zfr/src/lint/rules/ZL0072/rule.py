# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0072: lang.lua.tests"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0072"
CODE = 'lang.lua.tests'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = False
IZE_TARGETS = []
TITLE = "Lua tests/ directory"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None or session.lang != 'lua':
        return []
    from finding import Finding
    from i18n import _

    root = session.root
    if (root / "tests").is_dir():
        return [Finding("ok", CODE, _("tests/ present"))]
    return [
        Finding(
            'warn',
            CODE,
            _('no tests/ (lua template uses lua tests + meson test)'),
            "tests/",
            fix=_('Add tests/test_*.lua and meson test() invoking lua with LUA_PATH=src/?.lua.'),
        )
    ]
