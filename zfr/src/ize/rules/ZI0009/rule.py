# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0009: ize.man.convert"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0009"
CODE = 'ize.man.convert'
PRIORITY = 90.0
DEPENDENCIES = []
GLOBS = ['/man/', '/docs/']
TITLE = "Convert groff man pages to man/*.adoc"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.meson import convert_manpages
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        convert_manpages(eng)
    return edits
