# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0053: i18n.linguas.coverage"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0053"
CODE = 'i18n.linguas.coverage'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/po/', '/man/', '/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0018', 'ZI0015', 'ZI0016']
TITLE = "LINGUAS covers required locales"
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
    from l10n import resolve_present_locale
    from lib import RECOMMENDED_I18N_SOURCE
    from lint.i18n_check import linguas_set, required_locales, resolve_l10n_level

    level = resolve_l10n_level(session.l10n_level)
    required = required_locales(session.l10n_level)
    if level == "L0" or not required:
        return []
    if not (session.root / "po").is_dir():
        return []
    present = linguas_set(session)
    if not present:
        return []
    missing = [
        loc for loc in required if resolve_present_locale(loc, present) is None
    ]
    if missing:
        return [
            Finding(
                "warn",
                CODE,
                _("po/LINGUAS missing %(level)s locale(s): %(locales)s")
                % {"level": level, "locales": ", ".join(missing)},
                "po/LINGUAS",
                fix=_(
                    "Level %(level)s requires primaries: %(locales)s "
                    "(source %(source)s; legacy es→es_MX, pt→pt_BR). "
                    "Run `zfr i18n -b` to auto-generate child locales."
                )
                % {
                    "level": level,
                    "locales": ", ".join(missing),
                    "source": RECOMMENDED_I18N_SOURCE,
                },
            )
        ]
    return [
        Finding(
            "ok",
            CODE,
            _("po/LINGUAS covers %s primary locale set") % level,
            "po/LINGUAS",
        )
    ]
