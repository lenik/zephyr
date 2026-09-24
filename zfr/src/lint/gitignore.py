# SPDX-License-Identifier: AGPL-3.0-or-later
"""Lint .gitignore coverage helpers."""

from __future__ import annotations

from pathlib import Path

# Patterns every JS/TS or multi-package tree should ignore at the project root.
_ROOT_COMMON = (
    "node_modules/",
    "dist/",
)

# Extra common build/cache noise (note-level if missing when root check applies).
_ROOT_EXTRA = (
    "__pycache__/",
    "build/",
    ".cache/",
)

# When these directories exist, expect a nested .gitignore with the listed patterns.
_COMPONENT_REQUIRED: dict[str, tuple[str, ...]] = {
    "backend": ("src/generated/", "node_modules/", "dist/"),
    "web": ("node_modules/", "dist/"),
    "frontend": ("node_modules/", "dist/"),
    "mobile": ("node_modules/", "dist/"),
    "prisma": ("node_modules/",),
    "e2e": ("node_modules/", "test-results/", "playwright-report/"),
}


def _gitignore_lines(path: Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []
    out: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        out.append(line)
    return out


def _covers(lines: list[str], pattern: str) -> bool:
    """True if *pattern* is present (exact, trailing-slash variants, or **/form)."""
    variants = {pattern, pattern.rstrip("/"), pattern.rstrip("/") + "/"}
    alt = pattern.lstrip("./")
    variants.update({alt, alt.rstrip("/"), alt.rstrip("/") + "/"})
    variants.add("**/" + alt.lstrip("/"))
    variants.add("**/" + alt.rstrip("/") + "/")
    for line in lines:
        if line in variants:
            return True
        # Allow ``backend/src/generated/`` style when checking ``src/generated/``
        # only inside a component file — callers pass component-local lines.
        if line.endswith("/" + pattern) or line.endswith("/" + pattern.rstrip("/")):
            return True
    return False


def _needs_js_style_root(root: Path) -> bool:
    if (root / "package.json").is_file():
        return True
    if (root / "pnpm-workspace.yaml").is_file() or (root / "pnpm-lock.yaml").is_file():
        return True
    if (root / "yarn.lock").is_file() or (root / "package-lock.json").is_file():
        return True
    for name in _COMPONENT_REQUIRED:
        if (root / name).is_dir():
            return True
    return False
