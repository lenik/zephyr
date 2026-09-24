# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0068: lang.pascal.tests"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0068"
CODE = 'lang.pascal.tests'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = False
IZE_TARGETS = []
TITLE = "Pascal tests/ directory"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None or session.lang != 'pascal':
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
            _('no tests/ (pascal template uses fpc + meson test)'),
            "tests/",
            fix=_('Add tests/test_commons.pas and meson test() with fpc.'),
        )
    ]
