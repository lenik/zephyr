# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0090: source.hardcoded.path"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

ID = "ZL0090"
CODE = 'source.hardcoded.path'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/**/*.{c,cc,cpp,h,py,sh,in,rs,go}', '/meson.build']
DEFAULT_SEVERITY = 'warn'
IZEABLE = True
IZE_TARGETS = ['ZI0014']
TITLE = "Hardcoded FHS install paths in sources (use @DATADIR@ / configure_file)"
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
    from lint.hardcoded import _is_candidate, _path_hits
    from lint.lintignore import is_lint_ignored
    from lint.util import _rel

    root = session.root
    if session.role in {"meta"} or _is_zfr_cli_package(root):
        return []

    out: list = []
    for path in iter_files(root):
        if is_lint_ignored(root, path):
            continue
        if not _is_candidate(root, path):
            continue
        c_family = path.suffix in {".c", ".h", ".cpp", ".hpp", ".cc", ".hh"}
        if c_family:
            continue
        text = session.getTextFile(path)
        if not text and not path.is_file():
            continue
        rel = _rel(root, path)
        has_path_ph = bool(
            re.search(
                r"@(?:PREFIX|DATADIR|BINDIR|LIBDIR|LIBEXECDIR|SBINDIR|LOCALEDIR|PKGDATADIR)@",
                text,
            )
        )
        paths = _path_hits(text)
        if paths and not has_path_ph:
            line, sample = paths[0]
            more = len(paths) - 1
            msg = _("hardcoded install path %(sample)s in %(rel)s") % {
                "sample": sample,
                "rel": rel,
            }
            if more:
                msg += _(" (+%d more)") % more
            out.append(
                Finding(
                    "warn",
                    CODE,
                    msg,
                    rel,
                    line=line,
                    fix=_(
                        "Replace with meson configure_file placeholders "
                        "(@PREFIX@, @DATADIR@, @BINDIR@, @LIBDIR@, @LOCALEDIR@, "
                        "@PKGDATADIR@): rename to *.in and run `zfr ize`."
                    ),
                )
            )
    return out
