# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0018: meson.project"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0018"
CODE = 'meson.project'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0008', 'ZI0011', 'ZI0012']
TITLE = "meson.build project() call"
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
    from lint.meson_ast import project_call, try_meson_doc

    doc = try_meson_doc(session)
    if doc is None:
        return []
    rel = "meson.build"
    if project_call(doc) is not None:
        return [Finding("ok", CODE, _("project() present"), rel)]
    return [
        Finding(
            "error",
            CODE,
            _("meson.build has no project() call"),
            rel,
            fix=_("project() must be the first Meson call. Copy the header from the language template."),
        )
    ]
