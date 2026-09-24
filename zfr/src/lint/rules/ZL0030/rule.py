# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0030: rpm.topdir.leftover"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0030"
CODE = 'rpm.topdir.leftover'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'warn'
IZEABLE = True
IZE_TARGETS = ['ZI0020']
TITLE = "Project-local rpmbuild/ directory"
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
    if not mk:
        return []
    local_tree = session.root / "rpmbuild"
    if not local_tree.is_dir():
        return []
    return [
        Finding(
            "warn",
            CODE,
            _(
                "project-local rpmbuild/ directory present; "
                "builds should use %_topdir ($HOME/rpmbuild)"
            ),
            "rpmbuild/",
            fix=_("Remove rpmbuild/ after migrating; safe to delete."),
        )
    ]
