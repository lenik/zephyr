# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0098: debian.Priority"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0098"
CODE = 'debian.Priority'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/debian/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0003', 'ZI0004', 'ZI0005', 'ZI0006']
TITLE = "debian/control Priority field"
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
    priority = src.get("Priority", "")
    if priority == "extra":
        return [
            Finding(
                "warn",
                "debian.Priority",
                _("Priority: extra is deprecated"),
                rel,
                fix=_("Priority: optional (run `zfr ize` to fix)."),
            )
        ]
    if priority:
        return [Finding("ok", "debian.Priority", _("Priority: %s") % priority, rel)]
    return []
