# SPDX-License-Identifier: AGPL-3.0-or-later
"""Shared helpers for debian.* lint rules."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def _meson_paths(root: Path, session: Any = None) -> list[str]:
    """Relative meson.build paths: top-level plus ``subdir()`` children."""
    top = root / "meson.build"
    if not top.is_file():
        return []
    rels = ["meson.build"]
    try:
        if session is not None:
            doc = session.meson_doc("meson.build")
        else:
            from lint.session import Session

            doc = Session(root=root).meson_doc("meson.build")
    except Exception:
        return rels
    from mesondoc.ast import StringLiteral

    for call in doc.find_calls("subdir"):
        if call.positional and isinstance(call.positional[0], StringLiteral):
            sub = f"{call.positional[0].value}/meson.build"
            if (root / sub).is_file():
                rels.append(sub)
    return rels


def _has_meson_executable(root: Path, session: Any = None) -> bool:
    """True when any meson.build under *root* has an ``executable()`` call."""
    from lint.meson_ast import has_executable_call

    for rel in _meson_paths(root, session=session):
        try:
            if session is not None:
                doc = session.meson_doc(rel)
            else:
                from lint.session import Session

                doc = Session(root=root).meson_doc(rel)
        except Exception:
            continue
        if has_executable_call(doc):
            return True
    return False
