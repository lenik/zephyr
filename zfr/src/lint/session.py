# SPDX-License-Identifier: AGPL-3.0-or-later
"""Lint/ize session: options plus on-demand file text and AST caches.

Each source file is read at most once. ``parseFile`` picks a parser from the
file type and parses that path at most once.
"""

from __future__ import annotations

import ast
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from lint.editlist import EditList


def _is_meson_name(name: str) -> bool:
    return name in {"meson.build", "meson.options"}


def _parse_python(text: str, filename: str) -> ast.AST:
    return ast.parse(text, filename=filename)


def _parse_json(text: str, filename: str) -> Any:
    del filename
    return json.loads(text)


def _parse_toml(text: str, filename: str) -> dict[str, Any]:
    del filename
    import tomllib

    return tomllib.loads(text)


def _parse_meson(text: str, filename: str) -> Any:
    try:
        from deps_path import ensure_mesondoc_on_path

        ensure_mesondoc_on_path()
        from mesondoc import parse
    except ImportError as exc:
        raise RuntimeError(
            "mesondoc is required for meson AST access (install python3-mesondoc)"
        ) from exc
    result = parse(text, path=filename)
    if result.root is None:
        errs = "; ".join(str(e) for e in result.errors) or "parse failed"
        raise RuntimeError(f"mesondoc failed to parse {filename}: {errs}")
    return result.root


def _parse_spec(text: str, filename: str) -> Any:
    from lint.specdoc import parse as parse_spec

    return parse_spec(text, path=filename)


def _parser_for(path: Path) -> Callable[[str, str], Any] | None:
    name = path.name
    if _is_meson_name(name):
        return _parse_meson
    suffix = path.suffix.lower()
    if suffix in {".py", ".pyi"}:
        return _parse_python
    if suffix == ".json":
        return _parse_json
    if suffix == ".toml":
        return _parse_toml
    if suffix == ".spec":
        return _parse_spec
    return None


@dataclass
class Session:
    """Shared context for a lint or ize run.

    Rules read sources through ``getTextFile`` / ``getTextFileLines`` and
    ``parseFile``. The session caches both so a path is read once and parsed
    once.
    """

    root: Path
    lang: str = "unknown"
    role: str = "app"
    l10n_level: str = "L1"
    name: str = ""
    dry_run: bool = False
    verbose: bool = False
    do_man: bool = True
    do_subst: bool = True
    do_mesonize: bool = True
    do_commit: bool = False
    author: str | None = None
    # Extra free-form options (lint/ize CLI flags, etc.)
    options: dict[str, Any] = field(default_factory=dict)

    _text: dict[str, str] = field(default_factory=dict, repr=False)
    _lines: dict[str, list[str]] = field(default_factory=dict, repr=False)
    _ast: dict[str, Any] = field(default_factory=dict, repr=False)
    _meson: dict[str, Any] = field(default_factory=dict, repr=False)
    dirty_meson: set[str] = field(default_factory=set)

    def rel(self, path: Path | str) -> str:
        p = Path(path)
        if p.is_absolute():
            try:
                return str(p.relative_to(self.root)).replace("\\", "/")
            except ValueError:
                return str(p).replace("\\", "/")
        return str(p).replace("\\", "/")

    def abspath(self, rel: str | Path) -> Path:
        return self.root / str(rel).lstrip("/")

    def _cache_key(self, path: Path | str) -> str:
        p = Path(path)
        if not p.is_absolute():
            p = self.root / p
        try:
            return p.resolve().relative_to(self.root.resolve()).as_posix()
        except ValueError:
            return str(p)

    def _disk_path(self, key: str) -> Path:
        if key.startswith("/") or (len(key) > 1 and key[1] == ":"):
            return Path(key)
        return self.root / key

    def getTextFile(self, path: Path | str) -> str:
        """Return file text, reading from disk at most once per path."""
        key = self._cache_key(path)
        if key not in self._text:
            try:
                self._text[key] = self._disk_path(key).read_text(
                    encoding="utf-8", errors="ignore"
                )
            except OSError:
                self._text[key] = ""
        return self._text[key]

    def getTextFileLines(self, path: Path | str) -> list[str]:
        """Return ``splitlines()`` of *path*, sharing the text cache."""
        key = self._cache_key(path)
        if key not in self._lines:
            self._lines[key] = self.getTextFile(path).splitlines()
        return self._lines[key]

    def parseFile(self, path: Path | str) -> Any:
        """Parse *path* with a type-specific parser, at most once.

        ``meson.build`` / ``meson.options`` → mesondoc ``BuildDoc``.
        ``.py`` → ``ast.AST``. ``.json`` → object. ``.toml`` → dict.
        ``.spec`` → ``lint.specdoc.SpecDoc``.
        Other types return the cached text (no second read, no second parse).
        """
        key = self._cache_key(path)
        if key in self._meson and key not in self._ast:
            self._ast[key] = self._meson[key]
        if key in self._ast:
            cached = self._ast[key]
            if isinstance(cached, Exception):
                raise cached
            return cached
        text = self.getTextFile(path)
        disk = self._disk_path(key)
        parser = _parser_for(disk)
        if parser is None:
            self._ast[key] = text
            return text
        try:
            node = parser(text, key)
        except Exception as exc:
            self._ast[key] = exc
            raise
        self._ast[key] = node
        if _is_meson_name(disk.name):
            self._meson[key] = node
        return node

    def meson_doc(self, rel: str = "meson.build") -> Any:
        """Return a mesondoc ``BuildDoc`` for *rel*, parsing once per session."""
        return self.parseFile(rel)

    def mark_meson_dirty(self, rel: str = "meson.build") -> None:
        key = rel.replace("\\", "/").lstrip("/")
        self.dirty_meson.add(key)
        # ensure loaded
        if key not in self._meson and (self.root / key).is_file():
            self.meson_doc(key)

    def set_meson_doc(self, rel: str, doc: Any) -> None:
        key = rel.replace("\\", "/").lstrip("/")
        self._meson[key] = doc
        self._ast[key] = doc
        self.dirty_meson.add(key)

    def flush_meson(self) -> EditList:
        """Serialize dirty meson ASTs to whole-file writes."""
        edits = EditList()
        if not self.dirty_meson:
            return edits
        from deps_path import ensure_mesondoc_on_path

        ensure_mesondoc_on_path()
        try:
            from mesondoc.print import format_preserve as _fmt
        except ImportError:
            from mesondoc.print.printer import format_build as _fmt  # type: ignore

        for key in sorted(self.dirty_meson):
            doc = self._meson.get(key)
            if doc is None:
                continue
            try:
                text = _fmt(getattr(doc, "source", "") or "", doc)
            except TypeError:
                text = _fmt(doc)  # type: ignore[misc]
            if not text.endswith("\n"):
                text += "\n"
            edits.write(key, text, detail="meson AST flush", rule="mesondoc")
            if hasattr(doc, "dirty"):
                doc.dirty = False
        self.dirty_meson.clear()
        return edits
