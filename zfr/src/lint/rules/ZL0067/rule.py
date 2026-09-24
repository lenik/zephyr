# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0067: lang.fortran.tests"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0067"
CODE = 'lang.fortran.tests'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = False
IZE_TARGETS = []
TITLE = "Fortran tests/ directory"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None or session.lang != 'fortran':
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
            _('no tests/ (fortran template uses gfortran + meson test)'),
            "tests/",
            fix=_('Add tests/test_commons.f90 and meson test() executable.'),
        )
    ]
