# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0004: layout.man"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0004"
CODE = 'layout.man'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/man/', '/docs/man/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0009', 'ZI0010', 'ZI0011']
TITLE = "AsciiDoc man page sources under man/"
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

    root = session.root
    adocs = list((root / "man").glob("*.adoc")) if (root / "man").is_dir() else []
    if adocs:
        return [
            Finding(
                "ok",
                CODE,
                _("AsciiDoc man sources: %s") % ", ".join(p.name for p in adocs),
                "man/",
            )
        ]
    return [
        Finding(
            "error",
            CODE,
            _("no man/*.adoc man page source"),
            "man/",
            fix=_(
                "Add man/<puff>.adoc and a meson custom_target with asciidoctor -b manpage "
                "(see any language template)."
            ),
        )
    ]
