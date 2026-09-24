# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0079: template.coverage"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0079"
CODE = 'template.coverage'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0002']
TITLE = "Language template structural files present"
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
    from lib import LANGS, TEMPLATE_PUFF, _is_zfr_cli_package, iter_files, template_dir
    from lint.template import (
        _DEBIAN_TMPL_SKIP,
        _expected_rel,
        _is_noise_scaffold,
        _project_name,
        is_optional_scaffold,
    )
    from lint.util import is_example_shared_rel

    root = session.root
    lang = session.lang
    role = session.role
    if role == "meta" or lang not in LANGS:
        return []
    if _is_zfr_cli_package(root):
        return [
            Finding(
                "ok",
                CODE,
                _("zfr CLI package is not a language template"),
            )
        ]
    try:
        tmpl = template_dir(lang)
    except SystemExit:
        return []
    if tmpl.resolve() == root.resolve():
        return []
    skip_top = {
        "build",
        "rpmbuild",
        ".git",
        "CLAUDE.md",
        ".cursor",
        ".githooks",
        ".vscode",
    }
    name = _project_name(root)
    required_missing: list[str] = []
    optional_missing: list[str] = []
    for path in iter_files(tmpl):
        rel = path.relative_to(tmpl)
        if rel.parts and rel.parts[0] in skip_top:
            continue
        if TEMPLATE_PUFF in path.name or TEMPLATE_PUFF in rel.as_posix():
            continue
        if is_example_shared_rel(rel):
            continue
        if (
            rel.parts
            and rel.parts[0] == "debian"
            and (
                rel.name in _DEBIAN_TMPL_SKIP
                or rel.name.endswith(".debhelper")
                or rel.name.endswith(".debhelper.log")
                or rel.name.endswith(".buildinfo")
            )
        ):
            continue
        expected = _expected_rel(rel, name)
        if (root / expected).exists():
            continue
        top = expected.parts[0] if expected.parts else ""
        root_names = {"meson.build", "README.md", "README-zh_CN.md", "VERSION"}
        if top in {"debian", "man", "docs", "src", "tests", "packaging"} or (
            len(expected.parts) == 1 and expected.name in root_names
        ):
            rel_s = expected.as_posix()
            if _is_noise_scaffold(rel_s):
                continue
            if is_optional_scaffold(rel_s, lang):
                optional_missing.append(rel_s)
            else:
                required_missing.append(rel_s)

    if not required_missing and not optional_missing:
        return [Finding("ok", CODE, _("structural files from the language template are present"))]

    if not required_missing:
        preview = ", ".join(f"{p} [optional]" for p in optional_missing[:12])
        more = "" if len(optional_missing) <= 12 else _(" (+%d more)") % (len(optional_missing) - 12)
        return [
            Finding(
                "ok",
                CODE,
                _("language template %(lang)s optional scaffolding not in this tree: %(preview)s%(more)s")
                % {"lang": lang, "preview": preview, "more": more},
                fix=_(
                    "Optional only (safe to omit): non-rpm packaging/*, src/Makefile, "
                    "and language helpers such as clib src/{bulk.h,c_pch.h,lib.c,lib.h}. "
                    "Do not copy build/ or debian leftover stamp files."
                ),
            )
        ]

    preview = ", ".join(f"{p} [required]" for p in required_missing[:12])
    more = "" if len(required_missing) <= 12 else _(" (+%d more)") % (len(required_missing) - 12)
    opt_note = ""
    if optional_missing:
        opt_bits = [f"{p} [optional]" for p in optional_missing[:8]]
        opt_note = _(" Also absent (optional, not required): %(opts)s.") % {
            "opts": ", ".join(opt_bits)
            + ("" if len(optional_missing) <= 8 else _(" (+%d more)") % (len(optional_missing) - 8))
        }
    return [
        Finding(
            "note",
            CODE,
            _("language template %(lang)s has extra scaffolding not in this tree: %(preview)s%(more)s")
            % {"lang": lang, "preview": preview, "more": more}
            + opt_note,
            fix=_(
                "Compare with the %(lang)s template under pkgdatadir. Copy missing "
                "[required] debian/man/docs/src/tests/packaging/rpm files "
                "(packaging/rpm/ uses %(name)s.spec, not zephyr.spec; "
                "debian/%(name)s.substvars not zephyr.substvars), or `zfr add` puffs. "
                "[optional] items (non-rpm packaging/*, src/Makefile, clib/cpplib "
                "bulk/pch/lib helpers, …) may be omitted. "
                "Do not copy build/ or debian leftover stamp files. "
                "Example commons modules are optional."
            )
            % {"lang": lang, "name": name},
        )
    ]
