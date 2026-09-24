# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0028: rpm.topdir"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0028"
CODE = 'rpm.topdir'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'ok'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "packaging/rpm/Makefile TOPDIR uses %_topdir"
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
    from pkgfields import makefile_uses_local_rpmbuild

    if not _specs(session.root):
        return []
    path, mk = rpm_makefile(session)
    if not mk or makefile_uses_local_rpmbuild(mk):
        return []
    return [
        Finding(
            "ok",
            CODE,
            _("packaging/rpm/Makefile TOPDIR uses %_topdir / $HOME/rpmbuild"),
            "packaging/rpm/Makefile",
        )
    ]
