# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0076: lang.go.mod"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0076"
CODE = 'lang.go.mod'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'error'
IZEABLE = False
IZE_TARGETS = []
TITLE = "Go go.mod present"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None or session.lang != "go":
        return []
    from finding import Finding
    from i18n import _

    if (session.root / "go.mod").is_file():
        return []
    return [
        Finding(
            "error",
            CODE,
            _("missing go.mod"),
            "go.mod",
            fix=_("Add go.mod; meson should `go build` with -X main.buildVersion from meson.project_version()."),
        )
    ]
