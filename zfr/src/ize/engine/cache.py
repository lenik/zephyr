# SPDX-License-Identifier: AGPL-3.0-or-later
"""Project-file reads and parses through the shared lint/ize Session cache."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def cached_text(ize: Any, path: Path) -> str:
    """File text via the session when one is attached; otherwise one direct read."""
    session = getattr(ize, "session", None)
    if session is not None:
        return session.getTextFile(path)
    return path.read_text(encoding="utf-8", errors="ignore")


def cached_ast(ize: Any, path: Path) -> Any:
    """Type-specific AST via the session (parsed at most once)."""
    session = getattr(ize, "session", None)
    if session is None:
        from lint.session import Session

        session = Session(root=ize.root, lang=ize.lang)
        ize.session = session
    return session.parseFile(path)
