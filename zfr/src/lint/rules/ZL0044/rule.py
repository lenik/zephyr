# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0044: rpm.files.mo"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0044"
CODE = 'rpm.files.mo'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "RPM %files covers gettext .mo catalogs"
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
    from ize.rpm_files import ships_gettext_mo

    if not ships_gettext_mo(session.root):
        return []
    out = []
    for _path, rel, doc in iter_specs(session):
        body = doc.files_body()
        files = doc.section("files")
        if "/locale/" in body and ".mo" in body:
            out.append(
                Finding(
                    "ok",
                    CODE,
                    _("%files covers gettext .mo catalogs Meson installs"),
                    rel,
                    line=files.line if files else None,
                )
            )
        else:
            out.append(
                Finding(
                    "error",
                    CODE,
                    _(
                        "%files omits gettext .mo; rpmbuild will reject unpackaged "
                        "locale/*/LC_MESSAGES/*.mo after meson install"
                    ),
                    rel,
                    line=files.line if files else None,
                    fix=_(
                        "%{_datadir}/locale/*/LC_MESSAGES/<domain>.mo  "
                        "(i18n.gettext domain, not always the project name). "
                        "Or run `zfr ize`."
                    ),
                )
            )
    return out
