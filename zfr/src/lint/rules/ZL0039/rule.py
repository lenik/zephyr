# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0039: rpm.substvar"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0039"
CODE = 'rpm.substvar'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'error'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "RPM Requires without Debian substvars"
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
        for tag in doc.tags:
            if tag.name not in {"Requires", "BuildRequires", "Recommends", "Suggests"}:
                continue
            if "${" in tag.value:
                out.append(
                    Finding(
                        "error",
                        CODE,
                        _(
                            "{} still contains Debian ${{…}} substvars "
                            "(rpmbuild treats them as literal deps)"
                        ).format(tag.name),
                        rel,
                        line=tag.line,
                        fix=_(
                            "Strip ${misc:Depends} / ${shlibs:Depends} etc. "
                            "(or run `zfr ize`)."
                        ),
                    )
                )
                break
    return out
