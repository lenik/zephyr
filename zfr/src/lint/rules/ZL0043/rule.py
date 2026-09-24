# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0043: rpm.files.puff"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0043"
CODE = 'rpm.files.puff'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'error'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "RPM %files lists template puff placeholder"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    if session is None:
        return []

    del files
    from finding import Finding
    from i18n import _
    from lib import TEMPLATE_PUFF
    from lint.rpm_ctx import iter_specs

    out = []
    for _path, rel, doc in iter_specs(session):
        body = doc.files_body()
        if TEMPLATE_PUFF in body or "some_puff1" in body:
            files = doc.section("files")
            out.append(
                Finding(
                    "error",
                    CODE,
                    _("RPM %files still lists template puff {}").format(TEMPLATE_PUFF),
                    rel,
                    line=files.line if files else None,
                    fix=_(
                        "Replace {} with real command names (or run `zfr ize`)."
                    ).format(TEMPLATE_PUFF),
                )
            )
    return out
