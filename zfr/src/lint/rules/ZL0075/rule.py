# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0075: lang.rust.cargo"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0075"
CODE = 'lang.rust.cargo'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'error'
IZEABLE = False
IZE_TARGETS = []
TITLE = "Rust Cargo.toml present"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None or session.lang != "rust":
        return []
    from finding import Finding
    from i18n import _

    if (session.root / "Cargo.toml").is_file():
        return []
    return [
        Finding(
            "error",
            CODE,
            _("missing Cargo.toml"),
            "Cargo.toml",
            fix=_("Rust zephyr projects keep Cargo.toml plus meson custom_target for the binary."),
        )
    ]
