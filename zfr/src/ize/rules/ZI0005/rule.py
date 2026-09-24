# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0005: ize.debian.docs"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0005"
CODE = 'ize.debian.docs'
PRIORITY = 50.0
DEPENDENCIES = []
GLOBS = ['/debian/', '/man/']
TITLE = "Sync debian/docs with installed mans"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.debian_pkg import fix_debian_docs
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        fix_debian_docs(eng)
    return edits
