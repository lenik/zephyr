# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0033: rpm.URL"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0033"
CODE = 'rpm.URL'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'warn'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "RPM spec URL matches debian Homepage"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    if session is None:
        return []

    del files
    from finding import Finding
    from i18n import _
    from lint.rpm_ctx import debian_fields, iter_specs

    src, _pkg = debian_fields(session)
    homepage = src.get("Homepage", "")
    out = []
    for _path, rel, doc in iter_specs(session):
        url = doc.tag("URL")
        if not url or not homepage:
            continue
        if url.value.rstrip("/") != homepage.rstrip("/"):
            out.append(
                Finding(
                    "warn",
                    CODE,
                    _("spec URL={!r} != debian Homepage={!r}").format(url.value, homepage),
                    rel,
                    line=url.line,
                    fix=_("Set URL: to the same Homepage as debian/control."),
                )
            )
    return out
