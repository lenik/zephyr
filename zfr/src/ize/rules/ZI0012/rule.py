# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0012: ize.completion"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0012"
CODE = 'ize.completion'
PRIORITY = 120.0
DEPENDENCIES = []
GLOBS = ['/']
TITLE = "Add bash-completion stubs for command puffs"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.scaffold import ensure_completion
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        ensure_completion(eng)
    return edits
