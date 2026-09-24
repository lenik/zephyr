# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0083: layout.gitignore*"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0083"
CODE = 'layout.gitignore*'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/.gitignore']
DEFAULT_SEVERITY = 'varies'
IZEABLE = False
IZE_TARGETS = []
TITLE = "Root and component .gitignore coverage (node_modules/, dist/, backend/src/generated/, …)"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    del pathname, session
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []

    from finding import Finding
    from i18n import _
    from lint.gitignore import (
        _COMPONENT_REQUIRED,
        _ROOT_COMMON,
        _ROOT_EXTRA,
        _covers,
        _gitignore_lines,
        _needs_js_style_root,
    )

    root = session.root
    if session.role == "meta":
        return []

    out: list[Finding] = []
    gi = root / ".gitignore"
    js_root = _needs_js_style_root(root)

    if not gi.is_file():
        if js_root:
            out.append(
                Finding(
                    "warn",
                    "layout.gitignore",
                    _("missing root .gitignore"),
                    ".gitignore",
                    fix=_(
                        "Add a root .gitignore covering node_modules/, dist/, "
                        "and other build artifacts. Component dirs (backend/, web/, …) "
                        "should get their own .gitignore too."
                    ),
                )
            )
        root_lines: list[str] = []
    else:
        root_lines = _gitignore_lines(gi)
        out.append(Finding("ok", "layout.gitignore", _("root .gitignore present"), ".gitignore"))

    if js_root and gi.is_file():
        missing = [p for p in _ROOT_COMMON if not _covers(root_lines, p)]
        if missing:
            out.append(
                Finding(
                    "warn",
                    "layout.gitignore.common",
                    _("root .gitignore missing common patterns: %s") % ", ".join(missing),
                    ".gitignore",
                    fix=_("Add %s to the project-root .gitignore.") % ", ".join(missing),
                )
            )
        else:
            out.append(
                Finding(
                    "ok",
                    "layout.gitignore.common",
                    _("root .gitignore covers node_modules/ and dist/"),
                    ".gitignore",
                )
            )
        extra_missing = [p for p in _ROOT_EXTRA if not _covers(root_lines, p)]
        if extra_missing:
            out.append(
                Finding(
                    "note",
                    "layout.gitignore.extra",
                    _("root .gitignore could also ignore: %s") % ", ".join(extra_missing),
                    ".gitignore",
                )
            )

    for comp, required in sorted(_COMPONENT_REQUIRED.items()):
        comp_dir = root / comp
        if not comp_dir.is_dir():
            continue
        cgi = comp_dir / ".gitignore"
        code = f"layout.gitignore.{comp}"
        rel = f"{comp}/.gitignore"
        if not cgi.is_file():
            out.append(
                Finding(
                    "warn",
                    code,
                    _("missing %s (component directory exists)") % rel,
                    rel,
                    fix=_("Add %s covering: %s") % (rel, ", ".join(required)),
                )
            )
            continue
        lines = _gitignore_lines(cgi)
        missing = [p for p in required if not _covers(lines, p)]
        if missing:
            out.append(
                Finding(
                    "warn",
                    code,
                    _("%s missing patterns: %s") % (rel, ", ".join(missing)),
                    rel,
                    fix=_("Add to %s: %s") % (rel, ", ".join(missing)),
                )
            )
        else:
            out.append(
                Finding(
                    "ok",
                    code,
                    _("%s covers required patterns") % rel,
                    rel,
                )
            )

    return out
