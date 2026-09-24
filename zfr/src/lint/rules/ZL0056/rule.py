# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0056: i18n.man.english-copy"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0056"
CODE = 'i18n.man.english-copy'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/po/', '/man/', '/meson.build']
DEFAULT_SEVERITY = 'warn'
IZEABLE = False
IZE_TARGETS = []
TITLE = "Translated man still has English Name line"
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
    from l10n import EN_MAN_NAME, canonical_locale, resolve_present_locale
    from lint.i18n_check import linguas_set, required_locales, resolve_l10n_level

    level = resolve_l10n_level(session.l10n_level)
    required = required_locales(session.l10n_level)
    if level == "L0" or not required:
        return []

    root = session.root
    po = root / "po"
    docs = root / "man"
    if not po.is_dir():
        return []
    english_adocs = (
        [p for p in docs.glob("*.adoc") if p.is_file()] if docs.is_dir() else []
    )
    if not english_adocs:
        return []

    present = linguas_set(session)
    english_copies: list[str] = []
    for adoc in english_adocs:
        for loc in required:
            resolved = resolve_present_locale(loc, present)
            man_loc = resolved or canonical_locale(loc)
            path = docs / man_loc / adoc.name
            rel = f"man/{man_loc}/{adoc.name}"
            if not path.is_file():
                continue
            text = session.getTextFile(path)
            if not text and not path.is_file():
                continue
            if EN_MAN_NAME in text:
                english_copies.append(rel)
    if not english_copies:
        return []
    return [
        Finding(
            "warn",
            CODE,
            _("man translation still contains the English Name line: %s")
            % ", ".join(english_copies),
            "man/",
            fix=_(
                "Translate the Name line; do not leave the English wording. "
                "For long adoc, googletranslator with http-proxy "
                "http://localhost:8118 can help (not for gettext)."
            ),
        )
    ]
