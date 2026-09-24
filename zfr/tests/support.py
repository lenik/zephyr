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


def _env() -> dict[str, str]:
    env = os.environ.copy()
    parts = [str(TOOLS)]
    for cand in (REPO.parent / "mesondoc" / "src", Path("/home/cursor/mesondoc/src")):
        if cand.is_dir():
            parts.insert(0, str(cand))
            break
    dist = Path("/usr/lib/python3/dist-packages")
    if dist.is_dir():
        parts.append(str(dist))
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


def run_zephyr(*args: str, cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        [sys.executable, str(ZEPHYR), *args],
        cwd=cwd or ROOT,
        env=_env(),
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
        proc = subprocess.run(
            argv,
            cwd=cwd or ROOT,
            env=_env(),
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
    sys.path.insert(0, str(TOOLS))
    # Prefer in-tree mesondoc checkout when developing alongside zephyr.
    for cand in (
        REPO.parent / "mesondoc" / "src",
        Path("/home/cursor/mesondoc/src"),
        Path("/usr/lib/python3/dist-packages"),
    ):
        if cand.is_dir() and str(cand) not in sys.path:
            # mesondoc src first; dist-packages last as fallback
            if cand.name == "src":
                sys.path.insert(0, str(cand))
            else:
                sys.path.append(str(cand))
