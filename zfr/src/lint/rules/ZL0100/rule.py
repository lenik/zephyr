# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0100: ci.release_scripts"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0100"
CODE = 'ci.release_scripts'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/.github/', '/scripts/ci/', '/debian/control', '/packaging/rpm/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0007']
TITLE = "scripts/ci helpers for multi-distro package builds"
DETAIL = """scripts/ci must include build-deb/rpm/mingw/ucrt, matrix helpers, publish-private, and verify-release-assets (resolve debian Source name). build-deb: bullseye snapshot + allow-downgrades + apt retry; loong64 → official deb.debian.org. build-rpm: gem asciidoctor fallback. build-mingw: PYTHONUTF8=1."""

_BUILD_DEB = Path("scripts/ci/build-deb.sh")
_BUILD_RPM = Path("scripts/ci/build-rpm.sh")
_BUILD_MINGW = Path("scripts/ci/build-mingw.sh")


def matches(pathname: str, session: Any = None) -> bool:
    del pathname, session
    return True


def _check_verify_script(root: Path, session: Any) -> list:
    from finding import Finding
    from i18n import _

    findings: list = []
    path = root / "scripts/ci/verify-release-assets.sh"
    if not path.is_file():
        return findings
    text = session.getTextFile(path)
    if "Source:" in text or "debian/control" in text:
        findings.append(
            Finding(
                "ok",
                CODE,
                _("verify-release-assets.sh resolves package name from debian/control"),
            )
        )
    else:
        findings.append(
            Finding(
                "warn",
                CODE,
                _("verify-release-assets.sh should use debian Source name, not dirname"),
                fix=_(
                    "Match build-deb.sh: read `Source:` from debian/control so monorepo "
                    "dirs (e.g. zfr/) still expect zephyr-debian-*.zip assets."
                ),
            )
        )
    return findings


def _check_build_deb(root: Path, session: Any) -> list:
    from finding import Finding
    from i18n import _

    findings: list = []
    path = root / _BUILD_DEB
    if not path.is_file():
        return findings
    text = session.getTextFile(path)
    missing: list[str] = []
    if "snapshot.debian.org" not in text:
        missing.append("bullseye snapshot.debian.org")
    if "_apt_retry_install" not in text and "apt_retry" not in text:
        missing.append("_apt_retry_install")
    if "--allow-downgrades" not in text:
        missing.append("--allow-downgrades (bullseye)")
    if "deb.debian.org" not in text or "loong64" not in text:
        missing.append("loong64 → official deb.debian.org (not ports)")
    if missing:
        findings.append(
            Finding(
                "warn",
                CODE,
                _("build-deb.sh missing CI hardenings: %(items)s")
                % {"items": "; ".join(missing)},
                fix=_(
                    "Sync from zfr share/ci: bullseye uses snapshot + allow-downgrades "
                    "+ apt retry; loong64 remaps sources to deb.debian.org sid."
                ),
            )
        )
    else:
        findings.append(
            Finding(
                "ok",
                CODE,
                _(
                    "build-deb.sh has bullseye snapshot/retry and loong64 official "
                    "mirrors"
                ),
            )
        )
    if "Bullseye's" in text or "don't" in text.split("bash -lc")[-1][:2000]:
        findings.append(
            Finding(
                "warn",
                CODE,
                _("build-deb.sh may embed apostrophes inside bash -lc '…'"),
                fix=_(
                    "Avoid `'` inside the docker `bash -lc '…'` block (use double "
                    "quotes or rephrase); a truncated remote script fails obscurely."
                ),
            )
        )
    return findings


def _check_build_rpm_release_scripts(root: Path, session: Any) -> list:
    """Gem asciidoctor fallback (ci.release_scripts portion of build-rpm)."""
    from finding import Finding
    from i18n import _

    findings: list = []
    path = root / _BUILD_RPM
    if not path.is_file():
        return findings
    text = session.getTextFile(path)
    if "gem install" in text and "asciidoctor" in text:
        findings.append(
            Finding(
                "ok",
                CODE,
                _("build-rpm.sh falls back to gem asciidoctor when needed"),
            )
        )
    else:
        findings.append(
            Finding(
                "note",
                CODE,
                _("build-rpm.sh should gem-install asciidoctor when the RPM lacks it"),
                fix=_(
                    "On el9/arm64 and similar, `dnf install asciidoctor` may be "
                    "absent — `gem install --no-document asciidoctor || true`."
                ),
            )
        )
    return findings


def _check_build_mingw(root: Path, session: Any) -> list:
    from finding import Finding
    from i18n import _

    findings: list = []
    path = root / _BUILD_MINGW
    if not path.is_file():
        return findings
    text = session.getTextFile(path)
    if "PYTHONUTF8" in text:
        findings.append(
            Finding(
                "ok",
                CODE,
                _("build-mingw.sh sets PYTHONUTF8 for Windows console encoding"),
            )
        )
    else:
        findings.append(
            Finding(
                "warn",
                CODE,
                _("build-mingw.sh should export PYTHONUTF8=1"),
                fix=_(
                    "MinGW/MSYS Python defaults to a legacy code page; set "
                    "PYTHONUTF8=1 (and prefer UTF-8 locale) before meson/ninja."
                ),
            )
        )
    return findings


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []

    from finding import Finding
    from i18n import _
    from lint.ci import missing_ci_scripts
    from lint.ci_paths import resolve_workflow_path

    root = session.root
    if resolve_workflow_path(root) is None:
        return []

    findings: list = []
    missing = missing_ci_scripts(root)
    if missing:
        findings.append(
            Finding(
                "note",
                CODE,
                _("missing CI helper scripts: %(paths)s")
                % {"paths": ", ".join(missing)},
                fix=_("Install scripts/ci/* from zfr share/ci via `zfr ize`."),
            )
        )
        return findings

    findings.append(
        Finding(
            "ok",
            CODE,
            _("release CI helper scripts under scripts/ci/ are present"),
        )
    )
    findings.extend(_check_build_deb(root, session))
    findings.extend(_check_build_rpm_release_scripts(root, session))
    findings.extend(_check_build_mingw(root, session))
    findings.extend(_check_verify_script(root, session))
    return findings
