# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0034: rpm.Summary"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0034"
CODE = 'rpm.Summary'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'warn'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "RPM spec Summary matches debian Description"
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

    _src, pkg = debian_fields(session)
    desc = pkg.get("Description", "")
    deb_summary = desc.split("\n", 1)[0].strip() if desc else ""
    out = []
    for _path, rel, doc in iter_specs(session):
        summary = doc.tag("Summary")
        if summary and deb_summary and summary.value.strip() != deb_summary:
            out.append(
                Finding(
                    "warn",
                    CODE,
                    _("spec Summary does not match debian Description first line"),
                    rel,
                    line=summary.line,
                    fix=_("Summary:        {}").format(deb_summary),
                )
            )
    return out
