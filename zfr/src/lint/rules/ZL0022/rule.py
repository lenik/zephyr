# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0022: meson.version_fallback"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0022"
CODE = 'meson.version_fallback'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0008', 'ZI0014']
TITLE = "Meson 0.0.0 version fallback"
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
    from lint.meson_ast import project_version_script_text, try_meson_doc

    doc = try_meson_doc(session)
    if doc is None:
        return []
    rel = "meson.build"
    script = project_version_script_text(doc)
    if "FIXED TO 0.0.0" in script or 'v="0.0.0"' in script or "v='0.0.0'" in script:
        return [Finding("ok", CODE, _("0.0.0 fallback present"), rel)]
    return [
        Finding(
            "note",
            CODE,
            _("no explicit 0.0.0 fallback for missing git/VERSION"),
            rel,
            fix=_('Keep fallback v="0.0.0" # FIXED TO 0.0.0, DO NOT MODIFY'),
        )
    ]
