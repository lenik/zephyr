# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0069: lang.d.tests"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0069"
CODE = 'lang.d.tests'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = False
IZE_TARGETS = []
TITLE = "D tests/ directory"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None or session.lang != 'd':
        return []
    from finding import Finding
    from i18n import _

    root = session.root
    if (root / "tests").is_dir() or (root / "test").is_dir():
        return [Finding("ok", CODE, _("tests/ present"))]
    return [
        Finding(
            'note',
            CODE,
            _('no tests/ (D template uses ldc/dmd + meson test)'),
            "tests/",
            fix=_('Add tests/test_commons.d and meson test() executable.'),
        )
    ]
