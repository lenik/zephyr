# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0014: ize.subst"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0014"
CODE = 'ize.subst'
PRIORITY = 140.0
DEPENDENCIES = ['ZI0008']
GLOBS = ['/meson.build', '/src/', '/apps/']
TITLE = "Replace hardcoded versions/paths with @VERSION@/@PREFIX@ / config.h"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.subst import subst_versions
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        subst_versions(eng)
    return edits
