# SPDX-License-Identifier: AGPL-3.0-or-later
"""Layout helpers (git-hook resolution; code-family predicates)."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from .util import _read

# Codes owned by more specific layout rules (not emitted by ZL0003 layout.*).
_LAYOUT_SPECIFIC = frozenset(
    {
        "layout.man",
        "layout.completion",
        "layout.VERSION",
        "layout.pre-commit",
        "layout.posync",
        "layout.scripts",
    }
)


def _is_gitignore_code(code: str) -> bool:
    return code == "layout.gitignore" or code.startswith("layout.gitignore.")


def is_generic_layout_code(code: str) -> bool:
    """True for layout codes owned by ZL0003 (not man/completion/VERSION/…)."""
    if not code.startswith("layout."):
        return False
    if code in _LAYOUT_SPECIFIC or _is_gitignore_code(code):
        return False
    return True


def _find_git_root(start: Path) -> Path | None:
    """Nearest ancestor (inclusive) that contains a .git file or directory."""
    cur = start.resolve()
    for d in [cur, *cur.parents]:
        if (d / ".git").exists():
            return d
    return None


def _core_hooks_dir(git_root: Path) -> Path:
    """Resolve core.hooksPath relative to *git_root*, else git_root/.githooks."""
    if shutil.which("git"):
        proc = subprocess.run(
            ["git", "config", "--get", "core.hooksPath"],
            cwd=git_root,
            capture_output=True,
            text=True,
        )
        raw = proc.stdout.strip()
        if proc.returncode == 0 and raw:
            path = Path(raw)
            return path if path.is_absolute() else (git_root / path)
    return git_root / ".githooks"


def _pre_commit_syncs_version(hook: Path) -> bool:
    """True if *hook* updates VERSION from debian/changelog."""
    text = _read(hook)
    if not text:
        return False
    if not re.search(r"\bVERSION\b", text):
        return False
    lowered = text.lower()
    return "changelog" in lowered or "dpkg-parsechangelog" in text


def _hook_label(root: Path, hook: Path) -> str:
    try:
        return str(hook.resolve().relative_to(root.resolve()))
    except ValueError:
        pass
    git_root = _find_git_root(root)
    if git_root is not None:
        try:
            return str(hook.resolve().relative_to(git_root.resolve()))
        except ValueError:
            pass
    return str(hook)
