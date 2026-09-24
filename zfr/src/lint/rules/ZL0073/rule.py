# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0073: lang.python.tests"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0073"
CODE = 'lang.python.tests'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = False
IZE_TARGETS = []
TITLE = "Python tests/ directory"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None or session.lang != 'python':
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
            _('no tests/ (python template uses unittest + meson test)'),
            "tests/",
            fix=_('Add tests/test_*.py and meson test() with PYTHONPATH=src.'),
        )
    ]
