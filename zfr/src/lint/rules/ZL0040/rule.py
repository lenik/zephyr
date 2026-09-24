# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0040: rpm.noarch.elf"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0040"
CODE = 'rpm.noarch.elf'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'error'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "noarch RPM with Meson executable()"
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

    if not has_meson_executable(session.root):
        return []
    out = []
    for _path, rel, doc in iter_specs(session):
        ba = doc.tag("BuildArch")
        if ba and re.search(r"\bnoarch\b", ba.value):
            out.append(
                Finding(
                    "error",
                    CODE,
                    _(
                        "BuildArch: noarch but Meson has executable(); "
                        "rpmbuild rejects arch-dependent binaries in a noarch package"
                    ),
                    rel,
                    line=ba.line,
                    fix=_(
                        "Remove BuildArch: noarch (and %global debug_package %{nil} "
                        "if present). Or run `zfr ize`."
                    ),
                )
            )
    return out
