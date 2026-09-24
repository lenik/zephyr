# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0084: meson.foreach_puff"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0084"
CODE = 'meson.foreach_puff'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0008', 'ZI0014']
TITLE = "At most one foreach puff man-page loop in meson.build"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    del pathname, session
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []
    from finding import Finding
    from i18n import _
    from lint.meson_ast import count_foreach_puff_man_loops, try_meson_doc

    doc = try_meson_doc(session)
    if doc is None:
        return []
    rel = "meson.build"
    n_foreach = count_foreach_puff_man_loops(doc)
    if n_foreach > 1:
        return [
            Finding(
                "warn",
                CODE,
                _("meson.build has %s foreach puff man loops; keep exactly one") % n_foreach,
                rel,
                fix=_(
                    "Merge into a single `foreach puff : puffs` (or apps.keys()) loop. "
                    "`zfr ize` consolidates duplicate puffs foreach blocks "
                    "(legacy man_puffs is rewritten to puffs)."
                ),
            )
        ]
    if n_foreach == 1:
        return [
            Finding(
                "ok",
                CODE,
                _("single foreach puff man loop"),
                rel,
            )
        ]
    return []
