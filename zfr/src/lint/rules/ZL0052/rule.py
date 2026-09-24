# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0052: i18n.linguas"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0052"
CODE = 'i18n.linguas'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/po/', '/man/', '/meson.build']
DEFAULT_SEVERITY = 'warn'
IZEABLE = True
IZE_TARGETS = ['ZI0018', 'ZI0015', 'ZI0016']
TITLE = "po/LINGUAS present when po/ exists"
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
    from lint.i18n_check import linguas_set, required_locales, resolve_l10n_level

    level = resolve_l10n_level(session.l10n_level)
    required = required_locales(session.l10n_level)
    if level == "L0" or not required:
        return []
    po = session.root / "po"
    if not po.is_dir():
        return []
    if linguas_set(session):
        return []
    return [
        Finding(
            "warn",
            CODE,
            _("po/ exists but po/LINGUAS is missing or empty"),
            "po/LINGUAS",
            fix=_(
                "Create po/LINGUAS listing at least:\n%(locales)s\n"
                "(English/%(source)s is the msgid source and is not listed.)"
            )
            % {
                "locales": "\n".join(required),
                "source": RECOMMENDED_I18N_SOURCE,
            },
        )
    ]
