# SPDX-License-Identifier: AGPL-3.0-or-later
"""Prerequisite checks for the detected project type."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from lib import _is_zfr_cli_package, _is_zfr_meta_repo
from packaging_host import can_build_local, find_build_host_file
from pkg.kinds import detect_packaging_kinds
from .context import Context
from .detect import has_rpm_makefile
from .logutil import log1, quit


def check_prereqs(
    projectdir: Path | str,
    project_type: str,
    *,
    need_gh: bool = True,
) -> None:
    projectdir = Path(projectdir)
    log1("Checking prerequisites...")
    log1("  inside git repo")
    log1(f"  Project type detected: {project_type}")

    if project_type == "debian":
        n_tool = 0
        if shutil.which("debuild"):
            log1("  debuild available")
            n_tool += 1
        if shutil.which("dpkg-buildpackage"):
            log1("  dpkg-buildpackage available")
            n_tool += 1
        if n_tool == 0:
            quit("debuild or dpkg-buildpackage not found.")
    elif project_type in ("vsix", "nodejs"):
        if shutil.which("pnpm"):
            log1("  pnpm available")
        else:
            quit("pnpm not found.")

    kinds = detect_packaging_kinds(projectdir)
    if has_rpm_makefile(projectdir) or any(k.name != "deb" for k in kinds):
        if shutil.which("make"):
            log1("  make available (packaging/)")
        elif any(k.name not in {"deb", "npm", "vsix"} for k in kinds):
            quit("make not found (required for packaging/).")

    if has_rpm_makefile(projectdir):
        if can_build_local("rpm"):
            log1("  rpmbuild available")
        elif find_build_host_file(projectdir, "rpm") is not None:
            log1("  rpm .build-host available (remote)")
        else:
            log1("  warning: rpmbuild/.build-host missing — RPM packaging will be skipped")

    if not need_gh:
        log1("  skipping gh checks (local / no remote release steps)")
        return

    if shutil.which("gh"):
        log1("  gh CLI available")
    else:
        quit("gh CLI not found.")

    auth = subprocess.run(
        ["gh", "auth", "status", "-h", "github.com"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if auth.returncode == 0:
        log1("  gh authenticated")
    else:
        quit("gh not authenticated.")


def _is_zephyr_self(projectdir: Path) -> bool:
    """True when *projectdir* is the zfr CLI package or its meta-repo."""
    if _is_zfr_cli_package(projectdir):
        return True
    nested = projectdir / "zfr"
    return _is_zfr_meta_repo(projectdir) and _is_zfr_cli_package(nested)


def _is_zephyr_project(projectdir: Path) -> bool:
    """True for zephyr itself or a project created/ized from the template."""
    if _is_zephyr_self(projectdir):
        return True
    from ci_store import has_ci_scaffold

    if has_ci_scaffold(projectdir):
        return True
    if (projectdir / ".cursor" / "rules" / "version.mdc").is_file():
        return True
    nested = projectdir / "zfr"
    return nested.is_dir() and (projectdir / ".cursor" / "rules" / "ci-errors.mdc").is_file()


def check_local_issues(projectdir: Path | str) -> None:
    """Refuse to release a zephyr project while local SQLite issues remain open."""
    projectdir = Path(projectdir)
    if not _is_zephyr_project(projectdir):
        return
    from issues_store import issues_db_path, open_issues

    pending = open_issues(issues_db_path(projectdir))
    if not pending:
        log1("  no open local issues")
        return
    nums = ", ".join(f"#{item['number']}" for item in pending)
    quit(
        "open local issues remain (%s); process them with `zfr issues` "
        "and `zfr issues close N` before release" % nums
    )


def check_zephyr_self_issues(projectdir: Path | str) -> None:
    """Backward-compatible alias: local issues gate (no GitHub auto-merge)."""
    check_local_issues(projectdir)


def check_github_issues(projectdir: Path | str, *, need_gh: bool = True) -> None:
    """Refuse to publish while GitHub issues for the project remain open."""
    projectdir = Path(projectdir)
    if not _is_zephyr_project(projectdir):
        return
    if not need_gh:
        return
    from issues_github import github_repo_for, open_github_issues, sync_disabled

    if sync_disabled():
        log1("  skipping GitHub issue check (ZFR_ISSUES_NO_SYNC)")
        return
    repo = github_repo_for(projectdir)
    if not repo:
        log1("  no GitHub remote; skipping GitHub issue check")
        return
    if not shutil.which("gh"):
        quit("gh CLI not found (required to check GitHub issues before publish).")
    try:
        pending = open_github_issues(repo)
    except Exception as exc:  # IssuesError or gh failure
        quit("cannot list GitHub issues for %s: %s" % (repo, exc))
    if not pending:
        log1("  no open GitHub issues")
        return
    nums = ", ".join(f"#{item['number']}" for item in pending)
    quit(
        "open GitHub issues remain (%s); process them "
        "(`zfr issues -r %s` / close) before publish" % (nums, repo)
    )


def check_previous_ci_errors(projectdir: Path | str, *, need_gh: bool = True) -> None:
    """Refuse to release while previous GitHub Actions failures are unhandled."""
    projectdir = Path(projectdir)
    from ci_check import run_ci_check, unhandled_ci_failures
    from ci_github import fetch_disabled
    from ci_store import CiError, has_ci_scaffold, load_status

    if not has_ci_scaffold(projectdir):
        return
    fetch = need_gh and not fetch_disabled()
    try:
        if fetch:
            run_ci_check(projectdir, fetch=True, report=True, quiet=True)
        elif load_status(projectdir).get("fetched_at"):
            run_ci_check(projectdir, fetch=False, report=True, quiet=True)
    except CiError as exc:
        log1(f"  warning: CI fetch skipped ({exc})")
    pending = unhandled_ci_failures(projectdir)
    if not pending:
        log1("  no unhandled previous CI errors")
        return
    ids = ", ".join(str(item.get("run_id")) for item in pending)
    quit(
        "unhandled CI failures remain (%s); run `zfr ci check` "
        "and handle them before the next release" % ids
    )


def step_prereqs(ctx: Context, *, publish: bool = False) -> None:
    opts = ctx.opts
    need_gh = not (
        opts.local
        or (opts.no_tag and opts.no_release)
    )
    check_prereqs(ctx.projectdir, ctx.project_type, need_gh=need_gh)
    check_local_issues(ctx.projectdir)
    if publish:
        check_github_issues(ctx.projectdir, need_gh=need_gh)
    check_previous_ci_errors(ctx.projectdir, need_gh=need_gh)
