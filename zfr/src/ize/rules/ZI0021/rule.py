# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0021: ize.c.bas"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0021"
CODE = 'ize.c.bas'
PRIORITY = 145.0
DEPENDENCIES = []
GLOBS = ['/src/', '/meson.build']
TITLE = "C-family bas i18n/logger/LOCALEDIR and gettext spacing"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.c_bas import ensure_c_bas
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        ensure_c_bas(eng)
    return edits
