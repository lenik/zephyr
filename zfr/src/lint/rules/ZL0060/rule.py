# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0060: identity.debian.Source"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0060"
CODE = 'identity.debian.Source'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/debian/control', '/meson.build', '/packaging/rpm/']
DEFAULT_SEVERITY = 'ok'
IZEABLE = False
IZE_TARGETS = []
TITLE = "debian Source field"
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

    root = session.root
    role = session.role
    meson = _meson_project_fields(root)
    src, _pkg, _ctl = _control(root)
    source = src.get("Source") or ""
    meson_name = meson.get("name") or ""
    if role == "app":
        if not source:
            return []
        expected = root.name
        if source != expected:
            return [
                Finding(
                    "error",
                    "identity.debian.Source",
                    _("%(label)s is %(val)r, expected %(expected)r (directory name)")
                    % {
                        "label": "debian.Source",
                        "val": source,
                        "expected": expected,
                    },
                    "debian/control",
                    fix=_(
                        "Set %(label)s to %(expected)r, or rename the directory. "
                        "Use `zfr rename %(expected)s` if leftover template names remain."
                    )
                    % {"label": "debian.Source", "expected": expected},
                )
            ]
        return [
            Finding(
                "ok",
                "identity.debian.Source",
                _("%(label)s=%(val)s") % {"label": "debian.Source", "val": source},
            )
        ]
    # Non-app: ok when source present and matches meson (mismatch is source_vs_meson).
    if source and (not meson_name or source == meson_name):
        return [Finding("ok", "identity.debian.Source", _("Source=%s") % source)]
    return []
