# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0063: lang.shared.example"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0063"
CODE = 'lang.shared.example'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'note'
IZEABLE = False
IZE_TARGETS = []
TITLE = "Template-only shared example module"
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
    # Prefer commons over legacy common_lib; if common_lib is present ZL0062 owns it.
    has_common_lib = False
    modules = find_example_shared_modules(session.root)
    for path in modules:
        if path.stem == "common_lib" or path.name.lower().startswith("common_lib."):
            has_common_lib = True
            break
    if has_common_lib or not modules:
        return []
    names = ", ".join(p.name for p in modules)
    return [
        Finding(
            "note",
            CODE,
            _("%s is only a template example; can be removed if unnecessary") % names,
            session.rel(modules[0]),
            fix=_(
                "commons.* is only a template example for shared helpers and can be "
                "removed if unnecessary. Prefer a concrete module name in real projects "
                "(e.g. stream_copy.py, bulk.h). clib/cpplib keep lib.c/lib.cpp as their "
                "shared library entry."
            ),
        )
    ]
