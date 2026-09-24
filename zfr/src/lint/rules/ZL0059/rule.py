# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0059: identity.source_vs_meson"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0059"
CODE = 'identity.source_vs_meson'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/debian/control', '/meson.build', '/packaging/rpm/']
DEFAULT_SEVERITY = 'warn'
IZEABLE = False
IZE_TARGETS = []
TITLE = "debian Source matches meson project name"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []
    from finding import Finding
    from i18n import _
    from lint.util import _control
    from pkgfields import _meson_project_fields

    if session.role == "app":
        return []
    root = session.root
    meson = _meson_project_fields(root)
    src, _pkg, _ctl = _control(root)
    meson_name = meson.get("name") or ""
    source = src.get("Source") or ""
    if source and meson_name and source != meson_name:
        return [
            Finding(
                "warn",
                "identity.source_vs_meson",
                _("debian Source=%(source)r != meson project=%(meson)r")
                % {"source": source, "meson": meson_name},
                "debian/control",
                fix=_("Keep Source, Package, and meson project() name identical."),
            )
        ]
    return []
