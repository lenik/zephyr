# SPDX-License-Identifier: AGPL-3.0-or-later
"""Load the ``zfr lint --browse`` shell from resource files."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from string import Template

_TITLE = "zfr lint"
_ASSETS = Path(__file__).resolve().parent / "browse_assets"
_THEMES = Path(__file__).resolve().parent.parent / "browse_themes"


def _browse_css() -> str:
    parts = [
        (_THEMES / "themes-web.css").read_text(encoding="utf-8"),
        (_THEMES / "bridge.css").read_text(encoding="utf-8"),
        (_ASSETS / "browse.css").read_text(encoding="utf-8"),
        (_THEMES / "source.css").read_text(encoding="utf-8"),
    ]
    return "\n".join(parts)


def _browse_js() -> str:
    return (
        (_THEMES / "catalog.js").read_text(encoding="utf-8")
        + "\n"
        + (_ASSETS / "browse.js").read_text(encoding="utf-8")
    )


@lru_cache(maxsize=8)
def _shell_html(default_lang: str = "en") -> str:
    """Return the browse SPA HTML (CSS/JS inlined from ``lint/browse_assets/``)."""
    html = (_ASSETS / "shell.html").read_text(encoding="utf-8")
    css = _browse_css()
    js = _browse_js()
    lang = (default_lang or "en").replace('"', "")
    return Template(html).safe_substitute(
        title=_TITLE, css=css, js=js, default_lang=lang
    )
