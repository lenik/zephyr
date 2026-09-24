# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0095: layout.posync"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0095"
CODE = 'layout.posync'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/meson.build', '/scripts/', '/po/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0022']
TITLE = "posync run_target is externalized as scripts/posync.sh"
DETAIL = """When po/ exists, meson.run_target('posync') must call scripts/posync.sh rather than an inline bash -euc heredoc. Run `zfr ize` to extract."""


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
    from lint.scripts_check import _command_uses_translate_sync

    root = session.root
    if session.role in {"meta"}:
        return []
    po = root / "po"
    if not po.is_dir():
        return []
    doc = try_meson_doc(session)
    if doc is None:
        return []
    by_name = {name: call for name, call in run_target_calls(doc)}
    if "posync" not in by_name:
        return [
            Finding(
                "note",
                CODE,
                _("po/ present but no run_target('posync')"),
                "meson.build",
                fix=_(
                    "Add run_target posync calling `zfr translate --sync` "
                    "(or scripts/posync.sh). Or run `zfr ize`."
                ),
            )
        ]
    call = by_name["posync"]
    body = run_target_command_text(call)
    if _command_uses_translate_sync(body):
        return [
            Finding(
                "ok",
                CODE,
                _("posync uses zfr translate --sync"),
                "meson.build",
            )
        ]
    script = root / "scripts" / "posync.sh"
    if run_target_refs_script(call, "posync") and script.is_file():
        return [
            Finding(
                "ok",
                CODE,
                _("posync externalized as scripts/posync.sh"),
                "scripts/posync.sh",
            )
        ]
    if script.is_file() and not run_target_refs_script(call, "posync"):
        return [
            Finding(
                "warn",
                CODE,
                _("scripts/posync.sh exists but meson posync does not call it"),
                "meson.build",
                fix=_(
                    "Point run_target('posync') at `zfr translate --sync` "
                    "or scripts/posync.sh. Or run `zfr ize`."
                ),
            )
        ]
    return [
        Finding(
            "warn",
            CODE,
            _("posync is inline in meson.build; use zfr translate --sync"),
            "meson.build",
            fix=_(
                "Replace the inline posync body with `zfr translate --sync` "
                "(Python import inside zfr). Or run `zfr ize`."
            ),
        )
    ]
