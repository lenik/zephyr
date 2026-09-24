# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0081: readme.* — README has no template banner."""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0081"
CODE = 'readme.*'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/README*', '/readme*']
DEFAULT_SEVERITY = 'ok'
IZEABLE = False
IZE_TARGETS = []
TITLE = "README has no template banner"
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
    from lib import _is_zfr_cli_package
    from lint.util import _PLACEHOLDER_README, _PLACEHOLDER_README_ZH

    root = session.root
    out: list = []
    for name in ("README.md", "README-zh_CN.md"):
        path = root / name
        outside_root = False
        if not path.is_file() and _is_zfr_cli_package(root):
            path = root.parent / name
            outside_root = True
        if not path.is_file():
            continue
        if outside_root:
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
        else:
            text = session.getTextFile(path)
        marker = _PLACEHOLDER_README if name == "README.md" else _PLACEHOLDER_README_ZH
        has_banner = marker in text or _PLACEHOLDER_README in text
        if not has_banner:
            out.append(Finding("ok", f"readme.{name}", _("%s has no template banner") % name, name))
    return out
