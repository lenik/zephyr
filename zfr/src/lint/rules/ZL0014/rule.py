# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0014: debian.copyright"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0014"
CODE = 'debian.copyright'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/debian/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0003', 'ZI0004', 'ZI0005', 'ZI0006']
TITLE = "debian/copyright mentions AGPL"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []
    from finding import Finding
    from i18n import _

    copyr = session.getTextFile("debian/copyright")
    if not copyr:
        return []
    if "AGPL" in copyr:
        return [Finding("ok", "debian.copyright", _("copyright mentions AGPL"), "debian/copyright")]
    return [
        Finding(
            "warn",
            "debian.copyright",
            _("debian/copyright does not mention AGPL"),
            "debian/copyright",
            fix=_("Use the template debian/copyright (License: AGPL-3+)."),
        )
    ]
