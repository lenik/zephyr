# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0003: ize.debian.control"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0003"
CODE = 'ize.debian.control'
PRIORITY = 30.0
DEPENDENCIES = []
GLOBS = ['/debian/']
TITLE = "Patch debian/control for zephyr style"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.debian_pkg import patch_debian_control
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        patch_debian_control(eng)
    return edits
