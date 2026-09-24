# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0002: ize.scaffold"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0002"
CODE = 'ize.scaffold'
PRIORITY = 20.0
DEPENDENCIES = []
GLOBS = ['/']
TITLE = "Add missing language-template scaffold files"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.scaffold import add_missing_files
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        add_missing_files(eng)
    return edits
