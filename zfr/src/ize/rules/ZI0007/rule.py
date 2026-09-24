# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0007: ize.stdfiles"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0007"
CODE = 'ize.stdfiles'
PRIORITY = 70.0
DEPENDENCIES = []
GLOBS = ['/']
TITLE = "Refresh LICENSE, .githooks, .cursor/rules from shipped zfr copies"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.scaffold import ensure_std_files
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        ensure_std_files(eng)
    return edits
