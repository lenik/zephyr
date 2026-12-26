# SPDX-License-Identifier: AGPL-3.0-or-later
"""Shared helpers for the zfr CLI tools (zephyr template collection)."""

from __future__ import annotations

import os
import re
import shutil
import sys
from pathlib import Path
from typing import Iterable

# Placeholder example app name shipped in templates.
TEMPLATE_PUFF = "some_puff1"

# Zephyr style: gettext catalogs should cover at least these locales.
# English (en) is the source msgid language and is not listed in LINGUAS.
# User-facing aliases zh-cn / zh-tw map to gettext zh_CN / zh_TW.
# Default lint level is L1; see l10n.L10N_LEVELS for L0–L3 tier coverage.
from l10n import L10N_LEVELS, linguas_for_level, parse_l10n_level
from versioning import (  # noqa: F401
    apply_version_modifiers,
    changelog_date,
    changelog_version,
    cli_dependency_versions,
    cli_release_date,
    cli_root,
    cli_version,
    format_cli_version_banner,
    git_describe_version,
    project_version,
    rpm_compatible_version,
    version_file_version,
)

RECOMMENDED_I18N_SOURCE = "en"
RECOMMENDED_I18N_LINGUAS = L10N_LEVELS["L1"]

SKIP_DIR_NAMES = {
    ".git",
    ".hg",
    ".svn",
    ".cache",
    ".cursor",
    ".vscode",
    "build",
    # debian/ is included so create/rename rewrite Source/Package/Description
    "dist",
    "rpmbuild",
    "node_modules",
    "bin",
    "obj",
    "target",
    "cargo-target",
    "__pycache__",
    "meson-info",
    "meson-logs",
    "meson-private",
}


def snake_to_pascal(name: str) -> str:
    parts = re.split(r"[_\-]+", name)
    return "".join(p[:1].upper() + p[1:] if p else "" for p in parts)


def case_variants(name: str) -> dict[str, str]:
    """Return lower / UPPER / Pascal forms for a snake_case-ish identifier."""
    lower = name
    upper = re.sub(r"[_\-]+", "_", name).upper()
    pascal = snake_to_pascal(name)
    return {"lower": lower, "upper": upper, "pascal": pascal}


def replacement_pairs(old: str, new: str) -> list[tuple[str, str]]:
    """Ordered (old, new) pairs for content/path rewriting (longest first)."""
    o = case_variants(old)
    n = case_variants(new)
    pairs = [
        (o["upper"], n["upper"]),
        (o["pascal"], n["pascal"]),
        (o["lower"], n["lower"]),
    ]
    # Deduplicate while preserving order.
    seen: set[str] = set()
    out: list[tuple[str, str]] = []
    for a, b in pairs:
        if a in seen or a == b:
            continue
        seen.add(a)
        out.append((a, b))
    return out


def apply_text_replacements(text: str, pairs: Iterable[tuple[str, str]]) -> str:
    for old, new in pairs:
        text = text.replace(old, new)
    return text


def apply_name_replacements(name: str, pairs: Iterable[tuple[str, str]]) -> str:
    for old, new in pairs:
        if old in name:
            name = name.replace(old, new)
    return name


def instantiation_pairs(
    project: str, puff: str | None = None
) -> list[tuple[str, str]]:
    """Pairs to instantiate a template: puff tokens first, then project tokens."""
    pairs: list[tuple[str, str]] = []
    if puff:
        pairs.extend(replacement_pairs(TEMPLATE_PUFF, puff))
    if project and project != "zephyr":
        # Template placeholder is still "zephyr"; CLI name "zfr" is never rewritten.
        pairs.extend(replacement_pairs("zephyr", project))
    return pairs


def _relative_skip_parts(path: Path, root: Path) -> bool:
    """Skip only dirs under *root* (not e.g. a parent named bin/ or zephyr/)."""
    try:
        rel = path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return any(part in SKIP_DIR_NAMES for part in rel.parts)


def _looks_like_template_root(path: Path) -> bool:
    """True if *path* holds multiple zephyr language template trees."""
    n = sum(
        1
        for lang in ("c", "clib", "python", "rust")
        if (path / lang / "meson.build").is_file()
    )
    return n >= 2


