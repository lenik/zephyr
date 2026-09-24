# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0027: rpm.topdir.local"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0027"
CODE = 'rpm.topdir.local'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'error'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "packaging/rpm/Makefile uses project-local rpmbuild"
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
    from lint.util import _line_of, _specs
    from pkgfields import makefile_uses_local_rpmbuild

    if not _specs(session.root):
        return []
    path, mk = rpm_makefile(session)
    if not mk or not makefile_uses_local_rpmbuild(mk):
        return []
    return [
        Finding(
            "error",
            CODE,
            _(
                "packaging/rpm/Makefile uses project-local <project>/rpmbuild; "
                "zephyr style uses %_topdir ($HOME/rpmbuild, "
                "override via ~/.rpmmacros)"
            ),
            "packaging/rpm/Makefile",
            line=_line_of(mk, "TOPDIR"),
            fix=_(
                "TOPDIR ?= $(shell rpm --eval '%{_topdir}' 2>/dev/null)\n"
                "ifeq ($(strip $(TOPDIR)),)\n"
                "TOPDIR := $(HOME)/rpmbuild\n"
                "endif\n"
                "And make clean remove only this package's artifacts "
                "(not rm -rf $(TOPDIR)). Or run `zfr ize`."
            ),
        )
    ]
