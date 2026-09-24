# SPDX-License-Identifier: AGPL-3.0-or-later
"""Template-gap helpers (optional-scaffold predicates)."""

from __future__ import annotations

from pathlib import Path

from pkgfields import _meson_project_fields
from .util import _control

# Non-rpm packaging trees and convenience src files are optional scaffolding.
_OPTIONAL_PREFIXES: tuple[str, ...] = (
    "packaging/arch/",
    "packaging/freebsd/",
    "packaging/macos/",
    "packaging/win32/",
    "packaging/lib/",
)

_OPTIONAL_EXACT: frozenset[str] = frozenset(
    {
        "packaging/README.md",
        "src/Makefile",
    }
)

# Per-language optional src helpers shipped by templates but not required.
_OPTIONAL_BY_LANG: dict[str, frozenset[str]] = {
    "clib": frozenset(
        {
            "src/Makefile",
            "src/bulk.h",
            "src/c_pch.h",
            "src/lib.c",
            "src/lib.h",
        }
    ),
    "cpplib": frozenset(
        {
            "src/Makefile",
            "src/bulk.hpp",
            "src/cpp_pch.hpp",
            "src/lib.cpp",
            "src/lib.hpp",
        }
    ),
    "typescript": frozenset(
        {
            "src/i18n.ts",
        }
    ),
}


def _project_name(root: Path) -> str:
    src, _pkg, _ctl = _control(root)
    meson = _meson_project_fields(root)
    return src.get("Source") or meson.get("name") or root.name


def _expected_rel(rel: Path, project_name: str) -> Path:
    """Map template paths that use the zephyr placeholder to the instance name.

    Templates ship ``packaging/rpm/zephyr.spec`` and ``debian/zephyr.substvars``;
    instantiated projects use ``<project>.spec`` / ``<project>.substvars``.
    """
    parts = list(rel.parts)
    if not parts:
        return rel
    name = parts[-1]
    if name == "zephyr.spec":
        parts[-1] = f"{project_name}.spec"
        return Path(*parts)
    if name == "zephyr.substvars":
        parts[-1] = f"{project_name}.substvars"
        return Path(*parts)
    return rel


def is_optional_scaffold(rel_posix: str, lang: str) -> bool:
    """True when a template-relative path is optional (not required to match)."""
    if rel_posix in _OPTIONAL_EXACT:
        return True
    if any(rel_posix.startswith(prefix) for prefix in _OPTIONAL_PREFIXES):
        return True
    name = Path(rel_posix).name
    if name.endswith(".example"):
        return True
    lang_opts = _OPTIONAL_BY_LANG.get(lang)
    if lang_opts and rel_posix in lang_opts:
        return True
    return False


def _is_noise_scaffold(rel_posix: str) -> bool:
    """VCS / editor noise that should not appear in coverage reports."""
    name = Path(rel_posix).name
    return name in {".gitignore", ".gitattributes", ".DS_Store"}


# debian/ leftovers that may appear under language templates but are not scaffolding.
_DEBIAN_TMPL_SKIP = frozenset(
    {
        "debhelper-build-stamp",
        "files",
        "substvars",  # unprefixed leftover
    }
)
