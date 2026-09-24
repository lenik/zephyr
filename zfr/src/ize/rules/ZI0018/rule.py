# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0018: ize.i18n.coverage"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0018"
CODE = 'ize.i18n.coverage'
PRIORITY = 150.0
DEPENDENCIES = []
GLOBS = ['/po/']
TITLE = "Ensure LINGUAS + .po for lint l10n level"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.i18n import ensure_i18n_coverage
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        ensure_i18n_coverage(eng)
    return edits
