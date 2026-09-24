# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0080: readme.placeholder.*"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0080"
CODE = 'readme.placeholder.*'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/README*', '/readme*']
DEFAULT_SEVERITY = 'varies'
IZEABLE = False
IZE_TARGETS = []
TITLE = "README still has template placeholder banner"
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
    role = session.role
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
        if has_banner:
            if role == "template":
                out.append(
                    Finding(
                        "note",
                        f"readme.placeholder.{name}",
                        _("%s keeps the template placeholder banner (apps must rewrite it)") % name,
                        name,
                        line=1,
                        fix=_(
                            "After `zfr create`/`zfr rename`, rewrite this README and remove "
                            "the generated-from-template banner. Templates should keep this banner."
                        ),
                    )
                )
            else:
                out.append(
                    Finding(
                        "error",
                        f"readme.placeholder.{name}",
                        _("%s still has the template placeholder banner") % name,
                        name,
                        line=1,
                        fix=_(
                            "Rewrite %s for this project. Remove the generated-from-template "
                            "banner and describe the real commands, build, and license."
                        )
                        % name,
                    )
                )
    return out
