# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0045: rpm.files.locale_man"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0045"
CODE = 'rpm.files.locale_man'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "RPM %files covers locale man pages"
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
    from ize.rpm_files import ships_locale_mans

    if not ships_locale_mans(session.root):
        return []
    out = []
    for _path, rel, doc in iter_specs(session):
        body = doc.files_body()
        files = doc.section("files")
        if "%{_mandir}/*/man" in body or re.search(r"%\{_mandir\}/\*/man[0-9]", body):
            out.append(
                Finding(
                    "ok",
                    CODE,
                    _("%files covers locale man pages Meson installs"),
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
                        "%files omits locale mans; rpmbuild will reject unpackaged "
                        "$mandir/<locale>/manN pages after meson install"
                    ),
                    rel,
                    line=files.line if files else None,
                    fix=_(
                        "%{_mandir}/*/man1/<cmd>.1*  "
                        "(man/<lang>/*.adoc). Or run `zfr ize`."
                    ),
                )
            )
    return out
