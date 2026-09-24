# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0010: ize.man.stub"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0010"
CODE = 'ize.man.stub'
PRIORITY = 100.0
DEPENDENCIES = []
GLOBS = ['/man/']
TITLE = "Create AsciiDoc man page stubs"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.meson import ensure_man_stubs
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        ensure_man_stubs(eng)
    return edits
