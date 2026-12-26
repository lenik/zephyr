# SPDX-License-Identifier: AGPL-3.0-or-later
"""Shared paths and helpers for zfr test suites."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
TOOLS = ROOT / "src"
ZEPHYR = TOOLS / "zfr"
BUILD = ROOT / "build"

if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
from deps_path import ensure_mesondoc_on_path, mesondoc_path_candidates  # noqa: E402


def _env() -> dict[str, str]:
    env = os.environ.copy()
    parts = [str(TOOLS), *(str(p) for p in mesondoc_path_candidates(TOOLS))]
    extra = os.pathsep.join(parts)
    prev = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = extra if not prev else extra + os.pathsep + prev
    env["ZFR_PKGDATADIR"] = str(REPO)
    env["NO_COLOR"] = "1"
    env["GIT_AUTHOR_NAME"] = "Zephyr Tests"
    env["GIT_AUTHOR_EMAIL"] = "zephyr-tests@example.com"
    env["GIT_COMMITTER_NAME"] = "Zephyr Tests"
    env["GIT_COMMITTER_EMAIL"] = "zephyr-tests@example.com"
    return env


def run_zephyr(
    *args: str,
    cwd: Path | None = None,
    check: bool = True,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    merged = _env()
    merged["ZFR_ISSUES_NO_SYNC"] = "1"
    merged["ZFR_CI_NO_FETCH"] = "1"
    if env:
        merged.update(env)
    proc = subprocess.run(
        [sys.executable, str(ZEPHYR), *args],
        cwd=cwd or ROOT,
        env=merged,
        capture_output=True,
        text=True,
    )
    if check and proc.returncode != 0:
        raise AssertionError(
            f"zfr {' '.join(args)} failed ({proc.returncode})\n"
            f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
        )
    return proc


def run_wrapper(
    name: str, *args: str, cwd: Path | None = None, check: bool = True
) -> subprocess.CompletedProcess[str]:
    """Run a PATH wrapper (*zfr-lint*) via builddir shell or ``zfr <cmd>``."""
    cmd = name[4:] if name.startswith("zfr-") else name
    wrapper = BUILD / name
    if wrapper.is_file():
        argv = [str(wrapper), *args]
        if not os.access(wrapper, os.X_OK):
            argv = ["bash", *argv]
        env = _env()
        env["ZFR_ISSUES_NO_SYNC"] = "1"
        env["ZFR_CI_NO_FETCH"] = "1"
        proc = subprocess.run(
            argv,
            cwd=cwd or ROOT,
            env=env,
            capture_output=True,
            text=True,
        )
    else:
        proc = run_zephyr(cmd, *args, cwd=cwd, check=False)
    if check and proc.returncode != 0:
        raise AssertionError(
            f"{name} {' '.join(args)} failed ({proc.returncode})\n"
            f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
        )
    return proc


def add_src_to_path() -> None:
    if str(TOOLS) not in sys.path:
        sys.path.insert(0, str(TOOLS))
    ensure_mesondoc_on_path(TOOLS)