def pkgdatadir() -> Path:
    env = os.environ.get("ZFR_PKGDATADIR") or os.environ.get("ZEPHYR_PKGDATADIR")
    if env:
        return Path(env)

    try:
        import paths_config  # type: ignore

        return Path(paths_config.PKGDATADIR)
    except Exception:
        pass

    here = Path(__file__).resolve()
    # Checkout: zfr/src/lib.py — templates in monorepo parent.
    # Installed: share/zephyr/zfr/lib.py — pkgdatadir is the parent.
    mod_dir = here.parent
    if (mod_dir / "zfr").is_file():
        if mod_dir.name == "src":
            zfr_pkg = mod_dir.parent
            monorepo = zfr_pkg.parent
            if _looks_like_template_root(monorepo):
                return monorepo
            if _looks_like_template_root(zfr_pkg):
                return zfr_pkg
            return zfr_pkg
        return mod_dir.parent

    for base in (Path(sys.prefix), Path("/usr"), Path("/usr/local")):
        cand = base / "share" / "zephyr"
        if cand.is_dir():
            return cand

    return mod_dir


def template_dir(lang: str) -> Path:
    root = pkgdatadir()
    path = root / lang
    if not path.is_dir():
        raise SystemExit(f"template not found for language {lang!r}: {path}")
    return path


# Dot-directories kept when walking (matches lint.scanner).
_DOT_KEEP_WALK = frozenset({".githooks", ".github", ".config"})


def iter_files(root: Path, *, honour_gitignore: bool = True) -> Iterable[Path]:
    """Yield files under *root*, skipping noise dirs and (by default) gitignored paths.

    Nested ``.gitignore`` files are honoured the same way as ``lint.scanner`` so
    collectors do not walk packaging stage trees or ``debian/<pkg>/`` install dirs.
    Pass ``honour_gitignore=False`` only when a full physical walk is required.
    """
    root = root.resolve()
    gi = None
    if honour_gitignore:
        from lint.gitignores import GitIgnoreStack

        gi = GitIgnoreStack(root)

    def visit(abs_dir: Path, rel: str) -> Iterable[Path]:
        try:
            names = os.listdir(abs_dir)
        except OSError:
            return
        subdirs: list[tuple[Path, str]] = []
        for name in names:
            if name in SKIP_DIR_NAMES:
                continue
            if name.startswith(".") and name not in _DOT_KEEP_WALK:
                continue
            child = abs_dir / name
            child_rel = f"{rel}/{name}" if rel else name
            try:
                is_dir = child.is_dir() and not child.is_symlink()
            except OSError:
                continue
            if gi is not None and gi.ignored(child_rel, is_dir=is_dir):
                continue
            if is_dir:
                subdirs.append((child, child_rel))
            else:
                try:
                    if child.is_file() or child.is_symlink():
                        yield child
                except OSError:
                    continue
        for child, child_rel in subdirs:
            if gi is not None:
                gi.enter(child, child_rel)
            try:
                yield from visit(child, child_rel)
            finally:
                if gi is not None:
                    gi.leave()

    yield from visit(root, "")


def is_probably_text(path: Path) -> bool:
    try:
        data = path.read_bytes()[:8192]
    except OSError:
        return False
    if b"\0" in data:
        return False
    try:
        data.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def rewrite_tree(
    root: Path,
    pairs: list[tuple[str, str]],
    *,
    rename_paths: bool = True,
) -> tuple[int, int]:
    """Rewrite file contents and optionally rename paths under root."""
    if not pairs:
        return 0, 0
    files_changed = 0
    for path in list(iter_files(root)):
        if not is_probably_text(path):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        new = apply_text_replacements(text, pairs)
        if new != text:
            path.write_text(new, encoding="utf-8")
            files_changed += 1

    renamed = 0
    if rename_paths:
        paths: list[Path] = []
        for dirpath, dirnames, filenames in os.walk(root, topdown=False):
            p = Path(dirpath)
            if _relative_skip_parts(p, root):
                continue
            for fn in filenames:
                paths.append(p / fn)
            if p != root:
                paths.append(p)
        paths.sort(key=lambda x: len(str(x)), reverse=True)
        for path in paths:
            new_name = apply_name_replacements(path.name, pairs)
            if new_name == path.name:
                continue
            dest = path.with_name(new_name)
            if dest.exists():
                # Puff and project tokens can map to the same name (e.g.
                # some_puff1.pot and zephyr.pot → mycerts.pot). Drop the
                # duplicate path; content was already rewritten above.
                if path.is_dir():
                    shutil.rmtree(path)
                else:
                    path.unlink(missing_ok=True)
                renamed += 1
                continue
            path.rename(dest)
            renamed += 1
    return files_changed, renamed


