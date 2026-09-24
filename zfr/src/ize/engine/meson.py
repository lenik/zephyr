# SPDX-License-Identifier: AGPL-3.0-or-later
"""Ize engine helpers — Meson and man-page patching."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from lib import iter_files
from .cache import cached_text
from .. import man as _man
from ..util import *  # noqa: F403

convert_man_file = _man.convert_man_file
_man_target = _man._man_target
strip_install_man_paths = _man.strip_install_man_paths
discover_man_stems = _man.discover_man_stems
strip_help2man_blocks = _man.strip_help2man_blocks
ensure_meson_man_targets = _man.ensure_meson_man_targets
has_foreach_man_targets = _man.has_foreach_man_targets
stub_man_adoc = _man.stub_man_adoc


def _migrate_legacy_docs_man(ize: "Ize") -> None:
    """Move leftover ``docs/**/*.adoc`` man sources into ``man/`` (zephyr style)."""
    legacy = ize.root / "docs"
    man = ize.root / "man"
    if not legacy.is_dir():
        return
    moved = 0
    for adoc in sorted(legacy.rglob("*.adoc")):
        if not adoc.is_file():
            continue
        rel = adoc.relative_to(legacy)
        dest = man / rel
        if dest.exists():
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        adoc.rename(dest)
        ize.note("move", _rel(ize.root, dest), f"from docs/{rel.as_posix()}")
        moved += 1
    # Drop empty locale dirs under docs/; keep docs/ if other files remain.
    for path in sorted(legacy.rglob("*"), reverse=True):
        if path.is_dir():
            try:
                path.rmdir()
            except OSError:
                pass
    try:
        legacy.rmdir()
    except OSError:
        pass
    if moved:
        meson = ize.root / "meson.build"
        if meson.is_file():
            text = cached_text(ize, meson)
            new = (
                text.replace("'docs/", "'man/")
                .replace('"docs/', '"man/')
                .replace("'docs' /", "'man' /")
                .replace('"docs" /', '"man" /')
            )
            if new != text:
                ize.write_text(meson, new, "docs/ → man/ in meson man inputs")


if TYPE_CHECKING:
    from . import Ize


def patch_meson_build(ize: "Ize") -> None:
    path = ize.root / "meson.build"
    if not path.is_file():
        return
    text = cached_text(ize, path)
    orig = text
    details: list[str] = []

    if _GIT_DESCRIBE_RE.search(text):
        text = _GIT_DESCRIBE_RE.sub(lambda _m: VERSION_SHELL, text, count=1)
        details.append("version via zfr version")
    elif "zfr version" not in text:
        proj_end = _project_call_end(text)
        proj = text[text.find("project(") : proj_end] if proj_end else ""
        ver_lit = re.search(r"version\s*:\s*'[^']+'", proj or text)
        if ver_lit:
            text = re.sub(
                r"version\s*:\s*'[^']+'",
                lambda _m: "version: " + VERSION_RUN,
                text,
                count=1,
            )
            details.append("replace hardcoded project version")
        elif proj_end and not re.search(r"version\s*:", proj):
            def _inject(m: re.Match[str]) -> str:
                return m.group(0) + "\n    version: " + VERSION_RUN + ","
            text2, n = re.subn(
                r"project\s*\(\s*['\"][^'\"]+['\"]\s*,?",
                _inject,
                text,
                count=1,
            )
            if n:
                text = text2
                details.append("inject zfr version")

    end = _project_call_end(text)
    if end is not None:
        insert_at = end
        proj_span = text[text.find("project(") : end]
        if not re.search(r"license\s*:", proj_span) and _AGPL not in proj_span:
            # Insert before closing paren; ensure a comma after the previous arg.
            before = text[: end - 1].rstrip()
            sep = "" if before.endswith(",") else ","
            extra_license = f"{sep}\n    license: '{_AGPL}'"
            text = before + extra_license + text[end - 1 :]
            insert_at = len(before) + len(extra_license) + 1  # past ')'
            details.append("license AGPL-3.0-or-later")
            end = insert_at
        after = text[end:]
        author, email = _maintainer(ize.root)
        block = ""
        if "project_author" not in text:
            block += f"\nproject_author = '{author}'\n"
        if "project_email" not in text:
            block += f"project_email = '{email}'\n"
        if "project_year" not in text:
            block += "project_year = 2026\n"
        if block:
            text = text[:end] + block + after
            details.append("project_author/email/year")

    if "asciidoctor" not in text:
        text += "\nasciidoctor = find_program('asciidoctor', required: true)\n"
        details.append("find_program asciidoctor")

    if "pkgdocdir" not in text:
        bits: list[str] = []
        if not re.search(r"\bprefix\s*=", text):
            bits.append("prefix = get_option('prefix')")
        if not re.search(r"\bbindir\s*=", text):
            bits.append("bindir = prefix / get_option('bindir')")
        if not re.search(r"\bdatadir\s*=", text):
            bits.append("datadir = prefix / get_option('datadir')")
        if not re.search(r"\bmandir\s*=", text):
            bits.append("mandir = prefix / get_option('mandir')")
        bits.append("pkgdocdir = datadir / 'doc' / meson.project_name()")
        text += "\n" + "\n".join(bits) + "\n"
        details.append("prefix/bindir/datadir/mandir/pkgdocdir")

    if "fs = import('fs')" not in text and "import('fs')" not in text:
        text += "\nfs = import('fs')\n"
        details.append("import fs")

    docs = [
        p
        for p in (
            list((ize.root / "man").glob("*.adoc"))
            if (ize.root / "man").is_dir()
            else []
        )
    ]
    if docs:
        stems = sorted(p.stem for p in docs)
        text, man_details = ensure_meson_man_targets(text, stems)
        details.extend(man_details)

    if not re.search(r"run_target\s*\(\s*['\"]look['\"]", text):
        text += LOOK_TARGET
        details.append("run_target look")

    license_files = [
        n for n in ("LICENSE", "README.md", "README-zh_CN.md") if (ize.root / n).is_file()
    ]
    if license_files and "install_dir: pkgdocdir" not in text:
        quoted = ",\n        ".join(f"'{n}'" for n in license_files)
        text += (
            "\ninstall_data(\n    [\n        "
            + quoted
            + ",\n    ],\n    install_dir: pkgdocdir,\n)\n"
        )
        details.append("install LICENSE/README")

    completions = sorted(ize.root.glob("*.bash"))
    comp_dir = ize.root / "completions"
    if comp_dir.is_dir():
        completions.extend(
            sorted(
                p
                for p in comp_dir.glob("*.bash")
                if p.is_file() and not p.name.startswith(".")
            )
        )
    # Already installing completions via foreach over apps / puffs — leave alone.
    has_apps_completion = bool(
        re.search(
            r"foreach\b[^:]+:\s*apps\.keys\(\).*?bash-completion",
            text,
            re.DOTALL,
        )
        or re.search(
            r"bash-completion.*?foreach\b[^:]+:\s*apps\.keys\(\)",
            text,
            re.DOTALL,
        )
    )
    if completions and not has_apps_completion:
        # Prefer install_data of each path; rename to command stem.
        entries: list[str] = []
        for p in completions:
            rel = p.relative_to(ize.root).as_posix()
            entries.append(f"    '{rel}'")
        names = ",\n".join(entries)
        block = f"""
