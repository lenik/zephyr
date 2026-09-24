# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0008: debian.build-depends.*"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0008"
CODE = 'debian.build-depends.*'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/debian/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0003', 'ZI0004', 'ZI0005', 'ZI0006']
TITLE = "debian/control Build-Depends entry"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []
    import re

    from finding import Finding
    from i18n import _
    from lint.util import _control

    src, _pkg, text = _control(session.root)
    if not text:
        return []
    out: list[Finding] = []
    rel = "debian/control"
    bd = src.get("Build-Depends", "")
    for dep in ("meson", "ninja-build", "asciidoctor"):
        if re.search(rf"\b{re.escape(dep)}\b", bd):
            out.append(Finding("ok", f"debian.build-depends.{dep}", _("Build-Depends has %s") % dep, rel))
        else:
            out.append(
                Finding(
                    "error",
                    f"debian.build-depends.{dep}",
                    _("Build-Depends missing %s") % dep,
                    rel,
                    fix=_("Add %s to Build-Depends (zephyr packages build with Meson + AsciiDoc man pages).") % dep,
                )
            )
    return out
