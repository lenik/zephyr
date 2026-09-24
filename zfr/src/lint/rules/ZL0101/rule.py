# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0101: ci.matrix_arch"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ID = "ZL0101"
CODE = 'ci.matrix_arch'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/.github/', '/scripts/ci/', '/debian/control', '/packaging/rpm/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0007']
TITLE = "CI matrix arch policy (debian armhf/v7; raspi armhf/v6; uos/kylin loong64)"
DETAIL = """Debian armhf uses linux/arm/v7; raspi_* uses linux/arm/v6. loong64 only for uos_*/kylin_*. Drop EL8 (Python 3.6) and Ubuntu i386 (no Docker image). Ubuntu may add amd64v3; also mingw/ucrt matrix sections for Windows native builds."""

_MATRIX = Path("scripts/ci/matrix.json")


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
    path = root / _MATRIX
    if not path.is_file():
        return findings
    try:
        data = json.loads(session.getTextFile(path))
    except json.JSONDecodeError as exc:
        findings.append(
            Finding(
                "error",
                CODE,
                _("scripts/ci/matrix.json is not valid JSON: %(err)s") % {"err": exc},
                fix=_("Fix JSON syntax in scripts/ci/matrix.json."),
            )
        )
        return findings

    bad_armhf: list[str] = []
    bad_loong: list[str] = []
    el8_cells: list[str] = []
    ubuntu_i386: list[str] = []
    for cell in data.get("deb") or []:
        if not isinstance(cell, dict):
            continue
        family = str(cell.get("family") or "")
        release = str(cell.get("release") or "")
        arch = str(cell.get("arch") or "")
        platform = str(cell.get("platform") or "")
        label = f"{release}/{arch}"
        if arch == "armhf":
            if family == "raspi":
                if "arm/v6" not in platform:
                    findings.append(
                        Finding(
                            "warn",
                            CODE,
                            _(
                                "raspi cell %(label)s should use platform "
                                "linux/arm/v6 (ARMv6+VFPv2)"
                            )
                            % {"label": label},
                            fix=_(
                                "Set platform to linux/arm/v6 for raspi_* "
                                "(not linux/arm/v7 Debian armhf)."
                            ),
                        )
                    )
            elif family == "debian":
                if "arm/v7" not in platform and "arm/v6" not in platform:
                    findings.append(
                        Finding(
                            "warn",
                            CODE,
                            _(
                                "debian armhf cell %(label)s should use "
                                "linux/arm/v7"
                            )
                            % {"label": label},
                            fix=_("Set platform to linux/arm/v7 for Debian armhf."),
                        )
                    )
            else:
                bad_armhf.append(label)
        if arch in {"loong64", "loongarch64"} and family not in {"uos", "kylin"}:
            bad_loong.append(label)
        if family == "ubuntu" and arch == "i386":
            ubuntu_i386.append(label)

    for cell in data.get("rpm") or []:
        if not isinstance(cell, dict):
            continue
        release = str(cell.get("release") or "")
        arch = str(cell.get("arch") or "")
        if release in {"8", "el8"}:
            el8_cells.append(f"el{release}/{arch}")

    if bad_armhf:
        findings.append(
            Finding(
                "warn",
                CODE,
                _("armhf is debian or raspi only; unexpected cells: %(cells)s")
                % {"cells": ", ".join(bad_armhf)},
                fix=_(
                    "Debian armhf uses linux/arm/v7; raspi_bookworm uses "
                    "linux/arm/v6. Do not add armhf to ubuntu/uos/kylin."
                ),
            )
        )
    if bad_loong:
        findings.append(
            Finding(
                "warn",
                CODE,
                _("loong64 is uos/kylin-only; unexpected cells: %(cells)s")
                % {"cells": ", ".join(bad_loong)},
                fix=_(
                    "Keep loong64 only for uos_* / kylin_* (and those families "
                    "should be loong64-only)."
                ),
            )
        )
    if el8_cells:
        findings.append(
            Finding(
                "warn",
                CODE,
                _("EL8 cells are unsupported (Python 3.6): %(cells)s")
                % {"cells": ", ".join(el8_cells)},
                fix=_(
                    "Drop el8 from matrix.json; use el9+ (and install asciidoctor "
                    "via gem when the distro package is missing)."
                ),
            )
        )
    if ubuntu_i386:
        findings.append(
            Finding(
                "warn",
                CODE,
                _("Ubuntu i386 cells have no Docker images: %(cells)s")
                % {"cells": ", ".join(ubuntu_i386)},
                fix=_("Drop Ubuntu i386 from matrix.json (use Debian i386 instead)."),
            )
        )
    if not bad_armhf and not bad_loong and not el8_cells and not ubuntu_i386:
        findings.append(
            Finding(
                "ok",
                CODE,
                _(
                    "matrix.json arch policy: debian armhf/v7, raspi armhf/v6, "
                    "uos/kylin=loong64; no el8 / Ubuntu i386"
                ),
            )
        )
    return findings
