# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0011: debian.Architecture.elf"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0011"
CODE = 'debian.Architecture.elf'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/debian/']
DEFAULT_SEVERITY = 'error'
IZEABLE = False
IZE_TARGETS = []
TITLE = "ELF binary vs Architecture: all"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []
    from finding import Finding
    from i18n import _
    from lint.debian import _has_meson_executable
    from lint.util import _control

    _src, pkg, text = _control(session.root)
    if not text:
        return []
    rel = "debian/control"
    arch = pkg.get("Architecture", "")
    if not arch:
        return []
    has_elf = _has_meson_executable(session.root, session=session)
    if has_elf and arch == "all":
        return [
            Finding(
                "error",
                "debian.Architecture.elf",
                _(
                    "Architecture: all but Meson has executable(); "
                    "ELF binaries need Architecture: any "
                    "(same class of bug as RPM BuildArch: noarch)"
                ),
                rel,
                fix=_("Architecture: any"),
            )
        ]
    return []
