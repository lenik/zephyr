# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0001: ize.mesonize"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0001"
CODE = 'ize.mesonize'
PRIORITY = 10.0
DEPENDENCIES = []
GLOBS = ['/']
TITLE = "Convert Autotools/CMake with 2meson"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.convert import mesonize
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        mesonize(eng)
    return edits
