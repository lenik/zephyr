# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0009: debian.debhelper"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0009"
CODE = 'debian.debhelper'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/debian/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0003', 'ZI0004', 'ZI0005', 'ZI0006']
TITLE = "debhelper-compat in Build-Depends"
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
    bd = src.get("Build-Depends", "")
    if "debhelper-compat" in bd:
        return [Finding("ok", "debian.debhelper", _("debhelper-compat present"), rel)]
    return [
        Finding(
            "warn",
            "debian.debhelper",
            _("Build-Depends missing debhelper-compat (= 13)"),
            rel,
            fix=_("Build-Depends: debhelper-compat (= 13), meson, ninja-build, asciidoctor"),
        )
    ]
