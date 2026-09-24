# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0093: i18n.po.placeholder"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0093"
CODE = 'i18n.po.placeholder'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/po/', '/man/', '/meson.build']
DEFAULT_SEVERITY = 'warn'
IZEABLE = False
IZE_TARGETS = []
TITLE = "gettext .po empty msgstr or omitted msgid-copy (keep-English field literals exempt)"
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
    from lint.i18n_check import (
        cached_po_catalog_scan,
        poedit_hint,
        required_locales,
        resolve_l10n_level,
    )

    level = resolve_l10n_level(session.l10n_level)
    required = required_locales(session.l10n_level)
    if level == "L0" or not required:
        return []
    scan = cached_po_catalog_scan(session)
    if scan is None:
        return []
    if not scan.placeholder_locales:
        return []

    keep_n = scan.keep_english_count
    keep_note = (
        _(
            " (%d packaging field/snippet msgids are keep-English and not counted)"
        )
        % keep_n
        if keep_n
        else ""
    )
    return [
        Finding(
            "warn",
            CODE,
            _("gettext catalog(s) have empty msgstr or omitted translations: %s")
            % ", ".join(scan.placeholder_locales[:8])
            + (
                ""
                if len(scan.placeholder_locales) <= 8
                else _(" (+%d more)") % (len(scan.placeholder_locales) - 8)
            )
            + keep_note,
            "po/",
            fix=_(
                "Empty msgstr and msgstr identical to msgid are omissions "
                "when a primary locale (zh_CN) translated the same msgid. "
                "Packaging field literals and code snippets that zh_CN also "
                "leaves in English do not need translation. %(poedit)s"
            )
            % {"poedit": poedit_hint()},
        )
    ]
