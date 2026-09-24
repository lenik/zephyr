# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0048: rpm.files.spurious_pkgdata"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0048"
CODE = 'rpm.files.spurious_pkgdata'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'error'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "RPM %files spurious package data path"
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
    from lint.rpm_ctx import iter_specs, project_name
    from ize.rpm_files import meson_rpm_files

    name = project_name(session)
    expected = meson_rpm_files(session.root, name)
    if not expected:
        return []
    out = []
    for _path, rel, doc in iter_specs(session):
        lines = doc.files_lines()
        files = doc.section("files")
        for ln in lines:
            if not re.fullmatch(r"%\{_datadir\}/%\{name\}/?\*?", ln):
                continue
            if not any(e.startswith("%{_datadir}/%{name}") for e in expected):
                line = None
                if files:
                    for n, text in files.lines:
                        if text.strip() == ln:
                            line = n
                            break
                out.append(
                    Finding(
                        "error",
                        CODE,
                        _(
                            "%files lists %{_datadir}/%{name}/ but Meson does "
                            "not install package data there (Directory not found)"
                        ),
                        rel,
                        line=line or (files.line if files else None),
                        fix=_(
                            "Remove the empty pkgdata line "
                            "(Java template leftover). Or run `zfr ize`."
                        ),
                    )
                )
            break
    return out
