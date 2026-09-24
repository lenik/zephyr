# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0037: rpm.makefile"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0037"
CODE = 'rpm.makefile'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'note'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "packaging/rpm/Makefile convenience targets"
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
    if path.is_file():
        return []
    return [
        Finding(
            "note",
            CODE,
            _("no packaging/rpm/Makefile convenience targets"),
            "packaging/rpm/Makefile",
            fix=_("Copy bash/packaging/rpm/Makefile (srpm/rpm via zfr version)."),
        )
    ]
