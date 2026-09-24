# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0082: i18n.po.wrap"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0082"
CODE = 'i18n.po.wrap'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/po/', '/man/', '/meson.build']
DEFAULT_SEVERITY = 'warn'
IZEABLE = True
IZE_TARGETS = ['ZI0016']
TITLE = "gettext .po catalogs use --no-wrap (no line wrapping)"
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
    from lint.i18n_check import cached_po_catalog_scan, required_locales, resolve_l10n_level

    level = resolve_l10n_level(session.l10n_level)
    required = required_locales(session.l10n_level)
    if level == "L0" or not required:
        return []
    scan = cached_po_catalog_scan(session)
    if scan is None:
        return []
    if scan.wrapped:
        return [
            Finding(
                "warn",
                CODE,
                _("gettext catalogs use line wrapping: %s") % ", ".join(scan.wrapped),
                "po/",
                fix=_(
                    "Run `zfr ize` (ZI0016) or `msgcat --no-wrap -o file.po file.po` "
                    "on each catalog; use msgmerge --no-wrap when updating from .pot."
                ),
            )
        ]
    if scan.has_po_files:
        return [
            Finding(
                "ok",
                CODE,
                _("gettext catalogs use --no-wrap (no line wrapping)"),
                "po/",
            )
        ]
    return []
