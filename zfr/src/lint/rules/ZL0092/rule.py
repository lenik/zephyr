# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0092: source.hardcoded — summary when no path/version issues."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

ID = "ZL0092"
CODE = 'source.hardcoded'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/**/*.{c,cc,cpp,h,py,sh,in,rs,go}', '/meson.build']
DEFAULT_SEVERITY = 'ok'
IZEABLE = False
IZE_TARGETS = []
TITLE = "No hardcoded install paths or project version strings"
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
    from lint.hardcoded import (
        _is_candidate,
        _path_hits,
        _project_version_tokens,
        _version_hits,
    )
    from lint.lintignore import is_lint_ignored

    root = session.root
    if session.role in {"meta"}:
        return []
    if _is_zfr_cli_package(root):
        return [
            Finding(
                "ok",
                CODE,
                _("zfr CLI package uses configure_file wrappers for install paths"),
            )
        ]

    tokens = _project_version_tokens(root)
    path_files: list[str] = []
    ver_files: list[str] = []
    for path in iter_files(root):
        if is_lint_ignored(root, path):
            continue
        if not _is_candidate(root, path):
            continue
        c_family = path.suffix in {".c", ".h", ".cpp", ".hpp", ".cc", ".hh"}
        text = session.getTextFile(path)
        if not text and not path.is_file():
            continue
        has_path_ph = bool(
            re.search(
                r"@(?:PREFIX|DATADIR|BINDIR|LIBDIR|LIBEXECDIR|SBINDIR|LOCALEDIR|PKGDATADIR)@",
                text,
            )
        )
        has_ver_ph = "@VERSION@" in text or "PROJECT_VERSION" in text

        if not c_family:
            paths = _path_hits(text)
            if paths and not has_path_ph:
                path_files.append(path.name)
        versions = _version_hits(text, tokens)
        if versions and not has_ver_ph:
            ver_files.append(path.name)

    if not path_files and not ver_files:
        return [
            Finding(
                "ok",
                CODE,
                _("no hardcoded install paths or project version strings in sources"),
            )
        ]
    return []
