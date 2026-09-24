# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0094: meson.version_subst"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0094"
CODE = 'meson.version_subst'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/meson.build']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0008', 'ZI0014']
TITLE = "Project version substituted by Meson config and used in at least one source"
DETAIL = """meson.build should feed VERSION/PROJECT_VERSION via configuration_data (ize_cfg / config_h / paths_cfg), and at least one source under src/ (or a configure_file input) must consume @VERSION@ or PROJECT_VERSION."""


def matches(pathname: str, session: Any = None) -> bool:
    del pathname, session
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []

    from finding import Finding
    from i18n import _
    from lint.meson_ast import has_version_subst, try_meson_doc
    from lint.scripts_check import sources_use_version

    root = session.root
    role = session.role
    if role in {"meta"}:
        return []
    doc = try_meson_doc(session)
    if doc is None:
        return []
    has_subst = has_version_subst(doc)
    used = sources_use_version(root, session=session)
    rel = "meson.build"
    if has_subst and used:
        return [
            Finding(
                "ok",
                CODE,
                _("VERSION/PROJECT_VERSION substituted and used in %s") % used[0],
                rel,
            )
        ]
    if has_subst and not used:
        return [
            Finding(
                "warn",
                CODE,
                _("meson configures VERSION/PROJECT_VERSION but no source uses it"),
                rel,
                fix=_(
                    "Reference @VERSION@ (scripts → *.in + configure_file) or "
                    "PROJECT_VERSION from config.h in at least one source. "
                    "Or run `zfr ize`."
                ),
            )
        ]
    if used and not has_subst:
        return [
            Finding(
                "warn",
                CODE,
                _("sources use @VERSION@/PROJECT_VERSION but meson does not substitute it"),
                used[0],
                fix=_(
                    "Add configuration_data set('VERSION', …) / set_quoted('PROJECT_VERSION', …) "
                    "and configure_file. Or run `zfr ize`."
                ),
            )
        ]
    if role == "app":
        return [
            Finding(
                "note",
                CODE,
                _("no Meson VERSION/PROJECT_VERSION substitution found"),
                rel,
                fix=_(
                    "Wire meson configuration_data for VERSION and use it in a source. "
                    "Or run `zfr ize`."
                ),
            )
        ]
    return []
