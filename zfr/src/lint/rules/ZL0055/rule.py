# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0055: i18n.man.coverage"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0055"
CODE = 'i18n.man.coverage'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/po/', '/man/', '/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = False
IZE_TARGETS = []
TITLE = "Whole-document man translations for level"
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
    from l10n import canonical_locale, resolve_present_locale
    from lint.i18n_check import linguas_set, required_locales, resolve_l10n_level

    level = resolve_l10n_level(session.l10n_level)
    required = required_locales(session.l10n_level)
    if level == "L0" or not required:
        return []

    root = session.root
    po = root / "po"
    docs = root / "man"
    english_adocs = (
        [p for p in docs.glob("*.adoc") if p.is_file()] if docs.is_dir() else []
    )
    if not english_adocs:
        return []

    # Whole-document man locale coverage tracks gettext: without po/, L1 man
    # translations are optional (same as ZL0051 i18n.po note). Meta without po/
    # skips man findings (legacy early-return when po/ is absent).
    if not po.is_dir():
        if session.role == "meta":
            return []
        return [
            Finding(
                "ok",
                CODE,
                _("no po/: man locale translations not required"),
                "man/",
            )
        ]

    present = linguas_set(session)
    missing_man: list[str] = []
    for adoc in english_adocs:
        for loc in required:
            resolved = resolve_present_locale(loc, present)
            man_loc = resolved or canonical_locale(loc)
            path = docs / man_loc / adoc.name
            rel = f"man/{man_loc}/{adoc.name}"
            if not path.is_file():
                missing_man.append(rel)
    if missing_man:
        return [
            Finding(
                "warn",
                CODE,
                _("missing whole-document man translations for %(level)s: %(files)s")
                % {"level": level, "files": ", ".join(missing_man)},
                "man/",
                fix=_(
                    "Hand-translate man/<locale>/<name>.adoc (full document, not po4a). "
                    "%(level)s requires: %(locales)s."
                )
                % {"level": level, "locales": ", ".join(required)},
            )
        ]
    return [
        Finding(
            "ok",
            CODE,
            _("%s whole-document man translations present") % level,
            "man/",
        )
    ]
