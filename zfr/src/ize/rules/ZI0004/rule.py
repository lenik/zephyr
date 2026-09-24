# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0004: ize.debian.rules"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0004"
CODE = 'ize.debian.rules'
PRIORITY = 40.0
DEPENDENCIES = ['ZI0003']
GLOBS = ['/debian/rules', '/debian/']
TITLE = "Align debian/rules with Meson dh helper"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.debian_pkg import ensure_debian_rules
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        ensure_debian_rules(eng)
    return edits
