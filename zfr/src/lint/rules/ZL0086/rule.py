# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0086: lang.c.bas.logger"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0086"
CODE = 'lang.c.bas.logger'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0021']
TITLE = "C-family sources define_logger() via bas/log/deflog.h"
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
    from lang._c_bas import C_FAMILY_LANGS, _INCLUDE_DEFLOG, has_define_logger

    if session.lang not in C_FAMILY_LANGS:
        return []
    root = session.root
    logger_path = has_define_logger(root)
    if logger_path is None:
        return [
            Finding(
                "warn",
                CODE,
                _("no define_logger() in src/"),
                "src/",
                fix=_(
                    "In one .c/.cpp: #include <bas/log/deflog.h> then define_logger(); "
                    "libraries may use __attribute__((weak)) define_logger(); "
                    "Run `zfr ize`."
                ),
            )
        ]
    text = session.getTextFile(logger_path)
    weak = bool(
        re.search(
            r"__attribute__\s*\(\s*\(\s*weak\s*\)\s*\)\s*\n?\s*define_logger\s*\(",
            text,
        )
    )
    detail = _("define_logger() present")
    if weak:
        detail = _("weak define_logger() present (library)")
    if not _INCLUDE_DEFLOG.search(text):
        return [
            Finding(
                "warn",
                CODE,
                _("define_logger() without #include <bas/log/deflog.h>"),
                session.rel(logger_path),
                fix=_("Add #include <bas/log/deflog.h> before define_logger();"),
            )
        ]
    return [Finding("ok", CODE, detail, session.rel(logger_path))]
