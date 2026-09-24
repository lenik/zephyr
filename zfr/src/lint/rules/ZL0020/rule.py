# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0020: meson.project_*"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0020"
CODE = 'meson.project_*'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0008', 'ZI0011', 'ZI0012']
TITLE = "meson project_author/email/year"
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
    from lint.meson_ast import has_assignment, try_meson_doc

    doc = try_meson_doc(session)
    if doc is None:
        return []
    rel = "meson.build"
    out: list = []
    for var in ("project_author", "project_email", "project_year"):
        if has_assignment(doc, var):
            out.append(Finding("ok", f"meson.{var}", _("%s set") % var, rel))
        else:
            out.append(
                Finding(
                    "warn",
                    f"meson.{var}",
                    _("missing %s (used for man pages)") % var,
                    rel,
                    fix=_(
                        "Set %s next to project(), then pass -a project-author/email/year to asciidoctor."
                    )
                    % var,
                )
            )
    return out
