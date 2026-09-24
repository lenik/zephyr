# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0102: ci.rpm_deb_deps"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

ID = "ZL0102"
CODE = 'ci.rpm_deb_deps'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/.github/', '/scripts/ci/', '/debian/control', '/packaging/rpm/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0007']
TITLE = "RPM CI maps Debian Build-Depends; RPM-only patches via %patch"
DETAIL = """When translating debian/control Build-Depends into rpmbuild, apply experiential mappings: bash-builtins → bash (ships bash.pc). RPM-only source tweaks live in packaging/rpm/*.patch and are applied with PatchN + %autosetup/%patch (build-rpm copies them to SOURCES); do not mutate system .pc files in the container."""

_BUILD_RPM = Path("scripts/ci/build-rpm.sh")


def matches(pathname: str, session: Any = None) -> bool:
    del pathname, session
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []

    from finding import Finding
    from i18n import _
    from lint.ci import ci_scripts_complete
    from lint.ci_paths import resolve_workflow_path

    root = session.root
    if resolve_workflow_path(root) is None or not ci_scripts_complete(root):
        return []

    findings: list = []
    path = root / _BUILD_RPM
    if not path.is_file():
        return findings
    text = session.getTextFile(path)
    maps_bash = "bash-builtins" in text and re.search(
        r"bash-builtins\)\s*\)?\s*echo bash\b", text
    )
    copies_patches = "packaging/rpm/*.patch" in text or (
        "*.patch" in text and "SOURCES" in text
    )
    aliases_pc = (
        "bash-builtins.pc" in text
        and ("aliased" in text or "Name: bash-builtins" in text)
    )
    if aliases_pc:
        findings.append(
            Finding(
                "warn",
                CODE,
                _(
                    "build-rpm.sh mutates bash-builtins.pc; use packaging/rpm/"
                    "*.patch + %%patch / %%autosetup instead"
                ),
                fix=_(
                    "Ship an RPM-only patch under packaging/rpm/ (PatchN + "
                    "%autosetup -p1). Copy *.patch into SOURCES; do not sed/cp "
                    "system .pc files in the container."
                ),
            )
        )
    elif maps_bash and copies_patches:
        findings.append(
            Finding(
                "ok",
                CODE,
                _(
                    "build-rpm.sh maps bash-builtins→bash and copies "
                    "packaging/rpm/*.patch for %%patch"
                ),
            )
        )
    elif maps_bash:
        findings.append(
            Finding(
                "warn",
                CODE,
                _("build-rpm.sh maps bash-builtins→bash but does not copy *.patch"),
                fix=_(
                    "Copy packaging/rpm/*.patch into rpmbuild SOURCES so the "
                    "spec can apply them with %autosetup / %patch."
                ),
            )
        )
    else:
        findings.append(
            Finding(
                "warn",
                CODE,
                _(
                    "build-rpm.sh should map Debian bash-builtins → bash and "
                    "apply RPM-only patches via %%patch"
                ),
                fix=_(
                    "Map bash-builtins to the bash package; put Meson/pkg-config "
                    "tweaks in packaging/rpm/*.patch and %autosetup -p1. See "
                    "zfr share/ci/scripts/ci/build-rpm.sh."
                ),
            )
        )
    return findings
