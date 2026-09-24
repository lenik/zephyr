# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0031: rpm.dynamic_version"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0031"
CODE = 'rpm.dynamic_version'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "RPM spec Version from zfr version"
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
    from lint.rpm_ctx import iter_specs

    out = []
    for _path, rel, doc in iter_specs(session):
        ver = doc.tag("Version")
        if ver is None:
            continue
        dynamic = (
            "%{version}" in ver.value
            or "%{!?version" in doc.source
            or "%{?version" in doc.source
        )
        if dynamic:
            out.append(
                Finding(
                    "ok",
                    CODE,
                    _("spec Version is dynamic %{version}"),
                    rel,
                    line=ver.line,
                )
            )
        elif re.search(r"^[0-9]", ver.value):
            out.append(
                Finding(
                    "error",
                    CODE,
                    _("spec Version is hardcoded; zephyr style injects `zfr version`"),
                    rel,
                    line=ver.line,
                    fix=_(
                        "Use Version: %{version} with %{!?version:%global version 0.0.0} "
                        "and freeze via packaging/rpm/Makefile (`zfr version` / `zfr version -r`)."
                    ),
                )
            )
    return out
