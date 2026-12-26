# SPDX-License-Identifier: AGPL-3.0-or-later
"""Synchronize language package manifests with debian/changelog.

This module is also embedded in the standard pre-commit hook, so it uses only
the standard library and supports Python 3.9.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

_SKIP_DIRS = {
    ".git", ".hg", ".svn", ".cache", ".venv", "venv", "env", "node_modules",
    "vendor", "vendors", "third_party", "third-party", "subprojects",
    "target", "cargo-target", "build", "dist", "obj", "rpmbuild",
    "__pycache__", ".tox", ".mypy_cache", ".pytest_cache", "site-packages",
    ".dart_tool", "deps", "_build",
}

_NAMES = {
    "Cargo.toml", "Cargo.lock", "package.json", "package-lock.json",
    "npm-shrinkwrap.json", "pyproject.toml", "setup.cfg",
    "tauri.conf.json", "tauri.conf.json5", "composer.json", "pubspec.yaml",
    "pom.xml", "mix.exs", "deno.json", "uv.lock",
    "Directory.Build.props",
}


def normalize_version(version: str) -> str:
    """Return the upstream version, without epoch, Debian revision, or -dirty."""
    v = version.strip()
    if re.match(r"^\d+:", v):
        v = v.split(":", 1)[1]
    while v.endswith("-dirty") or v.endswith(".dirty") or v.endswith("+dirty"):
        v = v[:-6]
    if "-" in v:
        v = v.rsplit("-", 1)[0]
    while v.endswith("-dirty") or v.endswith(".dirty") or v.endswith("+dirty"):
        v = v[:-6]
    if re.match(r"^v\d", v):
        v = v[1:]
    # Debian prerelease separator.
    v = v.replace("~", "-")
    return v


def changelog_manifest_version(root: Path) -> str | None:
    path = Path(root) / "debian" / "changelog"
    if not path.is_file():
        return None
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    for line in lines:
        if not line.strip():
            continue
        m = re.match(r"\S+\s+\(([^)]+)\)", line)
        if m:
            return normalize_version(m.group(1)) or None
        return None
    return None


def _semver(v: str) -> str:
    m = re.match(r"^(\d+)(?:\.(\d+))?(?:\.(\d+))?([-+].*)?$", v)
    if not m:
        return v
    return "%s.%s.%s%s" % (m.group(1), m.group(2) or "0", m.group(3) or "0", m.group(4) or "")


def _is_manifest(name: str) -> bool:
    if name in _NAMES:
        return True
    if name.startswith("tauri.") and name.endswith(".conf.json"):
        return True
    return name.endswith((".csproj", ".fsproj", ".vbproj", ".cabal", ".gemspec"))


def _skip_dir(name: str) -> bool:
    return name in _SKIP_DIRS or name.startswith("obj-") or name.startswith(".")


def _excluded(root: Path, rel: Path) -> bool:
    parts = rel.parts
    for i, part in enumerate(parts[:-1]):
        if _skip_dir(part):
            return True
        parent = root.joinpath(*parts[: i + 1])
        # Independently packaged subprojects have their own source of truth.
        if (parent / "debian" / "changelog").is_file():
            return True
        if parent.is_symlink():
            return True
    path = root / rel
    return path.is_symlink() or not path.is_file()


def discover_manifests(root: Path) -> list[Path]:
    root = Path(root)
    rels: list[Path] = []
    used_git = False
    if shutil.which("git"):
        # Only use git when this project itself is inside a work tree.
        proc = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others",
             "--exclude-standard", "--", "."],
            capture_output=True,
        )
        if proc.returncode == 0 and proc.stdout:
            used_git = True
            rels = [
                Path(os.fsdecode(p))
                for p in proc.stdout.split(b"\0")
                if p
            ]
    if not used_git:
        for base, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if not _skip_dir(d)]
            for name in files:
                rels.append((Path(base) / name).relative_to(root))
    out = []
    for rel in sorted(set(rels)):
        if _is_manifest(rel.name) and not _excluded(root, rel):
            out.append(rel)
    return out


def _read(path: Path) -> str | None:
    try:
        return path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None


_TOKEN = re.compile(
    r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/|[{}\[\]:,]|[^\s{}\[\]:,"]+',
    re.S,
)


def _json_fields(text: str) -> list[tuple[tuple, str, int, int]]:
    """Locate JSON string values without changing formatting."""
    tokens = [
        m for m in _TOKEN.finditer(text)
        if not m.group(0).startswith(("//", "/*"))
    ]
    out: list[tuple[tuple, str, int, int]] = []
    pos = 0

    def parse(path: tuple) -> None:
        nonlocal pos
        if pos >= len(tokens):
            raise ValueError("unexpected end")
        tok = tokens[pos]
        pos += 1
        s = tok.group(0)
        if s == "{":
            while pos < len(tokens) and tokens[pos].group(0) != "}":
                key = tokens[pos]
                pos += 1
                if not key.group(0).startswith('"'):
                    # JSON5 unquoted keys
                    name = key.group(0)
                else:
                    name = json.loads(key.group(0))
                if pos >= len(tokens) or tokens[pos].group(0) != ":":
                    raise ValueError("expected colon")
                pos += 1
                parse(path + (name,))
                if pos < len(tokens) and tokens[pos].group(0) == ",":
                    pos += 1
                elif pos < len(tokens) and tokens[pos].group(0) != "}":
                    raise ValueError("expected object separator")
            if pos >= len(tokens):
                raise ValueError("unterminated object")
            pos += 1
        elif s == "[":
            index = 0
            while pos < len(tokens) and tokens[pos].group(0) != "]":
                parse(path + (index,))
                index += 1
                if pos < len(tokens) and tokens[pos].group(0) == ",":
                    pos += 1
                elif pos < len(tokens) and tokens[pos].group(0) != "]":
                    raise ValueError("expected array separator")
            if pos >= len(tokens):
                raise ValueError("unterminated array")
            pos += 1
        elif s.startswith('"'):
            out.append((path, json.loads(s), tok.start() + 1, tok.end() - 1))

    try:
        parse(())
    except (ValueError, RecursionError):
        return []
    return out


def _toml_fields(text: str) -> list[tuple[str, str, str, int, int]]:
    """Return (section, key, value, start, end) for simple TOML strings."""
    out = []
    section = ""
    offset = 0
    multiline = ""
    for line in text.splitlines(keepends=True):
        stripped = line.strip()
        if multiline:
            if multiline in line:
                multiline = ""
            offset += len(line)
            continue
        header = re.match(r"^\s*(\[\[?[^\]]+\]\]?)\s*(?:#.*)?$", line.rstrip("\r\n"))
        if header:
            section = re.sub(r"\s+", "", header.group(1))
        else:
            m = re.match(
                r"""^\s*([A-Za-z0-9_.-]+)\s*=\s*(["'])([^"'\r\n]*)\2\s*(?:#.*)?$""",
                line.rstrip("\r\n"),
            )
            if m and not stripped.endswith(('"""', "'''")):
                out.append((section, m.group(1), m.group(3),
                            offset + m.start(3), offset + m.end(3)))
            else:
                for quote in ('"""', "'''"):
                    if line.count(quote) % 2 == 1:
                        multiline = quote
                        break
        offset += len(line)
    return out


def _literal(value: str) -> bool:
    """Only rewrite version literals; leave paths, variables, and placeholders."""
    return bool(re.match(r"^v?\d", value))


def _fields(name: str, text: str, version: str) -> list[tuple[str, str, int, int]]:
    """Return (current, expected, start, end) entries for a manifest."""
    out: list[tuple[str, str, int, int]] = []

    def add(current: str, start: int, end: int, expected: str = version) -> None:
        if _literal(current):
            out.append((current, expected, start, end))

    if name == "Cargo.toml":
        for section, key, value, start, end in _toml_fields(text):
            if (section in ("[package]", "[workspace.package]") and key == "version") or (
                section == "[workspace]" and key == "package.version"
            ):
                add(value, start, end, _semver(version))
    elif name == "pyproject.toml":
        for section, key, value, start, end in _toml_fields(text):
            if section in ("[project]", "[tool.poetry]") and key == "version":
                add(value, start, end)
    elif name in ("package.json", "package-lock.json", "npm-shrinkwrap.json",
                  "composer.json", "deno.json") or (
        name.startswith("tauri.") and ("conf.json" in name)
    ):
        fields = _json_fields(text)
        targets = {("version",)}
        if name in ("package-lock.json", "npm-shrinkwrap.json"):
            targets.add(("packages", "", "version"))
        if name.startswith("tauri."):
            targets.add(("package", "version"))
        expected = version if name == "composer.json" else _semver(version)
        for path, value, start, end in fields:
            if path in targets:
                add(value, start, end, expected)
    elif name == "setup.cfg":
        section = ""
        offset = 0
        for line in text.splitlines(keepends=True):
            h = re.match(r"^\s*\[([^\]]+)\]", line)
            if h:
                section = h.group(1).strip()
            elif section == "metadata":
                m = re.match(r"^version\s*[=:]\s*([^\s#;]+)", line)
                if m:
                    add(m.group(1), offset + m.start(1), offset + m.end(1))
            offset += len(line)
    elif name == "pubspec.yaml":
        for m in re.finditer(r"""(?m)^version:[ \t]*(["']?)([^\s"'#]+)\1""", text):
            add(m.group(2), m.start(2), m.end(2))
    elif name.endswith((".csproj", ".fsproj", ".vbproj")) or name == "Directory.Build.props":
        # Ignore XML comments.
        comments = [(m.start(), m.end()) for m in re.finditer(r"<!--.*?-->", text, re.S)]
        for m in re.finditer(
            r"<(Version|PackageVersion|VersionPrefix)>\s*([^<>\s]+)\s*</\1>", text
        ):
            if any(a <= m.start() < b for a, b in comments):
                continue
            expected = version
            if m.group(1) == "VersionPrefix":
                expected = re.split(r"[-+]", version, maxsplit=1)[0]
            add(m.group(2), m.start(2), m.end(2), expected)
    elif name == "pom.xml":
        # Only the direct child of <project>, never <parent> or dependencies.
        depth: list[str] = []
        for m in re.finditer(
            r"<!--.*?-->|<!\[CDATA\[.*?\]\]>|<\?.*?\?>|</?([A-Za-z_][\w:.-]*)(?:\s[^<>]*?)?/?>",
            text, re.S,
        ):
            token = m.group(0)
            tag = m.group(1)
            if not tag:
                continue
            if token.startswith("</"):
                if depth:
                    depth.pop()
            elif token.endswith("/>"):
                continue
            else:
                if depth == ["project"] and tag == "version":
                    end = text.find("</version>", m.end())
                    if end >= 0:
                        raw = text[m.end():end]
                        value = raw.strip()
                        if value:
                            start = m.end() + raw.index(value)
                            add(value, start, start + len(value))
                depth.append(tag)
    elif name.endswith(".cabal"):
        for m in re.finditer(r"(?mi)^version:[ \t]*([^\s]+)", text):
            numeric = re.match(r"\d+(?:\.\d+)*", version)
            add(m.group(1), m.start(1), m.end(1), numeric.group(0) if numeric else version)
    elif name == "mix.exs":
        for m in re.finditer(r"""(?m)^\s*@version\s+(["'])([^"'\r\n]+)\1""", text):
            add(m.group(2), m.start(2), m.end(2), _semver(version))
        for m in re.finditer(r"""\bversion:\s*(["'])([^"'\r\n]+)\1""", text):
            add(m.group(2), m.start(2), m.end(2), _semver(version))
    elif name.endswith(".gemspec"):
        for m in re.finditer(
            r"""(?m)^\s*\w+\.version\s*=\s*(["'])([^"'\r\n]+)\1""", text
        ):
            # RubyGems versions use .pre instead of -pre.
            add(m.group(2), m.start(2), m.end(2), version.replace("-", "."))
    return out


def _apply(text: str, fields: list[tuple[str, str, int, int]]) -> str:
    for current, expected, start, end in sorted(fields, key=lambda f: f[2], reverse=True):
        if current != expected:
            replacement = expected
            text = text[:start] + replacement + text[end:]
    return text


def _lock_fields(
    root: Path, rel: Path, text: str, version: str
) -> list[tuple[str, str, int, int]]:
    """Update only local packages in Cargo.lock and uv.lock."""
    cargo = rel.name == "Cargo.lock"
    manifest_name = "Cargo.toml" if cargo else "pyproject.toml"
    local: set[tuple[str, str]] = set()
    base = root / rel.parent

    for manifest in base.rglob(manifest_name):
        mrel = manifest.relative_to(root)
        if _excluded(root, mrel):
            continue
        content = _read(manifest)
        if content is None:
            continue
        fields = _toml_fields(content)
        section = "[package]" if cargo else "[project]"
        names = [f[2] for f in fields if f[0] == section and f[1] == "name"]
        versions = [f[2] for f in fields if f[0] == section and f[1] == "version"]
        if cargo and not versions:
            if re.search(r"(?m)^\s*version(?:\.workspace\s*=\s*true|\s*=\s*\{\s*workspace\s*=\s*true)", content):
                root_text = _read(base / "Cargo.toml") or ""
                versions = [
                    f[2] for f in _toml_fields(root_text)
                    if (f[0] == "[workspace.package]" and f[1] == "version")
                    or (f[0] == "[workspace]" and f[1] == "package.version")
                ]
        if not cargo and not names:
            names = [f[2] for f in fields if f[0] == "[tool.poetry]" and f[1] == "name"]
            versions = [f[2] for f in fields if f[0] == "[tool.poetry]" and f[1] == "version"]
        if names and versions:
            local.add((names[0], versions[0]))

    out: list[tuple[str, str, int, int]] = []
    if not local:
        return out
    starts = [m.start() for m in re.finditer(r"(?m)^\[\[package\]\][ \t]*\r?$", text)]
    for i, start in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else len(text)
        block = text[start:end]
        # Stop at another top-level table.
        other = re.search(r"(?m)^\[(?!\[package\]\])", block[len("[[package]]"):])
        if other:
            block = block[: len("[[package]]") + other.start()]
        nm = re.search(r'(?m)^name\s*=\s*"([^"\r\n]*)"', block)
        vm = re.search(r'(?m)^version\s*=\s*"([^"\r\n]*)"', block)
        if not nm or not vm:
            continue
        if (nm.group(1), vm.group(1)) not in local:
            continue
        if cargo:
            if re.search(r"(?m)^source\s*=", block):
                continue
            expected = _semver(version)
        else:
            src = re.search(r"(?m)^source\s*=\s*\{([^}]*)\}", block)
            if not src or not re.search(r"\b(editable|virtual)\s*=", src.group(1)):
                continue
            expected = version
        out.append((vm.group(1), expected, start + vm.start(1), start + vm.end(1)))
    return out


def manifest_changes(root: Path) -> list[dict]:
    """Describe manifest files and the content required by debian/changelog."""
    root = Path(root)
    version = changelog_manifest_version(root)
    if not version:
        return []
    # The zephyr meta-repository contains independent language templates.
    if (root / "zfr" / "install_templates.py").is_file():
        return []
    changes = []
    for rel in discover_manifests(root):
        text = _read(root / rel)
        if text is None:
            continue
        if rel.name in ("Cargo.lock", "uv.lock"):
            fields = _lock_fields(root, rel, text, version)
        else:
            fields = _fields(rel.name, text, version)
        if not fields:
            continue
        updated = _apply(text, fields)
        mismatches = [(cur, exp) for cur, exp, _, _ in fields if cur != exp]
        changes.append({
            "path": rel.as_posix(),
            "text": text,
            "updated": updated,
            "mismatches": mismatches,
        })
    return changes


def sync_manifests(root: Path, *, stage: bool = False) -> list[str]:
    root = Path(root)
    changed = []
    # Compute everything first: lockfiles are matched against old manifest versions.
    for item in manifest_changes(root):
        if item["text"] == item["updated"]:
            continue
        path = root / item["path"]
        path.write_bytes(item["updated"].encode("utf-8"))
        changed.append(item["path"])
    if stage and shutil.which("git"):
        # Also stage tracked manifests that already match in the work tree but
        # differ in the index, so the commit itself contains the synced version.
        for item in manifest_changes(root):
            rel = item["path"]
            tracked = subprocess.run(
                ["git", "-C", str(root), "ls-files", "--error-unmatch", "--", rel],
                capture_output=True,
            )
            if tracked.returncode != 0:
                continue
            indexed = subprocess.run(
                ["git", "-C", str(root), "show", ":./" + rel],
                capture_output=True,
            )
            if indexed.returncode != 0:
                continue
            if indexed.stdout != (root / rel).read_bytes():
                try:
                    old = indexed.stdout.decode("utf-8")
                except UnicodeDecodeError:
                    continue
                version = changelog_manifest_version(root) or ""
                if Path(rel).name in ("Cargo.lock", "uv.lock"):
                    needs_stage = rel in changed
                else:
                    needs_stage = rel in changed or any(
                        cur != exp
                        for cur, exp, _, _ in _fields(Path(rel).name, old, version)
                    )
                if needs_stage:
                    subprocess.run(
                        ["git", "--literal-pathspecs", "-C", str(root), "add", "--", rel],
                        check=True,
                    )
    return changed


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    stage = "--stage" in args
    args = [a for a in args if a != "--stage"]
    root = Path(args[0] if args else ".")
    version = changelog_manifest_version(root)
    for rel in sync_manifests(root, stage=stage):
        print("pre-commit: %s -> %s" % (rel, version))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
