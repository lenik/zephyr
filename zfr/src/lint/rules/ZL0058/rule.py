# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0058: identity.meson.project"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0058"
CODE = 'identity.meson.project'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/debian/control', '/meson.build', '/packaging/rpm/']
DEFAULT_SEVERITY = 'ok'
IZEABLE = False
IZE_TARGETS = []
TITLE = "meson project name"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []
    from finding import Finding
    from i18n import _
    from pkgfields import _meson_project_fields

    root = session.root
    role = session.role
    meson = _meson_project_fields(root)
    meson_name = meson.get("name") or ""
    if role == "app":
        if not meson_name:
            return []
        expected = root.name
        if meson_name != expected:
            return [
                Finding(
                    "error",
                    "identity.meson.project",
                    _("%(label)s is %(val)r, expected %(expected)r (directory name)")
                    % {
                        "label": "meson.project",
                        "val": meson_name,
                        "expected": expected,
                    },
                    "meson.build",
                    fix=_(
                        "Set %(label)s to %(expected)r, or rename the directory. "
                        "Use `zfr rename %(expected)s` if leftover template names remain."
                    )
                    % {"label": "meson.project", "expected": expected},
                )
            ]
        return [
            Finding(
                "ok",
                "identity.meson.project",
                _("%(label)s=%(val)s") % {"label": "meson.project", "val": meson_name},
            )
        ]
    if meson_name:
        return [
            Finding(
                "ok",
                "identity.meson.project",
                _("meson project name=%s") % meson_name,
            )
        ]
    return []
