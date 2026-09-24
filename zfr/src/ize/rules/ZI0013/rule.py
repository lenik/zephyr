# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0013: ize.rpm"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0013"
CODE = 'ize.rpm'
PRIORITY = 130.0
DEPENDENCIES = []
GLOBS = ['/packaging/rpm/', '/debian/', '/meson.build']
TITLE = "Align packaging/rpm/Makefile and RPM spec with debian/Meson"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.rpm import ensure_rpm_spec
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        ensure_rpm_spec(eng)
    return edits
