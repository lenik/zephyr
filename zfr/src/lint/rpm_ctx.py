# SPDX-License-Identifier: AGPL-3.0-or-later
"""Shared helpers for RPM lint rules (spec AST via Session.parseFile)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterator

from lint.specdoc import SpecDoc
from lint.util import _control, _rel, _specs


def project_name(session: Any) -> str:
    from pkgfields import _meson_project_fields

    src, _pkg, _ctl = _control(session.root)
    return (
        src.get("Source")
        or _meson_project_fields(session.root).get("name")
        or session.root.name
    )


def debian_fields(session: Any) -> tuple[dict[str, str], dict[str, str]]:
    src, pkg, _ctl = _control(session.root)
    return src, pkg


def iter_specs(session: Any) -> Iterator[tuple[Path, str, SpecDoc]]:
    """Yield ``(path, rel, SpecDoc)`` for each ``*.spec`` (parsed at most once)."""
    for path in _specs(session.root):
        doc = session.parseFile(path)
        yield path, _rel(session.root, path), doc


def rpm_makefile(session: Any) -> tuple[Path, str]:
    """Return ``(makefile_path, text)``; text empty if missing."""
    from pkgfields import resolve_rpm_dir

    path = resolve_rpm_dir(session.root) / "Makefile"
    if not path.is_file():
        return path, ""
    return path, session.getTextFile(path)
