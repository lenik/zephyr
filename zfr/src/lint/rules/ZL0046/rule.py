# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0046: rpm.files.setup"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0046"
CODE = 'rpm.files.setup'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "RPM %files covers datadir/setup scripts"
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
    from ize.rpm_files import _all_meson_texts

    meson_blob = _all_meson_texts(session.root)
    needs_setup = (
        (session.root / "postinst.in").is_file()
        or (session.root / "prerm.in").is_file()
        or bool(re.search(r"['\"]setup['\"]\s*/\s*meson\.project_name", meson_blob))
    )
    if not needs_setup:
        return []
    out = []
    for _path, rel, doc in iter_specs(session):
        lines = doc.files_lines()
        files = doc.section("files")
        if any("/setup/" in ln for ln in lines):
            out.append(
                Finding(
                    "ok",
                    CODE,
                    _("%files covers datadir/setup scripts Meson installs"),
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
                        "%files omits datadir/setup/*; rpmbuild will reject unpackaged "
                        "postinst/prerm after meson install"
                    ),
                    rel,
                    line=files.line if files else None,
                    fix=_("%{_datadir}/setup/%{name}/  (or run `zfr ize`)."),
                )
            )
    return out
