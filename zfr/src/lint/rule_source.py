# SPDX-License-Identifier: AGPL-3.0-or-later
"""Rule implementation sources for lint/ize browse (no README)."""

from __future__ import annotations

import html
from functools import lru_cache
from pathlib import Path

from .docs import _rule_dir

_MAX_BYTES = 256 * 1024


def _is_readme(name: str) -> bool:
    low = name.lower()
    return low == "readme" or low.startswith("readme.") or low.startswith("readme-")


def rule_source_paths(rule_id: str) -> list[Path]:
    """Non-readme files in the rule directory (``rule.py`` and helpers)."""
    folder = _rule_dir(rule_id)
    if not folder.is_dir():
        return []
    out: list[Path] = []
    for path in folder.iterdir():
        if not path.is_file():
            continue
        name = path.name
        if name.startswith(".") or name == "__init__.py":
            continue
        if _is_readme(name) or name.lower().endswith(".md"):
            continue
        out.append(path)
    out.sort(key=lambda p: (p.name != "rule.py", p.name.lower()))
    return out


def _formatter():
    from pygments.formatters import HtmlFormatter

    return HtmlFormatter(style="friendly", cssclass="hl", linenos="table", wrapcode=True)


@lru_cache(maxsize=1)
def highlight_css() -> str:
    """Pygments CSS for ``.src-code .hl`` (empty if pygments is missing)."""
    try:
        from pygments.formatters import HtmlFormatter
    except ImportError:
        return ""
    return HtmlFormatter(style="friendly", cssclass="hl").get_style_defs(".src-code")


def highlight_source(path: Path) -> str:
    """Return HTML for *path* (syntax-coloured when pygments is available)."""
    raw = path.read_bytes()[:_MAX_BYTES]
    text = raw.decode("utf-8", errors="replace")
    try:
        from pygments import highlight
        from pygments.lexers import get_lexer_for_filename
        from pygments.util import ClassNotFound
    except ImportError:
        return "<pre class='hl'>" + html.escape(text) + "</pre>"
    try:
        lexer = get_lexer_for_filename(path.name, text)
    except ClassNotFound:
        from pygments.lexers import TextLexer

        lexer = TextLexer()
    return highlight(text, lexer, _formatter())


def rule_source_payload(rule_id: str) -> dict[str, object]:
    files = []
    for path in rule_source_paths(rule_id):
        files.append({"name": path.name, "html": highlight_source(path)})
    return {"ok": True, "rule_id": rule_id, "css": highlight_css(), "files": files}
