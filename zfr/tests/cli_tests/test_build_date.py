# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for Debian XB-Build-Date stamping."""

from __future__ import annotations

import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from support import add_src_to_path

add_src_to_path()

from pkg.build_date import (  # noqa: E402
    stamp_control_text,
    stamp_project_debs,
    update_checksums,
)


def _tiny_deb(path: Path, package: str, version: str) -> None:
    tree = path.parent / f"{package}-tree"
    (tree / "DEBIAN").mkdir(parents=True)
    (tree / "DEBIAN" / "control").write_text(
        f"Package: {package}\n"
        f"Version: {version}\n"
        "Architecture: all\n"
        "Maintainer: Test <test@example.com>\n"
        "Description: stamp test\n",
        encoding="utf-8",
    )
    subprocess.run(["dpkg-deb", "-b", str(tree), str(path)], check=True, capture_output=True)


class BuildDateStampTests(unittest.TestCase):
    def test_stamp_control_text_adds_and_replaces(self) -> None:
        added = stamp_control_text("Package: x\nVersion: 1\n", "Fri, 01 Jan 2027 04:00:00 +0800")
        self.assertIn("XB-Build-Date: Fri, 01 Jan 2027 04:00:00 +0800\n", added)
        replaced = stamp_control_text(added, "Fri, 01 Jan 2027 05:00:00 +0800")
        self.assertEqual(replaced.count("XB-Build-Date:"), 1)
        self.assertIn("XB-Build-Date: Fri, 01 Jan 2027 05:00:00 +0800\n", replaced)

    def test_update_checksums_rewrites_deb_lines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            deb = Path(tmp) / "demo_1.0_all.deb"
            deb.write_bytes(b"abc")
            body = (
                "Checksums-Sha256:\n"
                " 0000000000000000000000000000000000000000000000000000000000000000 3 demo_1.0_all.deb\n"
                "Files:\n"
                " 00000000000000000000000000000000 3 utils optional demo_1.0_all.deb\n"
            )
            new = update_checksums(body, deb.name, deb)
            sha = hashlib.sha256(b"abc").hexdigest()
            md5 = hashlib.md5(b"abc").hexdigest()
            self.assertIn(f"{sha} 3 demo_1.0_all.deb", new)
            self.assertIn(f"{md5} 3 utils optional demo_1.0_all.deb", new)

    def test_stamp_project_debs_writes_field_and_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            root = parent / "demo"
            (root / "debian").mkdir(parents=True)
            (root / "debian" / "control").write_text(
                "Source: demo\n\nPackage: demo\n",
                encoding="utf-8",
            )
            (root / "debian" / "changelog").write_text(
                "demo (1.0) unstable; urgency=medium\n\n  * Test.\n\n"
                " -- Test <test@example.com>  Fri, 01 Jan 2027 04:00:00 +0800\n",
                encoding="utf-8",
            )
            (root / "VERSION").write_text("1.0\n", encoding="utf-8")
            deb = parent / "demo_1.0_all.deb"
            _tiny_deb(deb, "demo", "1.0")
            (parent / "demo_1.0_amd64.buildinfo").write_text(
                "Format: 1.0\n"
                "Source: demo\n"
                "Version: 1.0\n"
                "Build-Date: Fri, 01 Jan 2027 04:12:00 +0800\n"
                "Checksums-Sha256:\n"
                f" {hashlib.sha256(deb.read_bytes()).hexdigest()} {deb.stat().st_size} {deb.name}\n",
                encoding="utf-8",
            )
            (parent / "demo_1.0_amd64.changes").write_text(
                "Format: 1.8\n"
                "Source: demo\n"
                "Version: 1.0\n"
                "Checksums-Sha256:\n"
                f" {hashlib.sha256(deb.read_bytes()).hexdigest()} {deb.stat().st_size} {deb.name}\n"
                "Files:\n"
                f" {hashlib.md5(deb.read_bytes()).hexdigest()} {deb.stat().st_size} utils optional {deb.name}\n",
                encoding="utf-8",
            )
            stamped = stamp_project_debs(root)
            self.assertEqual(stamped, [deb])
            field = subprocess.check_output(
                ["dpkg-deb", "-f", str(deb), "XB-Build-Date"],
                text=True,
            ).strip()
            self.assertEqual(field, "Fri, 01 Jan 2027 04:12:00 +0800")
            sha = hashlib.sha256(deb.read_bytes()).hexdigest()
            self.assertIn(sha, (parent / "demo_1.0_amd64.changes").read_text(encoding="utf-8"))
            self.assertIn(sha, (parent / "demo_1.0_amd64.buildinfo").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
