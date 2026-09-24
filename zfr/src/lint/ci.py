# SPDX-License-Identifier: AGPL-3.0-or-later
"""Shared CI path constants and script-presence helpers."""

from __future__ import annotations

from pathlib import Path

_WORKFLOW = Path(".github/workflows/release-packages.yml")
_MATRIX = Path("scripts/ci/matrix.json")
_BUILD_DEB = Path("scripts/ci/build-deb.sh")
_BUILD_RPM = Path("scripts/ci/build-rpm.sh")
_BUILD_MINGW = Path("scripts/ci/build-mingw.sh")
_REQUIRED_SCRIPTS = (
    "scripts/ci/matrix.json",
    "scripts/ci/matrix-from-json.sh",
    "scripts/ci/build-deb.sh",
    "scripts/ci/build-rpm.sh",
    "scripts/ci/build-mingw.sh",
    "scripts/ci/build-ucrt.sh",
    "scripts/ci/submit-windows-packages.sh",
    "scripts/ci/pack-nuget.py",
    "scripts/ci/publish-private.sh",
    "scripts/ci/verify-release-assets.sh",
)


def missing_ci_scripts(root: Path) -> list[str]:
    return [p for p in _REQUIRED_SCRIPTS if not (root / p).is_file()]


def ci_scripts_complete(root: Path) -> bool:
    return not missing_ci_scripts(root)
