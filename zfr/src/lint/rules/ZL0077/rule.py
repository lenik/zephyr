# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0077: tokens.template — template/meta trees may keep placeholders."""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0077"
CODE = 'tokens.template'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'ok'
IZEABLE = False
IZE_TARGETS = []
TITLE = "Template puff tokens expected in meta/template"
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

    if session.role == "app":
        return []
    return [
        Finding(
            "ok",
            CODE,
            _("%s tree may contain zephyr/some_puff1 placeholders (expected)")
            % session.role,
        )
    ]
