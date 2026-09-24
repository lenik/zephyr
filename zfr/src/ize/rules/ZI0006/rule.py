# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0006: ize.changelog"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0006"
CODE = 'ize.changelog'
PRIORITY = 60.0
DEPENDENCIES = []
GLOBS = ['/debian/changelog', '/VERSION']
TITLE = "Ensure debian/changelog and VERSION file"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.debian_pkg import ensure_changelog_version
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        ensure_changelog_version(eng)
    return edits
