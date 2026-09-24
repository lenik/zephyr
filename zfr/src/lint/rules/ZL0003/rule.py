# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0003: layout.*"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0003"
CODE = 'layout.*'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0002', 'ZI0007', 'ZI0006', 'ZI0012']
TITLE = "Required layout file present or missing"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    del pathname, session
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []

    from finding import Finding
    from i18n import _
    from lint.util import _has_file

    out: list[Finding] = []
    required = [
        ("meson.build", "meson.build", _("Add a top-level meson.build with project(...).")),
        ("LICENSE", "LICENSE", _("Run `zfr ize` (or `zfr create`) to install the standard AGPL-3.0 LICENSE.")),
        ("README.md", "README.md", _("Add README.md describing this project.")),
        ("debian/control", "debian/control", _("Add debian/ packaging (copy debian/ from the language template).")),
        ("debian/changelog", "debian/changelog", _("Add debian/changelog (zfr create writes one; or use dch).")),
        ("debian/copyright", "debian/copyright", _("Add debian/copyright in machine-readable format, License: AGPL-3+.")),
        ("debian/rules", "debian/rules", _("Add debian/rules using dh --buildsystem=meson --builddirectory=debian/build.")),
        ("debian/source/format", "debian/source/format", _("Add debian/source/format (typically '3.0 (native)').")),
    ]
    for code, rel, fix in required:
        finding_code = f"layout.{code.replace('/', '.')}"
        if _has_file(session.root, rel):
            out.append(Finding("ok", finding_code, _("present: %s") % rel, rel))
        else:
            out.append(
                Finding("error", finding_code, _("missing %s") % rel, rel, fix=fix)
            )

    zh_readme = "README-zh_CN.md"
    if _has_file(session.root, zh_readme):
        out.append(
            Finding("ok", "layout.README-zh_CN.md", _("present: %s") % zh_readme, zh_readme)
        )
    else:
        out.append(
            Finding(
                "warn",
                "layout.README-zh_CN.md",
                _("missing %s") % zh_readme,
                zh_readme,
                fix=_(
                    "Add README-zh_CN.md (Simplified Chinese summary), matching other "
                    "zephyr templates (legacy README-zh.md was renamed)."
                ),
            )
        )
    return out