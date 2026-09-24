# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0005: layout.completion"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0005"
CODE = 'layout.completion'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/*', '/tools/', '/completions/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0012']
TITLE = "Bash completion script at project root"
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

    root = session.root
    role = session.role
    completions = list(root.glob("*.bash"))
    if not completions and (root / "tools").is_dir():
        completions = list((root / "tools").glob("*.bash"))
    comp_dir = root / "completions"
    if not completions and comp_dir.is_dir():
        completions = [
            p
            for p in sorted(comp_dir.iterdir())
            if p.is_file()
            and not p.name.startswith(".")
            and (
                p.suffix in {".bash", ".in", ".sh"}
                or p.name.endswith(".bash.in")
            )
        ]
    if completions:
        return [
            Finding(
                "ok",
                CODE,
                _("bash completion: %s")
                % ", ".join(
                    p.relative_to(root).as_posix() if p.parent != root else p.name
                    for p in completions
                ),
            )
        ]
    if role == "meta":
        return []
    return [
        Finding(
            "warn",
            CODE,
            _("no *.bash bash-completion script at project root"),
            fix=_(
                "Add <puff>.bash (or completions/<puff>.in) and install it to "
                "datadir/bash-completion/completions renamed to the command name "
                "(see meson.build in the template)."
            ),
        )
    ]
