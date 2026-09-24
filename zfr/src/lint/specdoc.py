# SPDX-License-Identifier: AGPL-3.0-or-later
"""Lightweight RPM ``.spec`` document model (parse once, query by tag/section)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field


_TAG_RE = re.compile(
    r"^(?P<name>[A-Za-z][A-Za-z0-9()]*)\s*:\s*(?P<value>.*)$"
)
_MACRO_RE = re.compile(
    r"^%(?P<kind>global|define)\s+(?P<name>\S+)\s+(?P<value>.*)$"
)
# Section headers and common prep helpers that open a body region.
_SECTION_RE = re.compile(
    r"^%(?P<name>description|package|prep|build|install|check|files|changelog"
    r"|pre|post|preun|postun|triggerin|triggerun|triggerpostun)\b(?P<args>.*)$"
)
_AUTSETUP_RE = re.compile(r"^%autosetup\b(?P<args>.*)$")
_PATCH_DIRECTIVE_RE = re.compile(r"^%patch(?P<num>\d*)\b(?P<args>.*)$")


@dataclass
class SpecTag:
    """Preamble tag (``Name:``, ``Version:``, ``Patch0:``, …)."""

    name: str
    value: str
    line: int
    raw: str = ""


@dataclass
class SpecMacro:
    """``%global`` / ``%define`` at file scope (or anywhere matched)."""

    kind: str
    name: str
    value: str
    line: int


@dataclass
class SpecDirective:
    """Standalone directive such as ``%autosetup`` / ``%patch``."""

    name: str
    args: str
    line: int


@dataclass
class SpecSection:
    """A ``%prep`` / ``%files`` / … section with body text and line map."""

    name: str
    args: str
    line: int
    body: str = ""
    # (1-based line number, line text without trailing newline)
    lines: list[tuple[int, str]] = field(default_factory=list)


@dataclass
class SpecDoc:
    """Parsed ``.spec`` AST: tags, macros, sections, directives."""

    path: str = ""
    source: str = ""
    tags: list[SpecTag] = field(default_factory=list)
    macros: list[SpecMacro] = field(default_factory=list)
    sections: list[SpecSection] = field(default_factory=list)
    directives: list[SpecDirective] = field(default_factory=list)

    def tag(self, name: str) -> SpecTag | None:
        want = name.lower()
        for t in self.tags:
            if t.name.lower() == want:
                return t
        return None

    def tags_named(self, name: str) -> list[SpecTag]:
        want = name.lower()
        return [t for t in self.tags if t.name.lower() == want]

    def tags_matching(self, prefix: str) -> list[SpecTag]:
        """Tags whose name starts with *prefix* (case-insensitive), e.g. ``Patch``."""
        want = prefix.lower()
        return [t for t in self.tags if t.name.lower().startswith(want)]

    def macro(self, name: str) -> SpecMacro | None:
        for m in self.macros:
            if m.name == name:
                return m
        return None

    def section(self, name: str) -> SpecSection | None:
        want = name.lower()
        for s in self.sections:
            if s.name.lower() == want:
                return s
        return None

    def sections_named(self, name: str) -> list[SpecSection]:
        want = name.lower()
        return [s for s in self.sections if s.name.lower() == want]

    def files_body(self) -> str:
        sec = self.section("files")
        return sec.body if sec else ""

    def files_lines(self) -> list[str]:
        return [
            ln.strip()
            for _n, ln in (self.section("files").lines if self.section("files") else [])
            if ln.strip() and not ln.strip().startswith("#")
        ]

    def has_autosetup(self) -> bool:
        if any(d.name == "autosetup" for d in self.directives):
            return True
        prep = self.section("prep")
        if prep and re.search(r"(?m)^%autosetup\b", prep.body):
            return True
        return False

    def has_patch_directive(self) -> bool:
        if any(d.name.startswith("patch") for d in self.directives):
            return True
        prep = self.section("prep")
        if prep and re.search(r"(?m)^%patch\d*\b", prep.body):
            return True
        return False

    def contains(self, needle: str) -> bool:
        return needle in self.source

    def line_of(self, needle: str) -> int | None:
        if not needle:
            return None
        idx = self.source.find(needle)
        if idx < 0:
            return None
        return self.source.count("\n", 0, idx) + 1


def parse(text: str, path: str = "") -> SpecDoc:
    """Parse RPM ``.spec`` text into a ``SpecDoc`` (line-oriented, no rpm expansion)."""
    doc = SpecDoc(path=path, source=text)
    lines = text.splitlines()
    current: SpecSection | None = None
    body_buf: list[tuple[int, str]] = []

    def _close() -> None:
        nonlocal current, body_buf
        if current is not None:
            current.lines = list(body_buf)
            current.body = "\n".join(t for _n, t in body_buf)
            if body_buf and not current.body.endswith("\n") and text.endswith("\n"):
                pass
            doc.sections.append(current)
        current = None
        body_buf = []

    for i, raw in enumerate(lines, start=1):
        line = raw.rstrip("\n")
        # Directives / section headers take precedence over tags.
        sm = _SECTION_RE.match(line)
        if sm:
            _close()
            current = SpecSection(
                name=sm.group("name"),
                args=(sm.group("args") or "").strip(),
                line=i,
            )
            continue

        am = _AUTSETUP_RE.match(line)
        if am:
            doc.directives.append(
                SpecDirective(name="autosetup", args=(am.group("args") or "").strip(), line=i)
            )
            if current is not None:
                body_buf.append((i, line))
            continue

        pm = _PATCH_DIRECTIVE_RE.match(line)
        if pm:
            num = pm.group("num") or ""
            doc.directives.append(
                SpecDirective(
                    name=f"patch{num}",
                    args=(pm.group("args") or "").strip(),
                    line=i,
                )
            )
            if current is not None:
                body_buf.append((i, line))
            continue

        if current is not None:
            body_buf.append((i, line))
            continue

        # Preamble only (before first section).
        mm = _MACRO_RE.match(line)
        if mm:
            doc.macros.append(
                SpecMacro(
                    kind=mm.group("kind"),
                    name=mm.group("name"),
                    value=mm.group("value").strip(),
                    line=i,
                )
            )
            continue

        tm = _TAG_RE.match(line)
        if tm:
            doc.tags.append(
                SpecTag(
                    name=tm.group("name"),
                    value=tm.group("value").strip(),
                    line=i,
                    raw=line,
                )
            )
            continue

        # Conditional macros like %{!?version:%global version 0.0.0}
        if "%global" in line or "%define" in line:
            nested = re.search(
                r"%(global|define)\s+(\S+)\s+([^}\s]+)", line
            )
            if nested:
                doc.macros.append(
                    SpecMacro(
                        kind=nested.group(1),
                        name=nested.group(2),
                        value=nested.group(3).strip().rstrip("}"),
                        line=i,
                    )
                )

    _close()
    return doc
