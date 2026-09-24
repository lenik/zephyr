# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0041: rpm.debug_package.elf"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0041"
CODE = 'rpm.debug_package.elf'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'warn'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "debug_package %{nil} on ELF package"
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
            continue
        debug_nil = any(
            m.name == "debug_package" and "%{nil}" in m.value
            for m in doc.macros
        ) or re.search(r"(?m)^%global\s+debug_package\s+%\{nil\}", doc.source)
        if debug_nil:
            line = next(
                (m.line for m in doc.macros if m.name == "debug_package"),
                doc.line_of("%global debug_package"),
            )
            out.append(
                Finding(
                    "warn",
                    CODE,
                    _(
                        "%global debug_package %{nil} on a package with Meson "
                        "executable() — debuginfo would be useful"
                    ),
                    rel,
                    line=line,
                    fix=_("Drop %global debug_package %{nil} for ELF packages."),
                )
            )
    return out
