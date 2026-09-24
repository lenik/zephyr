# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0051: i18n.po"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0051"
CODE = 'i18n.po'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/po/', '/man/', '/meson.build']
DEFAULT_SEVERITY = 'note'
IZEABLE = True
IZE_TARGETS = ['ZI0018', 'ZI0015', 'ZI0016']
TITLE = "Optional po/ gettext directory"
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
    from lib import RECOMMENDED_I18N_SOURCE
    from lint.i18n_check import required_locales, resolve_l10n_level

    level = resolve_l10n_level(session.l10n_level)
    required = required_locales(session.l10n_level)
    if level == "L0" or not required:
        return []
    if (session.root / "po").is_dir():
        return []
    if session.role == "meta":
        return []
    return [
        Finding(
            "note",
            CODE,
            _("no po/ directory (optional unless the project uses gettext)"),
            fix=_(
                "If the app is translated, add po/ with LINGUAS + *.po and "
                "i18n.gettext() in meson.build. Required locales at "
                "%(level)s: %(locales)s (source language %(source)s)."
            )
            % {
                "level": level,
                "locales": ", ".join(required),
                "source": RECOMMENDED_I18N_SOURCE,
            },
        )
    ]
