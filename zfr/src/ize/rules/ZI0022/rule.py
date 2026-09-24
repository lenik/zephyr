# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0022: ize.posync"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0022"
CODE = 'ize.posync'
PRIORITY = 180.0
DEPENDENCIES = ['ZI0008']
GLOBS = ['/meson.build', '/scripts/', '/po/']
TITLE = "Externalize posync run_target to scripts/posync.sh"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.scripts import ensure_scripts_externalized
    if not (session.root / "po").is_dir():
        return EditList()
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        ensure_scripts_externalized(eng, targets=("posync",))
    return edits
