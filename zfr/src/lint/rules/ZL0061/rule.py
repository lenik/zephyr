# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0061: identity.rpm.Name"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0061"
CODE = 'identity.rpm.Name'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/debian/control', '/meson.build', '/packaging/rpm/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0013']
TITLE = "RPM spec Name matches package name"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []
    import re

    from finding import Finding
    from i18n import _
    from lint.util import _control, _line_of, _specs
    from pkgfields import _meson_project_fields

    root = session.root
    specs = _specs(root)
    if not specs:
        return []
    meson = _meson_project_fields(root)
    src, _pkg, _ctl = _control(root)
    text = session.getTextFile(specs[0])
    m = re.search(r"^Name:\s*(\S+)", text, re.M)
    spec_name = m.group(1) if m else ""
    want = src.get("Source") or meson.get("name") or root.name
    if spec_name and want and spec_name != want:
        return [
            Finding(
                "error",
                "identity.rpm.Name",
                _("spec Name=%(spec)r != debian/meson name %(want)r")
                % {"spec": spec_name, "want": want},
                session.rel(specs[0]),
                line=_line_of(text, "Name:"),
                fix=_("Set Name: %s in the spec (same as debian Source).") % want,
            )
        ]
    if spec_name:
        return [
            Finding(
                "ok",
                "identity.rpm.Name",
                _("spec Name=%s") % spec_name,
                session.rel(specs[0]),
            )
        ]
    return []
