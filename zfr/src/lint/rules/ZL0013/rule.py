# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0013: debian.rules"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0013"
CODE = 'debian.rules'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/debian/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0004']
TITLE = "debian/rules uses dh meson debian/build"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []
    from finding import Finding
    from i18n import _

    rules = session.getTextFile("debian/rules")
    if not rules:
        return []
    if "buildsystem=meson" in rules and "debian/build" in rules:
        return [Finding("ok", "debian.rules", _("dh meson debian/build"), "debian/rules")]
    return [
        Finding(
            "warn",
            "debian.rules",
            _("debian/rules is not dh --buildsystem=meson --builddirectory=debian/build"),
            "debian/rules",
            # xgettext: no-python-format
            fix=_(
                "Use:\n#!/usr/bin/make -f\n\n%:\n\tdh $@ --buildsystem=meson --builddirectory=debian/build"
            ),
        )
    ]