def _is_zfr_meta_repo(root: Path) -> bool:
    """True if root is the multi-language zephyr template meta-repo."""
    # Module-level __getattr__ only serves external attribute access.
    from lang import LANGS

    lang_meson = sum(
        1 for lang in LANGS if (root / lang / "meson.build").is_file()
    )
    if lang_meson < 3:
        return False
    has_zfr = (
        (root / "zfr" / "src" / "zfr").is_file()
        or (root / "zfr" / "meson.build").is_file()
        or (root / "tools" / "zfr").is_file()
        or (root / "src" / "zfr").is_file()
    )
    meson = root / "meson.build"
    if meson.is_file():
        txt = meson.read_text(encoding="utf-8", errors="ignore")
        if "template_langs" in txt:
            return True
        if "foreach lang" in txt and "pkgdatadir" in txt:
            return True
    zfr_meson = root / "zfr" / "meson.build"
    if zfr_meson.is_file():
        ztxt = zfr_meson.read_text(encoding="utf-8", errors="ignore")
        if "template_langs" in ztxt or "install_templates.py" in ztxt:
            return True
    return has_zfr


def _is_zfr_cli_package(root: Path) -> bool:
    """True if *root* is the zfr CLI / zephyr helper package (not a language template)."""
    return (root / "src" / "zfr").is_file() and (root / "src" / "lib.py").is_file()


_DEP_FIELD = re.compile(
    r"^(Build-Depends(?:-Indep|-Arch)?|Depends|Recommends|Suggests):",
    re.I,
)


def _control_depends_text(control_txt: str) -> str:
    """Keep only Depends / Build-Depends field bodies (not Description)."""
    lines: list[str] = []
    taking = False
    for line in control_txt.splitlines():
        if _DEP_FIELD.match(line):
            taking = True
            lines.append(line)
            continue
        if taking:
            if line.startswith((" ", "\t")):
                lines.append(line)
            else:
                taking = False
    return "\n".join(lines)


def _is_clib_project(root: Path, meson_txt: str, control_txt: str = "") -> bool:
    """Distinguish clib (shared/static lib template) from simple c CLI."""
    if re.search(r"\bshared_library\s*\(", meson_txt):
        return True
    if re.search(r"\bpkgconfig\.generate\s*\(", meson_txt) and (
        root / "src" / "lib.c"
    ).is_file():
        return True
    if (root / "src" / "lib.c").is_file() and re.search(
        r"\bbas-c\b|\blibbas-c(?:-dev)?\b", meson_txt + "\n" + control_txt, re.I
    ):
        return True
    if re.search(r"\blibbas-c-dev\b", control_txt, re.I) and _has_ext_shallow(
        root, ".c", ".h"
    ):
        return True
    return False


def _looks_like_bash_shlib(root: Path, control_txt: str = "") -> bool:
    if re.search(r"\bbash-shlib\b", control_txt, re.I):
        return True
    return project_uses_bash_shlib(root)


def project_uses_bash_shlib(root: Path) -> bool:
    """True when project sources actually import/source bash-shlib.

    Declaring ``Depends: bash-shlib`` alone does not count — data-only or
    plain bash packages should not be forced to depend on it.
    """
    for base in _shallow_source_dirs(root):
        if base == root:
            candidates = [p for p in root.iterdir() if p.is_file()]
        else:
            candidates = list(iter_files(base))
        for path in candidates:
            try:
                head = path.read_text(encoding="utf-8", errors="ignore")[:4000]
            except OSError:
                continue
            if re.search(r"\bimport\s+cliboot\b", head) or re.search(
                r"(?:^|\n)\s*\. shlib(?:-import)?\b|\bshlib-import\b", head
            ):
                return True
    return False


def _shallow_source_dirs(root: Path) -> list[Path]:
    """Project dirs to scan for sources — never sibling language templates."""
    dirs = [root]
    for name in ("src", "cmd", "apps", "tests"):
        p = root / name
        if p.is_dir():
            dirs.append(p)
    return dirs


