# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0099: ci.release_workflow"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0099"
CODE = 'ci.release_workflow'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/.github/', '/scripts/ci/', '/debian/control', '/packaging/rpm/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0007']
TITLE = "GitHub Actions release-packages workflow (Docker matrix, no nested deps)"
DETAIL = """Expect .github/workflows/release-packages.yml triggered on release published, plus scripts/ci helpers. Overlay scripts/ci from the workflow commit onto release tags; verify-release-assets.sh must run before private publish; upload steps use nullglob and skip empty dirs. Peer deps use scripts/ci/deps.conf and install-only fetch (never nested-build). Apt component is main."""

_WORKFLOW = Path(".github/workflows/release-packages.yml")


def matches(pathname: str, session: Any = None) -> bool:
    del pathname, session
    return True


def _check_workflow_hardening(text: str) -> list:
    from finding import Finding
    from i18n import _

    findings: list = []
    if "verify-release-assets.sh" in text:
        findings.append(
            Finding(
                "ok",
                CODE,
                _("release workflow verifies matrix packages on the GitHub Release"),
            )
        )
    else:
        findings.append(
            Finding(
                "warn",
                CODE,
                _("release workflow does not run verify-release-assets.sh"),
                fix=_(
                    "After downloading release assets (before private publish), run "
                    "`./scripts/ci/verify-release-assets.sh \"$TAG\"` so a green "
                    "matrix job that failed to upload still fails the release."
                ),
            )
        )

    if "Overlay CI scripts from workflow commit" in text or (
        "sparse-checkout:" in text and "_ci_scripts" in text
    ):
        findings.append(
            Finding(
                "ok",
                CODE,
                _("release workflow overlays scripts/ci from the workflow commit"),
            )
        )
    else:
        findings.append(
            Finding(
                "warn",
                CODE,
                _("release workflow does not overlay scripts/ci onto the release tag"),
                fix=_(
                    "When packaging `github.event.release.tag_name` / `inputs.tag`, "
                    "sparse-checkout scripts/ci from github.sha and copy onto the "
                    "tag tree so older tags still get current build-script fixes."
                ),
            )
        )

    if "nullglob" in text and ("no artifacts" in text or "skip" in text.lower()):
        findings.append(
            Finding(
                "ok",
                CODE,
                _("release upload steps skip empty artifact dirs (nullglob)"),
            )
        )
    elif "gh release upload" in text:
        findings.append(
            Finding(
                "note",
                CODE,
                _("release upload should use nullglob and skip when no zips exist"),
                fix=_(
                    "Use `shopt -s nullglob` and exit 0 when the dist/* glob is empty "
                    "so skipped arches do not fail `gh release upload`."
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
    from lint.ci import ci_scripts_complete
    from lint.ci_paths import resolve_workflow_path

    root = session.root
    findings: list = []
    wf = resolve_workflow_path(root)
    if wf is None:
        findings.append(
            Finding(
                "note",
                CODE,
                _("missing %(path)s (multi-distro release package builds)")
                % {"path": _WORKFLOW.as_posix()},
                fix=_(
                    "Run `zfr ize` or `zfr create` to install the shared CI scaffold "
                    "from zfr share/ci (ubuntu-latest + Docker; no build4/zfr in YAML). "
                    "In a monorepo the workflow is installed at the git root "
                    "with working-directory set to the package."
                ),
            )
        )
        return findings

    text = session.getTextFile(wf)
    if "release:" not in text or "published" not in text:
        findings.append(
            Finding(
                "warn",
                CODE,
                _("%(path)s should trigger on release published")
                % {"path": _WORKFLOW.as_posix()},
                fix=_("Keep `on: release: types: [published]` in the workflow."),
            )
        )
    lowered = text.lower()
    for banned in ("build4", "b4f-", "zfr "):
        if banned in lowered:
            findings.append(
                Finding(
                    "warn",
                    CODE,
                    _("%(path)s should not reference %(token)s")
                    % {"path": _WORKFLOW.as_posix(), "token": banned.strip()},
                    fix=_("Build with stock Docker images and dpkg-buildpackage/rpmbuild only."),
                )
            )

    if "REPODEB_COMPONENT: contrib" in text or "REPODEB_COMPONENT:contrib" in text:
        findings.append(
            Finding(
                "warn",
                CODE,
                _("release workflow still uses apt component contrib"),
                fix=_("Use REPODEB_COMPONENT: main (repodeb_aptly default component)."),
            )
        )
    elif "REPODEB_COMPONENT: main" in text or "REPODEB_COMPONENT:main" in text:
        findings.append(
            Finding(
                "ok",
                CODE,
                _("release workflow uses apt component main"),
            )
        )

    findings.extend(_check_workflow_hardening(text))

    if ci_scripts_complete(root):
        findings.append(
            Finding(
                "ok",
                CODE,
                _("release-packages GitHub Actions workflow is present"),
            )
        )
    return findings
