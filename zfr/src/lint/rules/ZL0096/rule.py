# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0096: layout.scripts"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0096"
CODE = 'layout.scripts'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/scripts/', '/meson.build', '/*.sh']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0023']
TITLE = "Build/deploy/maintenance scripts live under scripts/"
DETAIL = """Root-level *.sh helpers and meson run_target bodies for look / install-symlinks / uninstall-symlinks / posync / deploy belong in scripts/. Run `zfr ize` to move and rewire."""


def matches(pathname: str, session: Any = None) -> bool:
    del pathname, session
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []

    from finding import Finding
    from i18n import _
    from lint.meson_ast import (
        run_target_calls,
        run_target_command_text,
        run_target_refs_script,
        try_meson_doc,
    )
    from lint.scripts_check import (
        _ROOT_SCRIPT_NAMES,
        _SCRIPT_TARGETS,
        _command_is_inline_script,
        _command_uses_build_look,
        _command_uses_translate_sync,
    )

    root = session.root
    if session.role in {"meta"}:
        return []
    out: list = []
    for path in sorted(root.glob("*.sh")):
        name = path.name
        if name.endswith(".bash"):
            continue
        if _ROOT_SCRIPT_NAMES.match(name) or name in {
            "posync.sh",
            "look.sh",
            "install-symlinks.sh",
            "uninstall-symlinks.sh",
            "deploy.sh",
        }:
            out.append(
                Finding(
                    "warn",
                    CODE,
                    _("maintenance script %s should live under scripts/") % name,
                    name,
                    fix=_("Move to scripts/%s and update callers. Or run `zfr ize`.") % name,
                )
            )

    doc = try_meson_doc(session)
    if doc is not None:
        for name, call in run_target_calls(doc):
            if name not in _SCRIPT_TARGETS:
                continue
            body = run_target_command_text(call)
            if name == "posync" and _command_uses_translate_sync(body):
                continue
            if name == "look" and _command_uses_build_look(body):
                continue
            if run_target_refs_script(call, name):
                continue
            if not _command_is_inline_script(body):
                continue
            if name == "posync":
                continue
            if name == "look":
                out.append(
                    Finding(
                        "warn",
                        CODE,
                        _("run_target('look') should use zfr build --look"),
                        "meson.build",
                        fix=_(
                            "Replace the inline look body with `zfr build --look`. "
                            "Or run `zfr ize`."
                        ),
                    )
                )
                continue
            out.append(
                Finding(
                    "warn",
                    CODE,
                    _("run_target('%s') should call scripts/%s.sh") % (name, name),
                    "meson.build",
                    fix=_(
                        "Extract the inline script to scripts/%s.sh and reference it "
                        "from meson. Or run `zfr ize`."
                    )
                    % name,
                )
            )

    if not out:
        scripts = root / "scripts"
        if scripts.is_dir() or not (root / "meson.build").is_file():
            out.append(
                Finding(
                    "ok",
                    CODE,
                    _("build/deploy/maintenance scripts under scripts/ (or none)"),
                )
            )
    return out
