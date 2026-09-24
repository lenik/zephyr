# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0050: i18n.l10n-level"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0050"
CODE = 'i18n.l10n-level'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/po/', '/man/', '/meson.build']
DEFAULT_SEVERITY = 'ok'
IZEABLE = False
IZE_TARGETS = []
TITLE = "Configured l10n coverage level"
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
    from lint.i18n_check import required_locales, resolve_l10n_level

    level = resolve_l10n_level(session.l10n_level)
    required = required_locales(session.l10n_level)
    if level == "L0" or not required:
        return [
            Finding(
                "ok",
                CODE,
                _("l10n level %s: no locale coverage required") % level,
            )
        ]
    return [
        Finding(
            "ok",
            CODE,
            _("l10n level %(level)s (%(count)d locales)")
            % {"level": level, "count": len(required)},
        )
    ]
