# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0032: rpm.license"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0032"
CODE = 'rpm.license'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "RPM spec License AGPL-3.0-or-later"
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
    from lint.util import _AGPL

    out = []
    for _path, rel, doc in iter_specs(session):
        lic = doc.tag("License")
        if lic and _AGPL in lic.value:
            out.append(Finding("ok", CODE, _("License {}").format(_AGPL), rel, line=lic.line))
        elif lic:
            out.append(
                Finding(
                    "warn",
                    CODE,
                    _("spec License is not AGPL-3.0-or-later"),
                    rel,
                    line=lic.line,
                    fix=_("License:        {}").format(_AGPL),
                )
            )
        elif _AGPL in doc.source:
            out.append(Finding("ok", CODE, _("License {}").format(_AGPL), rel))
        else:
            out.append(
                Finding(
                    "warn",
                    CODE,
                    _("spec License is not AGPL-3.0-or-later"),
                    rel,
                    fix=_("License:        {}").format(_AGPL),
                )
            )
    return out
