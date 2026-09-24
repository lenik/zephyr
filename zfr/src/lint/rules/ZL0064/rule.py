# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0064: lang.bash.src"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0064"
CODE = 'lang.bash.src'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = False
IZE_TARGETS = []
TITLE = "Bash src/*.in scripts"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None or session.lang != "bash":
        return []
    import re
    from finding import Finding
    from i18n import _

    root = session.root
    src = root / "src"
    ins = list(src.glob("*.in")) if src.is_dir() else []
    if ins:
        return [
            Finding(
                "ok",
                CODE,
                _("src scripts: %s") % ", ".join(p.name for p in ins),
            )
        ]
    skip = {"postinst.in", "prerm.in", "preinst.in", "postrm.in"}
    root_ins = sorted(
        p for p in root.glob("*.in") if p.is_file() and p.name not in skip
    )
    if root_ins:
        return [
            Finding(
                "ok",
                CODE,
                _("root scripts: %s") % ", ".join(p.name for p in root_ins),
            )
        ]
    setup_only = sorted(
        p.name for p in root.glob("*.in") if p.is_file() and p.name in skip
    )
    if setup_only:
        return [
            Finding(
                "ok",
                CODE,
                _("setup-only package (%s); no bindir script puffs")
                % ", ".join(setup_only),
            )
        ]
    meson = root / "meson.build"
    if meson.is_file():
        mtxt = session.getTextFile(meson)
        if re.search(r"\bexecutable\s*\(", mtxt) and list(root.glob("*.c")):
            return [
                Finding(
                    "ok",
                    CODE,
                    _("Meson executable + .c present; script .in not required"),
                )
            ]
        if "configure_file" not in mtxt and "executable" not in mtxt:
            return [
                Finding(
                    "ok",
                    CODE,
                    _("no configure_file/executable; script .in not required"),
                )
            ]
    return [
        Finding(
            "warn",
            CODE,
            _("no src/*.in or root *.in scripts"),
            "src/",
            fix=_(
                "Keep configured scripts as src/<puff>.in (preferred) or <puff>.in "
                "with @PACKAGE@/@VERSION@ and meson configure_file + install_mode "
                "rwxr-xr-x."
            ),
        )
    ]
