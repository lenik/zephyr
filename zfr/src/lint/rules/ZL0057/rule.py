# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0057: identity.*"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0057"
CODE = 'identity.*'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/debian/control', '/meson.build', '/packaging/rpm/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = False
IZE_TARGETS = []
TITLE = "Directory name matches packaging identity"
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

    # Codes owned by more specific identity rules (not emitted by ZL0057 identity.*).
    _IDENTITY_SPECIFIC = frozenset(
        {
            "identity.meson.project",
            "identity.source_vs_meson",
            "identity.debian.Source",
            "identity.rpm.Name",
        }
    )

    if session.role != "app":
        return []
    root = session.root
    meson = _meson_project_fields(root)
    src, pkg, _ctl = _control(root)
    expected = root.name
    names = {
        "directory": expected,
        "meson.project": meson.get("name") or "",
        "debian.Source": src.get("Source") or "",
        "debian.Package": pkg.get("Package") or "",
    }
    out: list[Finding] = []
    for label, val in names.items():
        if not val:
            continue
        code = f"identity.{label}"
        if code in _IDENTITY_SPECIFIC:
            continue
        if val != expected:
            out.append(
                Finding(
                    "error",
                    code,
                    _("%(label)s is %(val)r, expected %(expected)r (directory name)")
                    % {"label": label, "val": val, "expected": expected},
                    "meson.build" if label.startswith("meson") else "debian/control",
                    fix=_(
                        "Set %(label)s to %(expected)r, or rename the directory. "
                        "Use `zfr rename %(expected)s` if leftover template names remain."
                    )
                    % {"label": label, "expected": expected},
                )
            )
        else:
            out.append(
                Finding("ok", code, _("%(label)s=%(val)s") % {"label": label, "val": val})
            )
    return out
