# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0087: lang.c.bas.localedir"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0087"
CODE = 'lang.c.bas.localedir'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0021']
TITLE = "meson config.h defines LOCALEDIR for init_i18n"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    del pathname, session
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []
    from finding import Finding
    from i18n import _
    from lang._c_bas import C_FAMILY_LANGS
    from lint.meson_ast import has_localedir_config, try_meson_doc

    if session.lang not in C_FAMILY_LANGS:
        return []
    doc = try_meson_doc(session)
    if doc is None:
        return []
    if not has_localedir_config(doc):
        return [
            Finding(
                "warn",
                CODE,
                _("meson.build missing LOCALEDIR in config.h"),
                "meson.build",
                fix=_(
                    "localedir = prefix / get_option('localedir'); "
                    "config_h.set_quoted('LOCALEDIR', localedir); Run `zfr ize`."
                ),
            )
        ]
    return [
        Finding(
            "ok",
            CODE,
            _("meson LOCALEDIR present"),
            "meson.build",
        )
    ]
