# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0035: rpm.build"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0035"
CODE = 'rpm.build'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "RPM spec builds with Meson not autotools"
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

    out = []
    for _path, rel, doc in iter_specs(session):
        low = doc.source.lower()
        if "meson" in low and "%configure" not in doc.source:
            out.append(Finding("ok", CODE, _("spec uses Meson (not autotools)"), rel))
        elif "%configure" in doc.source or "autoreconf" in doc.source:
            out.append(
                Finding(
                    "error",
                    CODE,
                    _("spec still uses autotools; zephyr packages build with Meson"),
                    rel,
                    fix=_(
                        "%build: meson setup build --prefix=%{_prefix} ... && "
                        "meson compile -C build\n"
                        "%install: meson install -C build --destdir=%{buildroot}"
                    ),
                )
            )
    return out
