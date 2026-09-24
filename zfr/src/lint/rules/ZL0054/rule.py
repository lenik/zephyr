# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0054: i18n.po.files"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0054"
CODE = 'i18n.po.files'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/po/', '/man/', '/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0018', 'ZI0015', 'ZI0016']
TITLE = "LINGUAS entries have matching .po files"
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
    from lint.i18n_check import linguas_set, required_locales, resolve_l10n_level

    level = resolve_l10n_level(session.l10n_level)
    required = required_locales(session.l10n_level)
    if level == "L0" or not required:
        return []
    po = session.root / "po"
    if not po.is_dir():
        return []
    present = linguas_set(session)
    if not present:
        return []

    missing_po = []
    for loc in required:
        resolved = resolve_present_locale(loc, present)
        if resolved is None:
            continue
        if not (po / f"{resolved}.po").is_file():
            missing_po.append(loc)
    if missing_po:
        return [
            Finding(
                "warn",
                CODE,
                _("LINGUAS entries without po/<locale>.po: %s") % ", ".join(missing_po),
                "po/",
                fix=_(
                    "For each locale: msginit -i <domain>.pot -o po/<locale>.po "
                    "-l <locale> --no-translator && msgmerge -U --no-wrap "
                    "po/<locale>.po <domain>.pot"
                ),
            )
        ]
    covered = [
        loc
        for loc in required
        if resolve_present_locale(loc, present)
        and (po / f"{resolve_present_locale(loc, present)}.po").is_file()
    ]
    if covered:
        return [
            Finding(
                "ok",
                CODE,
                _("%(level)s locale .po files present (%(count)d)")
                % {"level": level, "count": len(covered)},
                "po/",
            )
        ]
    return []
