# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0089: i18n.po.quality"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0089"
CODE = 'i18n.po.quality'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/po/', '/man/', '/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = False
IZE_TARGETS = []
TITLE = "gettext .po completion (msgid-copy counts as untranslated; ≤20% ≈ missing)"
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

    if scan.low_completion:
        return [
            Finding(
                "warn",
                CODE,
                _("gettext catalog(s) effectively untranslated (≤20%%): %s")
                % ", ".join(scan.low_completion),
                "po/",
                fix=_(
                    "Empty msgstr and msgid→msgstr copies count as untranslated "
                    "(English variants en_AU/en_GB/… are exempt when msgid is English). "
                    "At ≤20%% completion, rewrite the whole .po by hand — do not write "
                    "patch/sed scripts. %(poedit)s"
                )
                % {"poedit": poedit_hint()},
            )
        ]
    if scan.ok_stats and not scan.placeholder_locales:
        return [
            Finding(
                "ok",
                CODE,
                _("gettext catalogs have usable translation coverage (%s)")
                % (
                    ", ".join(scan.ok_stats[:6])
                    + (
                        ""
                        if len(scan.ok_stats) <= 6
                        else _(" (+%d more)") % (len(scan.ok_stats) - 6)
                    )
                ),
                "po/",
            )
        ]
    if scan.ok_stats:
        return [
            Finding(
                "ok",
                CODE,
                _("gettext catalogs above 20%% completion (%s)")
                % (
                    ", ".join(scan.ok_stats[:6])
                    + (
                        ""
                        if len(scan.ok_stats) <= 6
                        else _(" (+%d more)") % (len(scan.ok_stats) - 6)
                    )
                ),
                "po/",
            )
        ]
    return []
