# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0078: tokens.leftover — leftover template tokens in apps."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

ID = "ZL0078"
CODE = 'tokens.leftover'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = False
IZE_TARGETS = []
TITLE = "No leftover zephyr/some_puff1 tokens in apps"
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
    from lib import TEMPLATE_PUFF, is_probably_text, iter_files
    from lint.leftovers import _leftover_line
    from lint.lintignore import is_lint_ignored

    if session.role != "app":
        return []

    root = session.root
    hits = 0
    samples: list[str] = []
    token = re.compile(rf"\b({re.escape(TEMPLATE_PUFF)}|zephyr)\b", re.I)
    for path in iter_files(root):
        if is_lint_ignored(root, path):
            continue
        rel = path.relative_to(root)
        parts = {rel.as_posix(), path.name}
        rel_posix = rel.as_posix()
        skip_cli = rel_posix.startswith(("tools/zfr", "zfr/", "src/zfr"))
        if any(token.search(p) for p in parts) and not skip_cli:
            hits += 1
            if len(samples) < 8:
                samples.append(str(rel))
        if not path.is_file() or not is_probably_text(path):
            continue
        text = session.getTextFile(path)
        for i, line in enumerate(text.splitlines(), 1):
            if _leftover_line(line, token):
                hits += 1
                if len(samples) < 8:
                    samples.append(f"{rel}:{i}")
                break
    if hits:
        preview = ", ".join(samples)
        more = "" if hits <= 8 else _(" (+%d more)") % (hits - len(samples))
        return [
            Finding(
                "error",
                CODE,
                _("found %(hits)d leftover template token(s) (zephyr/%(token)s): %(preview)s%(more)s")
                % {"hits": hits, "token": TEMPLATE_PUFF, "preview": preview, "more": more},
                fix=_(
                    "Run `zfr rename <project> [puff ...]` or replace remaining zephyr/some_puff1 "
                    "identifiers. After create, leftover tokens mean instantiation failed."
                ),
            )
        ]
    return [Finding("ok", CODE, _("no leftover zephyr/some_puff1 tokens"))]
