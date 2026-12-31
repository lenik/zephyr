#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Stamp XB-Build-Date onto unsigned CI .deb artifacts in a directory."""

from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

FIELD = "XB-Build-Date"


def stamp_now() -> str:
    return datetime.now().astimezone().strftime("%a, %d %b %Y %H:%M:%S %z")


def clearsign_body(text: str) -> str:
    if not text.startswith("-----BEGIN PGP SIGNED MESSAGE-----"):
        return text
    parts = text.split("\n\n", 1)
    if len(parts) != 2:
        return text
    body = parts[1]
    end = body.find("\n-----BEGIN PGP SIGNATURE-----")
    if end >= 0:
        body = body[:end]
    return body.lstrip("\n")


def stamp_control(text: str, stamp: str) -> str:
    lines = []
    replaced = False
    for line in text.splitlines():
        if line.lower().startswith(FIELD.lower() + ":"):
            lines.append(f"{FIELD}: {stamp}")
            replaced = True
        else:
            lines.append(line)
    if not replaced:
        lines.append(f"{FIELD}: {stamp}")
    return "\n".join(lines) + "\n"


def digests(path: Path) -> tuple[int, str, str, str]:
    data = path.read_bytes()
    return (
        len(data),
        hashlib.md5(data).hexdigest(),
        hashlib.sha1(data).hexdigest(),
        hashlib.sha256(data).hexdigest(),
    )


def update_checksums(text: str, filename: str, path: Path) -> str:
    size, md5, sha1, sha256 = digests(path)
    name = re.escape(filename)
    text = re.sub(rf"(?m)^(\s*)[0-9a-fA-F]{{32}} \d+ {name}$", rf"\g<1>{md5} {size} {filename}", text)
    text = re.sub(rf"(?m)^(\s*)[0-9a-fA-F]{{40}} \d+ {name}$", rf"\g<1>{sha1} {size} {filename}", text)
    text = re.sub(rf"(?m)^(\s*)[0-9a-fA-F]{{64}} \d+ {name}$", rf"\g<1>{sha256} {size} {filename}", text)
    text = re.sub(
        rf"(?m)^(\s*)[0-9a-fA-F]{{32}} \d+ (\S+ \S+) {name}$",
        rf"\g<1>{md5} {size} \g<2> {filename}",
        text,
    )
    return text


def stamp_deb(deb: Path, stamp: str) -> None:
    with tempfile.TemporaryDirectory(prefix="zfr-ci-stamp-") as tmp:
        tree = Path(tmp) / "pkg"
        subprocess.run(["dpkg-deb", "-R", str(deb), str(tree)], check=True)
        control = tree / "DEBIAN" / "control"
        control.write_text(stamp_control(control.read_text(encoding="utf-8"), stamp), encoding="utf-8")
        rebuilt = Path(tmp) / deb.name
        subprocess.run(["dpkg-deb", "--root-owner-group", "-b", str(tree), str(rebuilt)], check=True)
        shutil.copy2(rebuilt, deb)


def main() -> int:
    work = Path(sys.argv[1] if len(sys.argv) > 1 else "/work")
    stamp = stamp_now()
    for info in sorted(work.glob("*.buildinfo")):
        body = clearsign_body(info.read_text(encoding="utf-8", errors="replace"))
        match = re.search(r"(?m)^Build-Date:\s*(.+)$", body)
        if match:
            stamp = match.group(1).strip()
            break
    debs = sorted([*work.glob("*.deb"), *work.glob("*.ddeb"), *work.glob("*.udeb")])
    for deb in debs:
        stamp_deb(deb, stamp)
    updates = {deb.name: deb for deb in debs}
    for meta in [*sorted(work.glob("*.buildinfo")), *sorted(work.glob("*.changes"))]:
        text = meta.read_text(encoding="utf-8", errors="replace")
        body = clearsign_body(text)
        new = body
        for name, path in updates.items():
            new = update_checksums(new, name, path)
        meta.write_text(new if new.endswith("\n") else new + "\n", encoding="utf-8")
        updates[meta.name] = meta
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
