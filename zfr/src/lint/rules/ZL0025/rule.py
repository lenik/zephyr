# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0025: meson.completion_install"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0025"
CODE = 'meson.completion_install'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0008', 'ZI0011', 'ZI0012']
TITLE = "Meson installs bash-completion"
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
    from lint.meson_ast import has_string_containing, try_meson_doc

    doc = try_meson_doc(session)
    if doc is None:
        return []
    rel = "meson.build"
    if has_string_containing(doc, "bash-completion"):
        return [Finding("ok", CODE, _("installs bash-completion"), rel)]
    return [
        Finding(
            "warn",
            CODE,
            _("does not install bash-completion"),
            rel,
            fix=_(
                "install_data(..., install_dir: datadir / 'bash-completion' / 'completions', rename: command)."
            ),
        )
    ]
