# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0011: ize.meson.man"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0011"
CODE = 'ize.meson.man'
PRIORITY = 110.0
DEPENDENCIES = ['ZI0008']
GLOBS = ['/meson.build', '/man/']
TITLE = "Add Meson asciidoctor man page targets"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.meson import patch_meson_man_targets
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        patch_meson_man_targets(eng)
    return edits
