# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0103: rpm.patches"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0103"
CODE = 'rpm.patches'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "packaging/rpm/*.patch wired as PatchN + %autosetup/%patch"
DETAIL = """RPM-only patches under packaging/rpm/*.patch must be listed as PatchN: in the spec and applied in %prep (%autosetup -p1 or %patch -PN -p1). Makefile and build-rpm.sh copy them into SOURCES."""


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    if session is None:
        return []

    del files
    import re
    from finding import Finding
    from i18n import _
    from lint.rpm_ctx import iter_specs, rpm_makefile
    from ize.rpm_files import list_rpm_patches

    patches = list_rpm_patches(session.root)
    out = []
    if not patches:
        if any(True for _ in iter_specs(session)):
            out.append(
                Finding(
                    "ok",
                    CODE,
                    _("no packaging/rpm/*.patch (optional RPM-only diffs)"),
                    "packaging/rpm/",
                )
            )
        return out

    _mk_path, mk = rpm_makefile(session)
    mk_copies = bool(mk) and ("*.patch" in mk and "SOURCES" in mk)

    for _path, rel, doc in iter_specs(session):
        missing_patch = [
            name
            for i, name in enumerate(patches)
            if not any(
                t.name == f"Patch{i}" and t.value == name
                for t in doc.tags_matching("Patch")
            )
        ]
        uses_autosetup = doc.has_autosetup() or doc.has_patch_directive()
        if missing_patch or not uses_autosetup:
            out.append(
                Finding(
                    "warn",
                    CODE,
                    _(
                        "RPM-only patches %(names)s need PatchN: + "
                        "%%autosetup/%%patch in %(spec)s"
                    )
                    % {"names": ", ".join(patches), "spec": rel},
                    rel,
                    fix=_(
                        "List each packaging/rpm/*.patch as PatchN: after "
                        "Source0, and use `%autosetup -n %{name}-%{srcversion} "
                        "-p1` in %prep (or `%patch -PN -p1`). Run `zfr ize`."
                    ),
                )
            )
        elif not mk_copies:
            out.append(
                Finding(
                    "warn",
                    CODE,
                    _(
                        "packaging/rpm/Makefile should copy *.patch into "
                        "%%_topdir/SOURCES for rpmbuild"
                    ),
                    "packaging/rpm/Makefile",
                    fix=_(
                        "In the dist target, `cp -a *.patch $(TOPDIR)/SOURCES/` "
                        "so PatchN: files are present beside the tarball."
                    ),
                )
            )
        else:
            out.append(
                Finding(
                    "ok",
                    CODE,
                    _(
                        "RPM-only patches wired via PatchN + %%autosetup "
                        "(%(n)d)"
                    )
                    % {"n": len(patches)},
                    rel,
                )
            )
    return out
