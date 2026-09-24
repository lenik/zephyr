# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0017: ize.commit"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0017"
CODE = 'ize.commit'
PRIORITY = 900.0
DEPENDENCIES = []
GLOBS = ['/']
TITLE = "Bump patch version and git commit (--commit)"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.commit import commit_changes
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        commit_changes(eng)
    return edits
