# SPDX-License-Identifier: AGPL-3.0-or-later
"""Stamp Debian binary packages with XB-Build-Date after a build."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

from .upload import _debian_names, _debian_versions, _project_version

FIELD = "XB-Build-Date"
_SIGNED = "-----BEGIN PGP SIGNED MESSAGE-----"
_SIG = "-----BEGIN PGP SIGNATURE-----"


def rfc2822_now() -> str:
    return datetime.now().astimezone().strftime("%a, %d %b %Y %H:%M:%S %z")


def clearsign_body(text: str) -> tuple[str, bool]:
    """Return ``(body, was_signed)`` for a Debian control-like file."""
    if not text.startswith(_SIGNED):
        return text, False
    parts = text.split("\n\n", 1)
    if len(parts) != 2:
        return text, False
    body = parts[1]
    end = body.find("\n" + _SIG)
    if end < 0:
        end = body.find(_SIG)
    if end >= 0:
        body = body[:end]
    return body.lstrip("\n"), True


def stamp_control_text(text: str, stamp: str) -> str:
    lines = text.splitlines()
    out: list[str] = []
    replaced = False
    for line in lines:
        if line.lower().startswith(FIELD.lower() + ":"):
            out.append(f"{FIELD}: {stamp}")
            replaced = True
        else:
            out.append(line)
    if not replaced:
        if out and out[-1] != "":
            out.append(f"{FIELD}: {stamp}")
        else:
            out.insert(len(out) - (1 if out and out[-1] == "" else 0), f"{FIELD}: {stamp}")
    return "\n".join(out) + "\n"


def _file_digests(path: Path) -> tuple[int, str, str, str]:
    data = path.read_bytes()
    return (
        len(data),
        hashlib.md5(data).hexdigest(),
        hashlib.sha1(data).hexdigest(),
        hashlib.sha256(data).hexdigest(),
    )


def update_checksums(text: str, filename: str, path: Path) -> str:
    """Replace checksum/size entries for *filename* in a .changes or .buildinfo body."""
    size, md5, sha1, sha256 = _file_digests(path)
    name = re.escape(filename)

    def repl_md5(match: re.Match[str]) -> str:
        return f"{match.group(1)}{md5} {size} {filename}"

    def repl_sha1(match: re.Match[str]) -> str:
        return f"{match.group(1)}{sha1} {size} {filename}"

    def repl_sha256(match: re.Match[str]) -> str:
        return f"{match.group(1)}{sha256} {size} {filename}"

    def repl_files(match: re.Match[str]) -> str:
        return f"{match.group(1)}{md5} {size} {match.group(2)} {filename}"

    text = re.sub(rf"(?m)^(\s*)[0-9a-fA-F]{{32}} \d+ {name}$", repl_md5, text)
    text = re.sub(rf"(?m)^(\s*)[0-9a-fA-F]{{40}} \d+ {name}$", repl_sha1, text)
    text = re.sub(rf"(?m)^(\s*)[0-9a-fA-F]{{64}} \d+ {name}$", repl_sha256, text)
    text = re.sub(
        rf"(?m)^(\s*)[0-9a-fA-F]{{32}} \d+ (\S+ \S+) {name}$",
        repl_files,
        text,
    )
    return text


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _write_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def changelog_signing_key(root: Path) -> str | None:
    """Return a debsign key id from the environment or debian/changelog trailer."""
    for env in ("DEBSIGN_KEYID", "DEBKEY", "DEBEMAIL"):
        val = (os.environ.get(env) or "").strip()
        if val:
            return val
    path = root / "debian" / "changelog"
    if not path.is_file():
        return None
    for line in reversed(path.read_text(encoding="utf-8", errors="replace").splitlines()):
        if not line.startswith(" -- "):
            continue
        match = re.search(r"<([^>]+)>", line)
        if match:
            return match.group(1).strip()
    return None


def _debsign(path: Path, *, key: str | None = None) -> None:
    if not shutil.which("debsign"):
        raise SystemExit(f"zfr package: debsign is required to re-sign {path.name}")
    cmd = ["debsign", "--re-sign"]
    if key:
        cmd.append(f"-k{key}")
    cmd.append(str(path))
    subprocess.run(cmd, check=True, stdin=subprocess.DEVNULL)


def rewrite_metadata(path: Path, updates: dict[str, Path], *, key: str | None = None) -> None:
    if not path.is_file():
        return
    body, signed = clearsign_body(_read_text(path))
    new = body
    for name, artifact in updates.items():
        new = update_checksums(new, name, artifact)
    if new == body and not signed:
        return
    _write_text(path, new if new.endswith("\n") else new + "\n")
    if signed:
        _debsign(path, key=key)


def stamp_deb(deb: Path, stamp: str) -> None:
    with tempfile.TemporaryDirectory(prefix="zfr-build-date-") as tmp:
        tree = Path(tmp) / "pkg"
        subprocess.run(
        ["dpkg-deb", "-R", str(deb), str(tree)],
        check=True,
        capture_output=True,
    )
        control = tree / "DEBIAN" / "control"
        control.write_text(stamp_control_text(control.read_text(encoding="utf-8"), stamp), encoding="utf-8")
        rebuilt = Path(tmp) / deb.name
        subprocess.run(
            ["dpkg-deb", "--root-owner-group", "-b", str(tree), str(rebuilt)],
            check=True,
            capture_output=True,
        )
        shutil.copy2(rebuilt, deb)


def _matching_artifacts(parent: Path, names: list[str], versions: list[str], suffixes: tuple[str, ...]) -> list[Path]:
    hits: list[Path] = []
    for path in parent.iterdir():
        if not path.is_file():
            continue
        if not path.name.endswith(suffixes):
            continue
        if not any(path.name.startswith(f"{name}_") or path.name.startswith(f"{name}-") for name in names):
            continue
        if versions and not any(f"_{ver}_" in path.name or f"_{ver}." in path.name or path.name.endswith(f"_{ver}") for ver in versions):
            # Debian versions may include revision; accept substring match on version token.
            if not any(ver in path.name for ver in versions):
                continue
        hits.append(path)
    return sorted(hits)


def project_build_stamp(root: Path) -> str:
    parent = root.parent
    sources, packages = _debian_names(root)
    names = list(dict.fromkeys([*sources, *packages, root.name]))
    versions = _debian_versions(root, _project_version(root))
    infos = _matching_artifacts(parent, names, versions, (".buildinfo",))
    for info in reversed(infos):
        body, _ = clearsign_body(_read_text(info))
        match = re.search(r"(?m)^Build-Date:\s*(.+)$", body)
        if match:
            return match.group(1).strip()
    return rfc2822_now()


def stamp_project_debs(root: Path, *, dry_run: bool = False) -> list[Path]:
    """Rewrite this project's built .deb/.ddeb files with XB-Build-Date."""
    root = root.resolve()
    if dry_run:
        return []
    parent = root.parent
    sources, packages = _debian_names(root)
    names = list(dict.fromkeys([*sources, *packages, root.name]))
    versions = _debian_versions(root, _project_version(root))
    debs = _matching_artifacts(parent, names, versions, (".deb", ".ddeb", ".udeb"))
    if not debs:
        return []
    stamp = project_build_stamp(root)
    for deb in debs:
        stamp_deb(deb, stamp)
    updates = {deb.name: deb for deb in debs}
    key = changelog_signing_key(root)
    # Re-sign .buildinfo before .changes so the parent file can pick up the
    # new child checksums when debsign refreshes referenced metadata.
    for meta in _matching_artifacts(parent, names, versions, (".buildinfo",)):
        rewrite_metadata(meta, updates, key=key)
        updates[meta.name] = meta
    for meta in _matching_artifacts(parent, names, versions, (".changes",)):
        rewrite_metadata(meta, updates, key=key)
    return debs


def main(argv: list[str] | None = None) -> int:
    import sys

    args = list(sys.argv[1:] if argv is None else argv)
    root = Path(args[0] if args else os.getcwd())
    stamped = stamp_project_debs(root)
    for deb in stamped:
        print(deb)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
