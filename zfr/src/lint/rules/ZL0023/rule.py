# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0023: meson.asciidoctor"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0023"
CODE = 'meson.asciidoctor'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0011', 'ZI0008']
TITLE = "Meson invokes asciidoctor for man pages"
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
    from lint.meson_ast import find_program_names, try_meson_doc

    doc = try_meson_doc(session)
    if doc is None:
        return []
    rel = "meson.build"
    if "asciidoctor" in find_program_names(doc):
        return [Finding("ok", CODE, _("asciidoctor man pages"), rel)]
    return [
        Finding(
            "error",
            CODE,
            _("meson.build does not invoke asciidoctor"),
            rel,
            fix=_("find_program('asciidoctor') and custom_target(..., '-b', 'manpage', ...)."),
        )
    ]