def _has_ext_shallow(root: Path, *exts: str) -> bool:
    """True if any file with one of exts exists under shallow project dirs."""
    want = {e.lower() for e in exts}
    for base in _shallow_source_dirs(root):
        if base == root:
            for path in root.iterdir():
                if path.is_file() and path.suffix.lower() in want:
                    return True
            continue
        for path in iter_files(base):
            if path.suffix.lower() in want:
                return True
    return False


def _cs_project_markers(root: Path) -> bool:
    if (root / "zephyr.sln").is_file() or any(root.glob("*.csproj")):
        return True
    apps = root / "apps"
    if apps.is_dir():
        if any(apps.glob("*.csproj")) or any(apps.glob("*/*.csproj")):
            return True
    return False



def _is_cpplib_project(root: Path, meson_txt: str, control_txt: str = "") -> bool:
    """Distinguish cpplib (shared/static lib template) from simple cpp CLI."""
    if re.search(r"\bshared_library\s*\(", meson_txt):
        return True
    if re.search(r"\bpkgconfig\.generate\s*\(", meson_txt) and (
        root / "src" / "lib.cpp"
    ).is_file():
        return True
    if (root / "src" / "lib.cpp").is_file() and re.search(
        r"\bbas-cpp\b|\blibbas-cpp(?:-dev)?\b", meson_txt + "\n" + control_txt, re.I
    ):
        return True
    if re.search(r"\blibbas-cpp-dev\b", control_txt, re.I) and _has_ext_shallow(
        root, ".cpp", ".hpp", ".h"
    ):
        return True
    return False


def find_project_dir(start: Path | None = None) -> Path:
    """Resolve the package directory (monorepo-aware).

    Prefer the nearest *packagedir* with zephyr shape over climbing to a
    multi-language *repodir* (meta-repo root). Standalone repos return the
    same path for package and repo.
    """
    from shape import find_packagedir

    return find_packagedir(start)


def append_meson_list_entry(meson_path: Path, list_name: str, entry: str) -> bool:
    """Insert entry into a Meson list like app_sources = [ ... ] if missing."""
    text = meson_path.read_text(encoding="utf-8")
    if entry in text:
        return False
    pattern = re.compile(
        rf"({re.escape(list_name)}\s*=\s*\[)([^\]]*?)(\])",
        re.S,
    )
    match = pattern.search(text)
    if not match:
        return False
    body = match.group(2)
    indent = "    "
    m_indent = re.search(r"\n([ \t]+)'", body)
    if m_indent:
        indent = m_indent.group(1)
    if body.strip():
        new_body = body.rstrip() + "\n" + indent + f"'{entry}',\n"
    else:
        new_body = f"\n{indent}'{entry}',\n"
    text = text[: match.start(2)] + new_body + text[match.end(2) :]
    meson_path.write_text(text, encoding="utf-8")
    return True


def remove_meson_list_entry(meson_path: Path, entry: str) -> bool:
    if not meson_path.is_file():
        return False
    text = meson_path.read_text(encoding="utf-8")
    new, n = re.subn(
        rf"[ \t]*'{re.escape(entry)}',?[ \t]*\n",
        "",
        text,
    )
    if n:
        meson_path.write_text(new, encoding="utf-8")
        return True
    return False


def copy_renamed_file(src: Path, dest: Path, pairs: list[tuple[str, str]]) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if is_probably_text(src):
        text = src.read_text(encoding="utf-8")
        dest.write_text(apply_text_replacements(text, pairs), encoding="utf-8")
        mode = src.stat().st_mode
        dest.chmod(mode)
    else:
        shutil.copy2(src, dest)


def relative_to(path: Path, root: Path) -> Path:
    return path.resolve().relative_to(root.resolve())


_LANG_EXPORTS = frozenset(
    {
        "CANDIDATE_LANGS",
        "LANGS",
        "detect_lang",
        "empty_scores",
        "rank_langs",
        "score_langs",
    }
)


def __getattr__(name: str):
    """Lazy-load language detection (keeps `zfr -h` / light imports fast)."""
    if name in _LANG_EXPORTS:
        import lang as _lang

        value = getattr(_lang, name)
        globals()[name] = value
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted(set(globals()) | _LANG_EXPORTS)
