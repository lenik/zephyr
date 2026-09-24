# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0088: lang.c.bas.gettext_space"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0088"
CODE = 'lang.c.bas.gettext_space'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'warn'
IZEABLE = True
IZE_TARGETS = ['ZI0021']
TITLE = "gettext _() strings must not have leading/trailing spaces"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []
    from finding import Finding
    from i18n import _
    from lang._c_bas import (
        C_FAMILY_LANGS,
        _GETTEXT_CALL,
        _src_files,
        gettext_has_edge_spaces,
        gettext_literal_text,
    )

    if session.lang not in C_FAMILY_LANGS:
        return []
    root = session.root
    out = []
    space_hits = 0
    any_gettext = False
    for path in _src_files(root):
        text = session.getTextFile(path)
        if _GETTEXT_CALL.search(text):
            any_gettext = True
        for m in _GETTEXT_CALL.finditer(text):
            if gettext_has_edge_spaces(m.group(1)):
                space_hits += 1
                line = text.count("\n", 0, m.start()) + 1
                preview = gettext_literal_text(m.group(1))[:40].replace("\n", "\\n")
                out.append(
                    Finding(
                        "warn",
                        CODE,
                        _("gettext string has leading/trailing spaces: %r") % preview,
                        session.rel(path),
                        line=line,
                        fix=_(
                            'Keep padding outside _(): e.g. fputs("  -v, --verbose      ", out); '
                            'fputs(_("repeat for more verbose loggings\\n"), out);'
                        ),
                    )
                )
    if space_hits == 0 and any_gettext:
        out.append(
            Finding(
                "ok",
                CODE,
                _("gettext _() strings have no leading/trailing spaces"),
            )
        )
    return out
