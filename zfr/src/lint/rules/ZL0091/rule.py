# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0091: source.hardcoded.version"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0091"
CODE = 'source.hardcoded.version'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/**/*.{c,cc,cpp,h,py,sh,in,rs,go}', '/meson.build']
DEFAULT_SEVERITY = 'warn'
IZEABLE = True
IZE_TARGETS = ['ZI0014']
TITLE = "Hardcoded project version in sources (use @VERSION@ / PROJECT_VERSION)"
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
    from lib import _is_zfr_cli_package, iter_files
    from lint.hardcoded import _is_candidate, _project_version_tokens, _version_hits
    from lint.lintignore import is_lint_ignored
    from lint.util import _rel

    root = session.root
    if session.role in {"meta"} or _is_zfr_cli_package(root):
        return []

    out: list = []
    tokens = _project_version_tokens(root)
    for path in iter_files(root):
        if is_lint_ignored(root, path):
            continue
        if not _is_candidate(root, path):
            continue
        text = session.getTextFile(path)
        if not text and not path.is_file():
            continue
        rel = _rel(root, path)
        has_ver_ph = "@VERSION@" in text or "PROJECT_VERSION" in text
        versions = _version_hits(text, tokens)
        if versions and not has_ver_ph:
            line, sample = versions[0]
            out.append(
                Finding(
                    "warn",
                    CODE,
                    _("hardcoded version %(sample)s in %(rel)s")
                    % {"sample": sample, "rel": rel},
                    rel,
                    line=line,
                    fix=_(
                        "Use @VERSION@ (scripts → *.in + configure_file) or "
                        "PROJECT_VERSION from config.h (C/C++). Run `zfr ize`."
                    ),
                )
            )
    return out
