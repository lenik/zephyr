# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0047: rpm.files.meson"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0047"
CODE = 'rpm.files.meson'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "RPM %files covers Meson install paths"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    if session is None:
        return []

    del files
    from finding import Finding
    from i18n import _
    from lint.rpm_ctx import iter_specs, project_name
    from lint.rpm_util import covers
    from ize.rpm_files import meson_rpm_files

    name = project_name(session)
    expected = meson_rpm_files(session.root, name)
    meaningful = any(
        x.startswith("%{_bindir}/")
        or x.startswith("%{_mandir}/")
        or "/bash-completion/" in x
        or "/shlib.d/" in x
        or x.startswith("%{_sysconfdir}/")
        or x.startswith("%{_includedir}/")
        or "/perl5" in x
        or "/setup/" in x
        or x.startswith("%{_datadir}/%{name}")
        for x in expected
    )
    if not expected or not meaningful:
        return []
    out = []
    for _path, rel, doc in iter_specs(session):
        lines = doc.files_lines()
        files = doc.section("files")
        missing = [
            e
            for e in expected
            if not e.startswith("%{_datadir}/doc/")
            and not e.startswith("%{_docdir}")
            and not covers(lines, e)
        ]
        if missing:
            preview = ", ".join(missing[:8])
            more = f" (+{len(missing) - 8} more)" if len(missing) > 8 else ""
            out.append(
                Finding(
                    "error",
                    CODE,
                    _(
                        "%files is missing paths Meson installs: {preview}{more} "
                        "(rpmbuild will fail with unpackaged or File not found)"
                    ).format(preview=preview, more=more),
                    rel,
                    line=files.line if files else None,
                    fix=_(
                        "Rewrite %files from Meson install rules "
                        "(bindir, completions, manN, pkgdata, perl5, "
                        "includedir, sysconfdir, shlib.d, setup/). "
                        "Or run `zfr ize`."
                    ),
                )
            )
        else:
            out.append(
                Finding(
                    "ok",
                    CODE,
                    _("%files covers Meson install set ({} entries)").format(len(expected)),
                    rel,
                    line=files.line if files else None,
                )
            )
    return out
