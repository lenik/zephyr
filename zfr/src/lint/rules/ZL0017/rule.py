# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0017: debian.Depends.bash-shlib"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0017"
CODE = 'debian.Depends.bash-shlib'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/debian/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0003', 'ZI0004', 'ZI0005', 'ZI0006']
TITLE = "bash package Depends includes bash-shlib"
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

    if session.lang != "bash":
        return []
    _src, pkg, text = _control(session.root)
    if not text:
        return []
    from lib import project_uses_bash_shlib

    rel = "debian/control"
    deps = pkg.get("Depends", "")
    uses = project_uses_bash_shlib(session.root)
    if uses and "bash-shlib" not in deps:
        return [
            Finding(
                "error",
                "debian.Depends.bash-shlib",
                _("bash-shlib used in sources but missing from Depends"),
                rel,
                fix=_("Depends: bash, bash-shlib, ${misc:Depends}"),
            )
        ]
    if uses:
        return [Finding("ok", "debian.Depends.bash-shlib", _("Depends includes bash-shlib"), rel)]
    if "bash-shlib" in deps:
        return [
            Finding(
                "note",
                "debian.Depends.bash-shlib",
                _("Depends lists bash-shlib but sources do not use it"),
                rel,
                fix=_("Drop bash-shlib from Depends unless scripts `. shlib` / shlib-import."),
            )
        ]
    return []
