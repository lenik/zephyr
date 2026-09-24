# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0016: ize.i18n.po-nowrap"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0016"
CODE = 'ize.i18n.po-nowrap'
PRIORITY = 160.0
DEPENDENCIES = []
GLOBS = ['/po/']
TITLE = "Rewrite source .po catalogs without line wrapping"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.i18n import ensure_po_no_wrap
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        ensure_po_no_wrap(eng)
    return edits
