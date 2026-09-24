# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0015: ize.i18n.derive"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0015"
CODE = 'ize.i18n.derive'
PRIORITY = 170.0
DEPENDENCIES = ['ZI0018']
GLOBS = ['/po/', '/meson.build']
TITLE = "Meson build+install derived locale catalogs"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.i18n import derive_i18n_locales
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        derive_i18n_locales(eng)
    return edits
