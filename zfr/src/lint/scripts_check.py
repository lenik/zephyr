# SPDX-License-Identifier: AGPL-3.0-or-later
"""Shared helpers for meson version subst / posync / scripts layout rules."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

# Maintenance / deploy run_targets that should call scripts/<name>.sh
_SCRIPT_TARGETS = (
    "posync",
    "look",
    "install-symlinks",
    "uninstall-symlinks",
    "deploy",
    "release-notes",
)

_ROOT_SCRIPT_NAMES = re.compile(
    r"^(install|deploy|build|ci|release|posync|look|maintain|bootstrap|setup)[-_].*\.sh$",
    re.I,
)

_VERSION_SUBST_RE = re.compile(
    r"""(?x)
    (?:
        \.set(?:_quoted)?\s*\(\s*['\"]VERSION['\"]
      | \.set(?:_quoted)?\s*\(\s*['\"]PROJECT_VERSION['\"]
      | set_quoted\s*\(\s*['\"]PROJECT_VERSION['\"]
      | set_quoted\s*\(\s*['\"]VERSION['\"]
    )
    """
)

_VERSION_USE_RE = re.compile(r"@VERSION@|\bPROJECT_VERSION\b")

_RUN_TARGET_RE = re.compile(
    r"run_target\s*\(\s*['\"]([^'\"]+)['\"]\s*,\s*command\s*:\s*\[(.*?)\]\s*,?\s*\)",
    re.S,
)


def meson_has_version_subst(meson_text: str) -> bool:
    """Deprecated text fallback; prefer ``lint.meson_ast.has_version_subst``."""
    return bool(_VERSION_SUBST_RE.search(meson_text))


def _iter_source_texts(root: Path, session: Any = None) -> list[tuple[str, str]]:
    """Return (relpath, text) for candidate sources that may consume VERSION."""
    out: list[tuple[str, str]] = []
    skip = {
        ".git",
        "build",
        "debian",
        "packaging",
        "po",
        "man",
        "node_modules",
        "__pycache__",
        ".pytest_cache",
    }
    suffixes = {
        ".c",
        ".h",
        ".cpp",
        ".hpp",
        ".cc",
        ".hh",
        ".py",
        ".sh",
        ".bash",
        ".pl",
        ".rb",
        ".rs",
        ".go",
        ".js",
        ".ts",
    }

    def consider(path: Path) -> None:
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            return
        if any(p in skip for p in Path(rel).parts):
            return
        if path.suffix.lower() not in suffixes and not path.name.endswith(".in"):
            return
        if session is not None:
            text = session.getTextFile(path)
        else:
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                return
        if not text and not path.is_file():
            return
        out.append((rel, text))

    src = root / "src"
    if src.is_dir():
        for path in src.rglob("*"):
            if path.is_file():
                consider(path)
    for path in root.iterdir():
        if path.is_file():
            consider(path)
    scripts = root / "scripts"
    if scripts.is_dir():
        for path in scripts.rglob("*"):
            if path.is_file():
                consider(path)
    return out


def sources_use_version(root: Path, session: Any = None) -> list[str]:
    hits: list[str] = []
    seen: set[str] = set()
    for rel, text in _iter_source_texts(root, session=session):
        if rel in seen:
            continue
        seen.add(rel)
        if _VERSION_USE_RE.search(text):
            hits.append(rel)
    return hits


def _run_target_blocks(meson_text: str) -> list[tuple[str, str]]:
    return [(m.group(1), m.group(2)) for m in _RUN_TARGET_RE.finditer(meson_text)]


def _command_uses_scripts(command: str, name: str) -> bool:
    """True when the run_target command references scripts/<name>.sh (or .bash)."""
    needle = f"scripts/{name}"
    if needle in command.replace("\\", "/"):
        return True
    if re.search(
        rf"['\"]scripts['\"]\s*/\s*['\"]{re.escape(name)}\.(?:sh|bash)['\"]",
        command,
    ):
        return True
    return False


def _command_is_inline_script(command: str) -> bool:
    """True when command embeds a multi-line bash -euc / -c body."""
    if "'''" in command or '"""' in command:
        return True
    if re.search(r"bash['\"]?\s*,\s*['\"]-[^'\"]*c", command):
        if len(command) > 120:
            return True
    return False


def _command_uses_translate_sync(command: str) -> bool:
    c = command.replace("\\", "/")
    return "translate" in c and "--sync" in c


def _command_uses_build_look(command: str) -> bool:
    c = command.replace("\\", "/")
    return ("build" in c and "--look" in c) or "build_look" in c
