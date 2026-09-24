# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0020: ize.rpm.leftover"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0020"
CODE = 'ize.rpm.leftover'
PRIORITY = 135.0
DEPENDENCIES = []
GLOBS = ['/rpmbuild/', '/']
TITLE = "Remove project-local rpmbuild/ leftover tree"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.rpm import remove_local_rpmbuild
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        remove_local_rpmbuild(eng)
    return edits
