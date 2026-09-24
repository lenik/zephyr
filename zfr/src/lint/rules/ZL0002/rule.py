# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0002: source.size — ok when no ZL0001 warn-sized file."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from i18n import _

ID = "ZL0002"
CODE = "source.size"
PRIORITY = 100.0
DEPENDENCIES: list[str] = ["ZL0001"]
GLOBS = ["/{src,tests,apps,lib}/**/*"]
DEFAULT_SEVERITY = "ok"
IZEABLE = False
IZE_TARGETS = []
TITLE = "No oversized source files"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    del pathname, session
    return True


def lint(files: list[Path], session: Any = None) -> list:
    from finding import Finding
    from lint.rules.ZL0001.rule import exceeds_warn

    if session is None or getattr(session, "role", "") == "meta":
        return []
    if any(exceeds_warn(path, session) for path in files):
        return []
    return [Finding("ok", CODE, _("no oversized source files"))]
