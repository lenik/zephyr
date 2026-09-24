# SPDX-License-Identifier: AGPL-3.0-or-later
"""Bridge: session-scoped Ize engine and EditList capture for ize rules."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from lint.editlist import EditList
from lint.session import Session


def _sync_session_text(session: Session, rel: str, text: str) -> None:
    """Keep Session text/AST caches aligned with queued writes (chained rules)."""
    key = session._cache_key(rel)
    session._text[key] = text
    session._lines.pop(key, None)
    session._ast.pop(key, None)
    session._meson.pop(key, None)
    session.dirty_meson.discard(key)


def engine_for(session: Session, rule_code: str | None = None):
    """Return the session-scoped ``Ize`` engine, creating it on first use.

    When *rule_code* is given, set ``eng._current_rule`` so captured writes
    attribute to that rule.
    """
    eng = session.options.get("_ize_engine")
    if eng is None:
        from ize.engine import Ize

        eng = Ize(
            session.root,
            lang=session.lang,
            # Honour session dry-run so 2meson / side-effect steps match CLI -n.
            # File writes still go through the patched write_text → EditList path.
            dry_run=session.dry_run,
            do_man=session.do_man,
            do_subst=session.do_subst,
            do_mesonize=session.do_mesonize,
            do_commit=session.do_commit,
            author=session.author,
            verbose=session.verbose,
            color=session.options.get("color", "auto"),
            uncheck=[],
            only=[],
        )
        edits: EditList = session.options.setdefault("_ize_edits", EditList())

        def write_text(path: Path, text: str, detail: str, *, kind: str = "add") -> None:
            rel = str(path.relative_to(session.root)).replace("\\", "/") if path.is_absolute() else str(path)
            try:
                rel = str(Path(path).resolve().relative_to(session.root.resolve())).replace("\\", "/")
            except Exception:
                from lint.util import _rel

                rel = _rel(session.root, Path(path))
            existed = Path(path).is_file() if Path(path).is_absolute() else (session.root / rel).is_file()
            edits.write(
                rel,
                text,
                detail=detail,
                rule=eng._current_rule,
                kind="update" if existed else "add",
            )
            _sync_session_text(session, rel, text)
            eng.note("update" if existed else "add", rel, detail)

        def copy_file(src: Path, dest: Path, detail: str) -> None:
            try:
                rel = str(dest.resolve().relative_to(session.root.resolve())).replace("\\", "/")
            except Exception:
                from lint.util import _rel

                rel = _rel(session.root, dest)
            edits.copy(src, rel, detail=detail, rule=eng._current_rule, executable=True)
            eng.note("add", rel, detail)

        eng.write_text = write_text  # type: ignore[method-assign]
        eng.copy_file = copy_file  # type: ignore[method-assign]
        eng._editlist = edits  # type: ignore[attr-defined]
        eng.session = session
        session.options["_ize_engine"] = eng

    if rule_code is not None:
        eng._current_rule = rule_code
    return eng


@contextmanager
def capture_edits(session: Session) -> Iterator[EditList]:
    """Yield an EditList of edits produced inside the ``with`` block."""
    if "_ize_edits" not in session.options:
        engine_for(session)
    edits: EditList = session.options["_ize_edits"]
    before = len(edits.edits)
    chunk = EditList()
    try:
        yield chunk
    finally:
        chunk.edits = list(edits.edits[before:])
