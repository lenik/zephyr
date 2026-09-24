# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZI0008: ize.meson.patch"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZI0008"
CODE = 'ize.meson.patch'
PRIORITY = 80.0
DEPENDENCIES = []
GLOBS = ['/meson.build']
TITLE = "Patch meson.build (version, license, docs, completion)"

def ize(files: list[Path], session: Any = None):
    del files
    from lint.editlist import EditList
    if session is None:
        return EditList()
    from ize._bridge import engine_for, capture_edits
    from ize.engine.meson import patch_meson_build
    eng = engine_for(session, CODE)
    with capture_edits(session) as edits:
        patch_meson_build(eng)
    return edits
