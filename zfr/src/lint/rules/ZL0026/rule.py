# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0026: rpm.missing"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0026"
CODE = 'rpm.missing'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'note'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "Optional packaging/rpm/*.spec next to debian/"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    if session is None:
        return []

    del files
    from finding import Finding
    from i18n import _
    from lint.util import _specs

    if _specs(session.root):
        return []
    return [
        Finding(
            "note",
            CODE,
            _(
                "no packaging/rpm/*.spec (optional, but zephyr style includes RPM next to debian/)"
            ),
            "packaging/rpm/",
            fix=_(
                "Copy packaging/rpm/ from a language template; name the spec after the package "
                "(packaging/rpm/<Source>.spec, not zephyr.spec) and keep a Makefile using "
                "`zfr version`. Align Name/Summary/Requires/URL with debian/control. "
                "Or run `zfr ize`."
            ),
        )
    ]
