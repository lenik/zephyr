# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0038: rpm.Requires.bash-shlib"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0038"
CODE = 'rpm.Requires.bash-shlib'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'error'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "bash RPM spec Requires bash-shlib"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    if session is None:
        return []

    del files
    from finding import Finding
    from i18n import _
    from lint.rpm_ctx import iter_specs

    if session.lang != "bash":
        return []
    from lib import project_uses_bash_shlib

    if not project_uses_bash_shlib(session.root):
        return []
    out = []
    for _path, rel, doc in iter_specs(session):
        reqs = " ".join(t.value for t in doc.tags_named("Requires"))
        if "bash-shlib" not in reqs and "bash-shlib" not in doc.source:
            out.append(
                Finding(
                    "error",
                    CODE,
                    _("bash-shlib used in sources but missing from Requires"),
                    rel,
                    fix=_("Requires:       bash-shlib  (same as debian Depends)"),
                )
            )
    return out