bash_files = [
{names},
]

foreach file : bash_files
name = fs.stem(file)
install_data(
    file,
    install_dir: datadir / 'bash-completion' / 'completions',
    rename: name,
)
endforeach
"""
        if "bash-completion" not in text:
            if "fs = import('fs')" not in text and "fs=import('fs')" not in text:
                # fs.stem needs the fs module
                text += "\nfs = import('fs')\n"
            text += block
            details.append("install bash-completion")
        else:
            new_text, nsub = re.subn(
                r"bash_files\s*=\s*\[[^\]]*\]",
                "bash_files = [\n" + names + ",\n]",
                text,
                count=1,
                flags=re.S,
            )
            if nsub and new_text != text:
                text = new_text
                details.append("refresh bash-completion list")

    if text != orig:
        ize.write_text(path, text if text.endswith("\n") else text + "\n", ", ".join(details))

def convert_manpages(ize: "Ize") -> None:
    from l10n import stem_locale_suffix

    _migrate_legacy_docs_man(ize)

    docs = ize.root / "man"
    man_re = re.compile(r"^(?P<stem>.+)\.(?P<section>[1-9][a-zA-Z]*)(?:\.in)?$")
    for path in list(iter_files(ize.root)):
        m = man_re.match(path.name)
        if not m:
            continue
        rel_parts = path.resolve().relative_to(ize.root.resolve()).parts
        if any(part in SKIP_MAN_PARTS for part in rel_parts):
            continue
        stem = m.group("stem")
        section = m.group("section")
        # Locale-named groff (cmd-ar.1) → man/<locale>/cmd.adoc, not docs/cmd-ar.adoc.
        loc_split = stem_locale_suffix(stem)
        if loc_split is not None:
            base, loc = loc_split
            dest = docs / loc / f"{base}.adoc"
            man_stem = base
        else:
            dest = docs / f"{stem}.adoc"
            man_stem = stem
        if dest.is_file():
            if ize.verbose:
                ize.note("skip", _rel(ize.root, dest), "adoc already exists")
            continue
        try:
            adoc = convert_man_file(path, man_stem, section=section)
        except OSError as e:
            ize.note("skip", _rel(ize.root, path), f"convert failed: {e}")
            continue
        if len(adoc.strip()) < 40:
            ize.note("skip", _rel(ize.root, path), "conversion too small")
            continue
        ize.write_text(dest, adoc, f"from {_rel(ize.root, path)}", kind="convert")
        rel_src = _rel(ize.root, path)
        if path.parent in (ize.root, ize.root / "man", ize.root / "man"):
            ize.note("convert", rel_src, "removed groff source; meson generates manpage")
            if not ize.dry_run:
                path.unlink(missing_ok=True)
        meson = ize.root / "meson.build"
        if meson.is_file():
            text = cached_text(ize, meson)
            new = strip_install_man_paths(
                text, {rel_src, path.name, f"{stem}.{section}"}
            )
            if new != text:
                ize.write_text(meson, new, f"drop groff {rel_src} from install_man")

def patch_meson_man_targets(ize: "Ize") -> None:
    path = ize.root / "meson.build"
    if not path.is_file() or not (ize.root / "man").is_dir():
        return
    text = cached_text(ize, path)
    orig = text
    details: list[str] = []
    if "asciidoctor" not in text:
        text += "\nasciidoctor = find_program('asciidoctor', required: true)\n"
        details.append("find_program asciidoctor")
    if "mandir" not in text:
        text += (
            "\nprefix = get_option('prefix')\n"
            "mandir = prefix / get_option('mandir')\n"
        )
        details.append("mandir")
    # Strip leftover install_man(.../*.adoc) from a prior ize run.
    cleaned = strip_install_man_paths(text, set())
    if cleaned != text:
        text = cleaned
        details.append("remove AsciiDoc paths from install_man")
    stems = sorted(p.stem for p in (ize.root / "man").glob("*.adoc") if p.is_file())
    text, man_details = ensure_meson_man_targets(text, stems)
    details.extend(man_details)
    if text != orig:
        ize.write_text(path, text if text.endswith("\n") else text + "\n", ", ".join(details))


def ensure_man_stubs(ize: "Ize") -> None:
    """Create man/*.adoc stubs when Autotools mans were help2man-only."""
    docs = ize.root / "man"
    existing = list(docs.glob("*.adoc")) if docs.is_dir() else []
    stems = discover_man_stems(ize.root, ize.name)
    # Only create stubs for stems that lack adoc.
    missing = [(s, sec) for s, sec in stems if not (docs / f"{s}.adoc").is_file()]
    if not missing and existing:
        # Still strip help2man if we already have adoc.
        meson = ize.root / "meson.build"
        if meson.is_file():
            text = cached_text(ize, meson)
            cleaned = strip_help2man_blocks(text)
            if cleaned != text:
                ize.write_text(meson, cleaned, "remove help2man blocks (AsciiDoc mans)")
        return
    if not missing:
        missing = [(ize.name, "1")]
    summary = ""
    control = ize.root / "debian" / "control"
    if control.is_file():
        m = re.search(
            r"^Description:\s*(.+)$",
            control.read_text(encoding="utf-8", errors="ignore"),
            re.M,
        )
        if m:
            summary = m.group(1).strip()
    for stem, section in missing:
        dest = docs / f"{stem}.adoc"
        body = stub_man_adoc(stem, section, summary=summary or f"{stem} utility")
        ize.write_text(dest, body, "AsciiDoc man stub for lint/layout.docs")
    meson = ize.root / "meson.build"
    if meson.is_file():
        text = cached_text(ize, meson)
        cleaned = strip_help2man_blocks(text)
        if cleaned != text:
            ize.write_text(meson, cleaned, "remove help2man blocks (AsciiDoc mans)")
