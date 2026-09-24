# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0019: meson.license"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0019"
CODE = 'meson.license'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0008', 'ZI0011', 'ZI0012']
TITLE = "meson license AGPL-3.0-or-later"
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
    from lint.meson_ast import kwarg_string, project_call, try_meson_doc
    from lint.util import _AGPL

    doc = try_meson_doc(session)
    if doc is None:
        return []
    rel = "meson.build"
    call = project_call(doc)
    license_val = kwarg_string(call, "license") if call is not None else None
    line = call.span.start_line if call is not None and call.span.start_line else None
    if license_val == _AGPL:
        return [Finding("ok", CODE, _("license %s") % _AGPL, rel)]
    return [
        Finding(
            "warn",
            CODE,
            _("meson license is not AGPL-3.0-or-later"),
            rel,
            line=line,
            fix=_("Set license: '%s' in project().") % _AGPL,
        )
    ]
