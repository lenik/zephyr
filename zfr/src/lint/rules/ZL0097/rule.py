# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0097: debian.Description"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0097"
CODE = 'debian.Description'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/debian/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0003', 'ZI0004', 'ZI0005', 'ZI0006']
TITLE = "debian/control extended Description present"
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

    _src, pkg, text = _control(session.root)
    if not text:
        return []
    rel = "debian/control"
    desc = pkg.get("Description", "")
    if not desc:
        return []
    desc_lines = [ln for ln in desc.splitlines() if ln.strip()]
    if len(desc_lines) >= 2:
        return [Finding("ok", "debian.Description", _("extended Description present"), rel)]
    return [
        Finding(
            "warn",
            "debian.Description",
            _("Description missing extended paragraph"),
            rel,
            fix=_("Add an indented continuation line after the synopsis (run `zfr ize`)."),
        )
    ]
