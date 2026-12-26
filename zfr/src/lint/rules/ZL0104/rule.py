# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0104: layout.manifest_versions"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0104"
CODE = "layout.manifest_versions"
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ["/"]
DEFAULT_SEVERITY = "varies"
IZEABLE = True
IZE_TARGETS = ["ZI0006", "ZI0007"]
TITLE = "Language package versions match debian/changelog"
DETAIL = (
    "Committed language package versions (Cargo.toml, package.json, "
    "pyproject.toml, tauri.conf.json, and similar) must match the upstream "
    "version in debian/changelog, without a -dirty suffix."
)


def matches(pathname: str, session: Any = None) -> bool:
    del pathname, session
    return True


def lint(files: list[Path], session: Any = None) -> list:
    del files
    if session is None:
        return []
    from finding import Finding
    from i18n import _
    from manifest_versions import manifest_changes

    root = session.root
    out = []
    changes = manifest_changes(root)
    for item in changes:
        rel = item["path"]
        if item["mismatches"]:
            for current, expected in item["mismatches"]:
                out.append(
                    Finding(
                        "warn",
                        CODE,
                        _("%(file)s version %(current)s != changelog version %(expected)s")
                        % {"file": rel, "current": current, "expected": expected},
                        rel,
                        fix=_("Run `zfr ize` to stamp language package versions from debian/changelog."),
                    )
                )
        else:
            out.append(
                Finding("ok", CODE, _("%s version matches debian/changelog") % rel, rel)
            )

    if changes:
        from lint.layout import _core_hooks_dir, _find_git_root, _hook_label

        git_root = _find_git_root(root)
        candidates = []
        if git_root is not None:
            candidates.extend([
                _core_hooks_dir(git_root) / "pre-commit",
                git_root / ".githooks" / "pre-commit",
            ])
        candidates.append(root / ".githooks" / "pre-commit")
        for hook in candidates:
            if hook.is_file():
                try:
                    text = hook.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    text = ""
                if "ZFR_MANIFEST_VERSIONS" not in text:
                    out.append(
                        Finding(
                            "warn",
                            CODE,
                            _("pre-commit hook does not sync language package versions"),
                            _hook_label(root, hook),
                            fix=_("Run `zfr ize` to refresh the standard pre-commit hook."),
                        )
                    )
                break
    return out
