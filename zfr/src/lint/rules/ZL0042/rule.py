# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0042: rpm.noarch.script"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0042"
CODE = 'rpm.noarch.script'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'error'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "Script-only RPM needs BuildArch: noarch"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    if session is None:
        return []

    del files
    import re
    from finding import Finding
    from i18n import _
    from lint.rpm_ctx import iter_specs
    from lint.rpm_util import has_meson_executable

    if has_meson_executable(session.root):
        return []
    if session.lang not in {"bash", "python", "perl", "java", "ruby", "typescript"}:
        return []
    out = []
    for _path, rel, doc in iter_specs(session):
        ba = doc.tag("BuildArch")
        if ba and re.search(r"\bnoarch\b", ba.value):
            continue
        name = doc.tag("Name")
        lic = doc.tag("License")
        out.append(
            Finding(
                "error",
                CODE,
                _(
                    "script-only package lacks BuildArch: noarch; "
                    "rpmbuild then builds an empty debuginfo and fails "
                    "(Empty %files file debugfiles.list)"
                ),
                rel,
                line=(name.line if name else (lic.line if lic else None)),
                fix=_(
                    "Add `BuildArch: noarch` and "
                    "`%global debug_package %{nil}` (or run `zfr ize`)."
                ),
            )
        )
    return out
