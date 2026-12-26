# SPDX-License-Identifier: AGPL-3.0-or-later
"""Ize engine helpers — debian/control, rules, docs, changelog."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from create import DEFAULT_DISTRIBUTION, DEFAULT_INIT_VERSION, _write_debian_changelog
from lib import changelog_version, version_file_version
from ..debian import (
    ensure_debian_docs,
    ensure_debian_rules_meson,
    patch_debian_control as _patch_debian_control,
)
from ..util import _maintainer

if TYPE_CHECKING:
    from . import Ize


def patch_debian_control(ize: "Ize") -> None:
    path = ize.root / "debian" / "control"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    from ..rpm_files import _all_meson_texts

    arch_bins = bool(re.search(r"\bexecutable\s*\(", _all_meson_texts(ize.root)))
    from lib import project_uses_bash_shlib

    new, notes = _patch_debian_control(
        text,
        lang=ize.lang,
        arch_binaries=arch_bins,
        uses_bash_shlib=project_uses_bash_shlib(ize.root),
    )
    if new != text:
        ize.write_text(path, new, ", ".join(notes) or "debian/control lint alignment")

    compat = ize.root / "debian" / "compat"
    if compat.is_file():
        # debhelper-compat in control supersedes debian/compat; drop stale levels.
        try:
            compat.unlink()
            ize.note("convert", "debian/compat", "removed (use debhelper-compat in control)")
        except OSError:
            pass


def ensure_debian_rules(ize: "Ize") -> None:
    path = ize.root / "debian" / "rules"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8", errors="ignore")
    new, notes = ensure_debian_rules_meson(text)
    if new != text:
        # Keep executable bit.
        mode = path.stat().st_mode
        ize.write_text(path, new, ", ".join(notes) or "debian/rules")
        path.chmod(mode)


def fix_debian_docs(ize: "Ize") -> None:
    notes = ensure_debian_docs(ize.root)
    if notes:
        ize.note("update", "debian/docs", ", ".join(notes))


def ensure_changelog_version(ize: "Ize") -> None:
    changelog = ize.root / "debian" / "changelog"
    if not changelog.is_file():
        if ize.dry_run:
            ize.note("add", "debian/changelog", "initial changelog")
        else:
            author, email = _maintainer(ize.root)
            ver = version_file_version(ize.root) or DEFAULT_INIT_VERSION
            _write_debian_changelog(
                ize.root,
                package=ize.name,
                version=ver,
                distribution=DEFAULT_DISTRIBUTION,
                author=author,
                email=email,
            )
            ize.note("add", "debian/changelog", f"{ize.name} ({ver})")
    ver = changelog_version(ize.root)
    version_path = ize.root / "VERSION"
    if ver and (not version_path.is_file() or version_file_version(ize.root) != ver):
        ize.write_text(version_path, ver + "\n", "snapshot of debian/changelog")
    if ver:
        from manifest_versions import changelog_manifest_version, manifest_changes

        manifest_ver = changelog_manifest_version(ize.root)
        for item in manifest_changes(ize.root):
            if item["text"] != item["updated"]:
                ize.write_text(
                    ize.root / item["path"],
                    item["updated"],
                    f"package version from debian/changelog ({manifest_ver})",
                )
