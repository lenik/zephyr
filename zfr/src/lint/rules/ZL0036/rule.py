# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0036: rpm.makefile.version"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0036"
CODE = 'rpm.makefile.version'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "packaging/rpm/Makefile calls zfr version"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    if session is None:
        return []

    del files
    from finding import Finding
    from i18n import _
    from lint.rpm_ctx import rpm_makefile
    from lint.util import _specs

    if not _specs(session.root):
        return []
    path, mk = rpm_makefile(session)
    if not path.is_file():
        return []
    if "zfr version" in mk:
        return [
            Finding(
                "ok",
                CODE,
                _("Makefile uses `zfr version`"),
                "packaging/rpm/Makefile",
            )
        ]
    return [
        Finding(
            "warn",
            CODE,
            _("packaging/rpm/Makefile does not call `zfr version`"),
            "packaging/rpm/Makefile",
            fix=_(
                'VERSION := $(shell cd "$(SRCDIR)" && zfr version)\n'
                'RPM_VERSION := $(shell cd "$(SRCDIR)" && zfr version -r)'
            ),
        )
    ]
