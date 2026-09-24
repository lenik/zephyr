# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0021: meson.version_source"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0021"
CODE = 'meson.version_source'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0008', 'ZI0014']
TITLE = "Meson version from zfr version"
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
    from lint.meson_ast import project_call, project_version_script_text, try_meson_doc

    doc = try_meson_doc(session)
    if doc is None:
        return []
    rel = "meson.build"
    script = project_version_script_text(doc)
    call = project_call(doc)
    line = call.span.start_line if call is not None and call.span.start_line else None
    if "zfr version" in script:
        return [Finding("ok", CODE, _("version uses `zfr version`"), rel)]
    if "git describe" in script:
        return [
            Finding(
                "warn",
                CODE,
                _("version still uses inline git describe; zephyr style is `zfr version`"),
                rel,
                line=line,
                fix=_(
                    "In project(version: run_command(...)), prefer:\n"
                    "  v=$(zfr version 2>/dev/null || true)\n"
                    '  with fallback v="0.0.0" # FIXED TO 0.0.0, DO NOT MODIFY\n'
                    "See bash/meson.build in the zephyr tree."
                ),
            )
        ]
    return [
        Finding(
            "warn",
            CODE,
            _("could not find `zfr version` or git describe in project version"),
            rel,
            fix=_("Use `zfr version` for project() version (see bash/meson.build)."),
        )
    ]
