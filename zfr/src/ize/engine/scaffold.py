# SPDX-License-Identifier: AGPL-3.0-or-later
"""Ize engine helpers — scaffold missing files, std files, bash completion."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import TYPE_CHECKING

from lib import TEMPLATE_PUFF, template_dir
from ..debian import strip_readme_banner
from ..util import SCAFFOLD, install_std_files, std_file_sources

if TYPE_CHECKING:
    from . import Ize


def add_missing_files(ize: "Ize") -> None:
    try:
        tmpl = template_dir(ize.lang)
    except SystemExit:
        tmpl = None
    if tmpl is not None and tmpl.resolve() == ize.root.resolve():
        tmpl_copy = tmpl
    else:
        tmpl_copy = tmpl
    meson_dest = ize.root / "meson.build"
    if (
        not meson_dest.is_file()
        and not ize._mesonized
        and tmpl_copy is not None
    ):
        src = tmpl_copy / "meson.build"
        if src.is_file():
            ize.copy_file(src, meson_dest, "meson.build from language template")
    if tmpl_copy is None:
        return
    debian_fallback: Path | None = None
    for rel in SCAFFOLD:
        dest = ize.root / rel
        src = tmpl_copy / rel
        if dest.exists():
            if ize.verbose:
                ize.note("skip", rel, "already present")
            continue
        if not src.is_file() and rel.startswith("debian/"):
            if debian_fallback is None:
                for fb_lang in ("c", "cpp", "bash"):
                    try:
                        cand = template_dir(fb_lang)
                    except SystemExit:
                        continue
                    if (cand / "debian" / "control").is_file():
                        debian_fallback = cand
                        break
            if debian_fallback is not None:
                src = debian_fallback / rel
        if not src.is_file():
            continue
        if rel in ("README.md", "README-zh_CN.md"):
            raw = src.read_text(encoding="utf-8", errors="ignore")
            text = strip_readme_banner(raw, ize.name)
            # Also swap template puff placeholders.
            text = text.replace(TEMPLATE_PUFF, ize.name)
            text = text.replace("some_puff1", ize.name)
            ize.write_text(dest, text, f"from {ize.lang} template (banner stripped)")
        else:
            ize.copy_file(src, dest, f"from {ize.lang} template")


def ensure_std_files(ize: "Ize") -> None:
    """Reset LICENSE, .githooks, and .cursor/rules to zfr canonical copies.

    Cursor rules are always refreshed from the running zfr's shipped
    copies of monorepo ``.cursor/rules`` (installed as
    ``share/zephyr/.cursor/rules/``) so projects pick up rule updates on
    ``zfr ize``.
    Also drops ``.cursor`` from ``.gitignore`` and ``git add -f`` the
    installed rules so they are trackable.
    """
    from lib import apply_name_replacements, instantiation_pairs
    from .gitignore import ensure_gitignore_tracks_cursor

    ensure_gitignore_tracks_cursor(ize)

    sources = std_file_sources()
    if not sources:
        return
    dirty = False
    for rel, src in sources.items():
        dest = ize.root / rel
        existed = dest.is_file()
        if rel == "LICENSE":
            expected = src.read_text(encoding="utf-8")
            if ize.name and ize.name != "zephyr":
                expected = apply_name_replacements(
                    expected, instantiation_pairs(ize.name)
                )
            same = existed and dest.read_text(encoding="utf-8") == expected
        else:
            same = existed and dest.read_bytes() == src.read_bytes()
        if same:
            if ize.verbose:
                ize.note("skip", rel, "already up to date")
            continue
        dirty = True
        action = "update" if existed else "add"
        if rel == "LICENSE":
            detail = "standard file (name-substituted)"
        elif rel.startswith(".cursor/rules/"):
            detail = "cursor-rules"
        else:
            detail = "standard file"
        ize.note(action, rel, detail)
    if ize.dry_run:
        return
    if dirty:
        install_std_files(ize.root, project=ize.name)
    git = shutil.which("git")
    if git and (ize.root / ".git").exists():
        subprocess.run(
            [git, "config", "core.hooksPath", ".githooks"],
            cwd=ize.root,
            check=False,
        )
        if (ize.root / ".cursor" / "rules").is_dir():
            subprocess.run(
                [git, "add", "-f", "--", ".cursor/"],
                cwd=ize.root,
                check=False,
                capture_output=True,
            )
            if ize.verbose or dirty:
                ize.note("update", ".cursor/", "git add -f")


def ensure_completion(ize: "Ize") -> None:
    """Ensure a bash-completion stub exists for each command puff.

    Stubs live under ``completions/`` so a root ``*.bash`` file does not
    flip language detection toward bash. Locale-suffixed names
    (``cmd-ar.bash``) are never created — bash completion is not translated.
    """
    from l10n import stem_locale_suffix
    from ..util import _puff_names

    # Drop mistaken locale-suffixed stubs from older ize runs.
    comp = ize.root / "completions"
    if comp.is_dir():
        for p in sorted(comp.iterdir()):
            if not p.is_file():
                continue
            stem = p.stem
            if stem.endswith(".bash"):
                stem = Path(stem).stem
            if stem_locale_suffix(stem) is None:
                continue
            rel = str(p.relative_to(ize.root))
            if ize.dry_run:
                ize.note("would-update", rel, "remove locale-suffixed completion")
                continue
            p.unlink(missing_ok=True)
            ize.note("update", rel, "remove locale-suffixed completion")

    puffs = _puff_names(ize.root) or [ize.name]
    for puff in puffs:
        if stem_locale_suffix(puff) is not None:
            continue
        dest = ize.root / f"{puff}.bash"
        if dest.is_file():
            continue
        alt = ize.root / "completions" / f"{puff}.bash"
        if alt.is_file():
            continue
        alt_in = ize.root / "completions" / f"{puff}.in"
        if alt_in.is_file():
            continue
        body = (
            f"# bash completion for {puff} (stub; extend as needed)\n"
            f"complete -F _longopt {puff} 2>/dev/null || true\n"
        )
        ize.write_text(
            ize.root / "completions" / f"{puff}.bash",
            body,
            f"bash-completion stub {puff}",
        )
