# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0012: debian.Homepage"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0012"
CODE = 'debian.Homepage'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/debian/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0003', 'ZI0004', 'ZI0005', 'ZI0006']
TITLE = "debian/control Homepage field"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []
    from finding import Finding
    from i18n import _
    from lint.util import _control

    src, _pkg, text = _control(session.root)
    if not text:
        return []
    rel = "debian/control"
    homepage = src.get("Homepage", "")
    if homepage:
        return [Finding("ok", "debian.Homepage", _("Homepage: %s") % homepage, rel)]
    return [
        Finding(
            "warn",
            "debian.Homepage",
            _("no Homepage"),
            rel,
            fix=_("Set Homepage: to the project URL."),
        )
    ]
