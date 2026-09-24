# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0024: meson.look"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0024"
CODE = 'meson.look'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0011', 'ZI0008']
TITLE = "Meson run_target look DESTDIR preview"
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
    from lint.meson_ast import run_target_calls, try_meson_doc

    doc = try_meson_doc(session)
    if doc is None:
        return []
    rel = "meson.build"
    if any(name == "look" for name, _call in run_target_calls(doc)):
        return [Finding("ok", CODE, _("run_target look present"), rel)]
    return [
        Finding(
            "note",
            CODE,
            _("no run_target('look') DESTDIR preview"),
            rel,
            fix=_("Add run_target look that meson install's into a tempdir and runs tree (see templates)."),
        )
    ]
