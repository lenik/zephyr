# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0085: lang.c.bas.main"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0085"
CODE = 'lang.c.bas.main'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0021']
TITLE = "C-family main uses bas i18n.h/env.h, self_exe, init_i18n(LOCALEDIR)"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []
    from finding import Finding
    from i18n import _
    from lang._c_bas import (
        C_FAMILY_LANGS,
        _INCLUDE_ENV,
        _INCLUDE_I18N,
        _INIT_I18N,
        _SELF_EXE,
        find_main_sources,
    )

    if session.lang not in C_FAMILY_LANGS:
        return []
    root = session.root
    mains = find_main_sources(root)
    if not mains:
        return [
            Finding(
                "note",
                CODE,
                _("no int main() in src/; skip bas i18n main checks"),
            )
        ]
    out = []
    for path in mains:
        text = session.getTextFile(path)
        missing = []
        if not _INCLUDE_I18N.search(text):
            missing.append("#include <bas/locale/i18n.h>")
        if not _INCLUDE_ENV.search(text):
            missing.append("#include <bas/proc/env.h>")
        if not _SELF_EXE.search(text):
            missing.append("self_exe()")
        if not _INIT_I18N.search(text):
            missing.append("init_i18n(LOCALEDIR)")
        if missing:
            out.append(
                Finding(
                    "warn",
                    CODE,
                    _("main missing bas i18n setup: %s") % ", ".join(missing),
                    session.rel(path),
                    fix=_(
                        "In main: #include <bas/locale/i18n.h> and <bas/proc/env.h>; "
                        "const char *exe = self_exe(); init_i18n(LOCALEDIR); "
                        "(LOCALEDIR from meson config.h). Run `zfr ize`."
                    ),
                )
            )
        else:
            out.append(
                Finding(
                    "ok",
                    CODE,
                    _("bas i18n main setup (self_exe + init_i18n)"),
                    session.rel(path),
                )
            )
    return out
