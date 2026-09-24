# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0016: debian.VERSION_sync"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0016"
CODE = 'debian.VERSION_sync'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/debian/']
DEFAULT_SEVERITY = 'varies'
IZEABLE = True
IZE_TARGETS = ['ZI0003', 'ZI0004', 'ZI0005', 'ZI0006']
TITLE = "VERSION matches debian/changelog"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []
    from finding import Finding
    from i18n import _
    from lib import changelog_version, version_file_version

    root = session.root
    ch_ver = changelog_version(root)
    file_ver = version_file_version(root)
    if not (ch_ver and file_ver):
        return []
    if ch_ver.lstrip("v") != file_ver.lstrip("v"):
        from lint.layout import _find_git_root, _core_hooks_dir, _pre_commit_syncs_version

        hook_ok = False
        git_root = _find_git_root(root)
        candidates: list[Path] = []
        if git_root is not None:
            candidates.append(_core_hooks_dir(git_root) / "pre-commit")
            candidates.append(git_root / ".githooks" / "pre-commit")
        candidates.append(root / ".githooks" / "pre-commit")
        for hook in candidates:
            if hook.is_file() and _pre_commit_syncs_version(hook):
                hook_ok = True
                break
        if hook_ok:
            return [
                Finding(
                    "ok",
                    "debian.VERSION_sync",
                    _(
                        "VERSION=%(file)r differs from changelog %(changelog)r; "
                        "githook will sync on next commit"
                    )
                    % {"file": file_ver, "changelog": ch_ver},
                    "VERSION",
                )
            ]
        return [
            Finding(
                "warn",
                "debian.VERSION_sync",
                _("VERSION=%(file)r != changelog %(changelog)r")
                % {"file": file_ver, "changelog": ch_ver},
                "VERSION",
                fix=_(
                    "VERSION should match the latest debian/changelog entry "
                    "(pre-commit hook updates it). Git describe may still differ."
                ),
            )
        ]
    return [
        Finding("ok", "debian.VERSION_sync", _("VERSION matches changelog %s") % ch_ver, "VERSION")
    ]
