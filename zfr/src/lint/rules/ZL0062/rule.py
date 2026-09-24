# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0062: lang.shared.name"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0062"
CODE = 'lang.shared.name'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'warn'
IZEABLE = False
IZE_TARGETS = []
TITLE = "Legacy example shared module name"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []
    from finding import Finding
    from i18n import _
    from lang import skips_shared_example
    from lint.util import find_example_shared_modules

    if session.role == "meta" or skips_shared_example(session.lang):
        return []
    out = []
    for path in find_example_shared_modules(session.root):
        if path.stem == "common_lib" or path.name.lower().startswith("common_lib."):
            out.append(
                Finding(
                    "warn",
                    CODE,
                    _("legacy example module %s; use commons or a specific name") % path.name,
                    session.rel(path),
                    fix=_(
                        "Rename to src/commons.* (template convention) or a project-specific "
                        "module name."
                    ),
                )
            )
    return out
