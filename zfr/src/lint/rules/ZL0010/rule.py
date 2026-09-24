# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0010: debian.Architecture"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0010"
CODE = 'debian.Architecture'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/debian/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0003', 'ZI0004', 'ZI0005', 'ZI0006']
TITLE = "debian/control Architecture field"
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
    lang = session.lang
    has_elf = _has_meson_executable(session.root, session=session)

    if not arch:
        return [
            Finding(
                "error",
                "debian.Architecture",
                _("Package stanza missing Architecture"),
                rel,
                fix=_("Architecture: all  (scripts) or any (compiled)."),
            )
        ]
    if lang == "bash" and arch != "all":
        if has_elf:
            return [
                Finding(
                    "ok",
                    "debian.Architecture",
                    _("Architecture: %s (bash + Meson executable)") % arch,
                    rel,
                )
            ]
        return [
            Finding(
                "warn",
                "debian.Architecture",
                _("bash packages should be Architecture: all (got %s)") % arch,
                rel,
                fix=_("Architecture: all"),
            )
        ]
    if lang in ("c", "clib", "cpp", "cpplib", "rust", "go", "haskell") and arch == "all":
        return [
            Finding(
                "warn",
                "debian.Architecture",
                _("%s packages are usually Architecture: any (got all)") % lang,
                rel,
                fix=_("Architecture: any"),
            )
        ]
    # ELF mismatch is owned by ZL0011 (debian.Architecture.elf).
    if has_elf and arch == "all":
        return []
    return [Finding("ok", "debian.Architecture", _("Architecture: %s") % arch, rel)]
