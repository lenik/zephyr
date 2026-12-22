# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for zfr-build / zfr-package detection helpers."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from support import add_src_to_path

add_src_to_path()

from buildsys import detect_build_system  # noqa: E402
from pkg import detect_packaging_kinds, package_deb  # noqa: E402
from pkg.upload import _find_changes, _find_rpms  # noqa: E402
from pkg_docker import debian_build_inner  # noqa: E402


class BuildsysDetectTests(unittest.TestCase):
    def test_meson(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "meson.build").write_text("project('x')\n", encoding="utf-8")
            info = detect_build_system(root)
            assert info is not None
            self.assertEqual(info.name, "meson")

    def test_cmake_over_make(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "CMakeLists.txt").write_text("project(x)\n", encoding="utf-8")
            (root / "Makefile").write_text("all:\n\ttrue\n", encoding="utf-8")
            info = detect_build_system(root)
            assert info is not None
            self.assertEqual(info.name, "cmake")

    def test_autotools(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "configure.ac").write_text("AC_INIT([x],[1])\n", encoding="utf-8")
            info = detect_build_system(root)
            assert info is not None
            self.assertEqual(info.name, "autotools")


class PackagingDetectTests(unittest.TestCase):
    def test_deb_and_rpm(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "debian").mkdir()
            (root / "debian" / "control").write_text("Source: x\n", encoding="utf-8")
            (root / "packaging" / "rpm").mkdir(parents=True)
            (root / "packaging" / "rpm" / "Makefile").write_text("all:\n", encoding="utf-8")
            kinds = [k.name for k in detect_packaging_kinds(root)]
            self.assertIn("deb", kinds)
            self.assertIn("rpm", kinds)

    def test_npm(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text('{"name":"x"}\n', encoding="utf-8")
            kinds = [k.name for k in detect_packaging_kinds(root)]
            self.assertEqual(kinds, ["npm"])


class DockerDebianExtractTests(unittest.TestCase):
    def test_inner_script_uses_debuild(self) -> None:
        script = debian_build_inner("zephyr", ["-us", "-uc"], jobs=4)
        self.assertIn("cd zephyr", script)
        self.assertIn("debuild", script)
        self.assertIn("-j4", script)
        self.assertIn("parallel=4", script)
        self.assertIn("-us", script)
        self.assertIn("mk-build-deps", script)

    def test_inner_script_auto_jobs_bare_j(self) -> None:
        script = debian_build_inner("zephyr", ["-us", "-uc"], jobs=None)
        self.assertIn("debuild -j ", script)
        self.assertNotIn("-j4", script)
        self.assertNotIn("parallel=", script)

    def test_package_deb_docker_dry_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "proj"
            root.mkdir()
            (root / "debian").mkdir()
            (root / "debian" / "control").write_text("Source: x\n", encoding="utf-8")
            # dry-run must not require build4/docker on PATH
            package_deb(root, docker=True, dry_run=True)


class UploadArtifactSelectionTests(unittest.TestCase):
    def test_find_changes_ignores_sibling_same_version(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            root = parent / "videoquality"
            (root / "debian").mkdir(parents=True)
            (root / "VERSION").write_text("0.1.1\n", encoding="utf-8")
            (root / "debian" / "control").write_text(
                "Source: videoquality\n\nPackage: videoquality\n",
                encoding="utf-8",
            )
            (parent / "ecc2_0.1.1_amd64.changes").write_text("other", encoding="utf-8")
            (parent / "modelarc_0.1.1_amd64.changes").write_text("other", encoding="utf-8")
            want = parent / "videoquality_0.1.1_amd64.changes"
            want.write_text("ours", encoding="utf-8")
            self.assertEqual(_find_changes(root, "0.1.1"), want)

    def test_find_changes_source_differs_from_dirname(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            root = parent / "zfr"
            (root / "debian").mkdir(parents=True)
            (root / "VERSION").write_text("2.10.1\n", encoding="utf-8")
            (root / "debian" / "control").write_text(
                "Source: zephyr\n\nPackage: zephyr\n",
                encoding="utf-8",
            )
            (parent / "aaa_2.10.1_amd64.changes").write_text("other", encoding="utf-8")
            want = parent / "zephyr_2.10.1_amd64.changes"
            want.write_text("ours", encoding="utf-8")
            self.assertEqual(_find_changes(root, "2.10.1"), want)

    def test_find_changes_multi_package_control(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            root = parent / "dwarfs-utils"
            (root / "debian").mkdir(parents=True)
            (root / "VERSION").write_text("1.2.0\n", encoding="utf-8")
            (root / "debian" / "control").write_text(
                "Source: dwarfs-utils\n\n"
                "Package: dwarfs-fm\n\n"
                "Package: caja-dwarfs\n\n"
                "Package: dwarfs-utils\n",
                encoding="utf-8",
            )
            (parent / "aaa_1.2.0_amd64.changes").write_text("other", encoding="utf-8")
            # Matches a binary Package: name when Source: .changes is absent
            pkg_changes = parent / "caja-dwarfs_1.2.0_amd64.changes"
            pkg_changes.write_text("pkg", encoding="utf-8")
            self.assertEqual(_find_changes(root, "1.2.0"), pkg_changes)
            # Prefers Source: .changes when present
            src_changes = parent / "dwarfs-utils_1.2.0_amd64.changes"
            src_changes.write_text("src", encoding="utf-8")
            self.assertEqual(_find_changes(root, "1.2.0"), src_changes)

    def test_find_changes_non_native_revision_and_epoch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            root = parent / "videoquality"
            (root / "debian").mkdir(parents=True)
            (root / "VERSION").write_text("0.1.1\n", encoding="utf-8")
            (root / "debian" / "control").write_text(
                "Source: videoquality\n\nPackage: videoquality\n",
                encoding="utf-8",
            )
            (root / "debian" / "changelog").write_text(
                "videoquality (1:0.1.1-2) unstable; urgency=medium\n",
                encoding="utf-8",
            )
            want = parent / "videoquality_0.1.1-2_amd64.changes"
            want.write_text("ours", encoding="utf-8")
            self.assertEqual(_find_changes(root, "0.1.1"), want)

    def test_find_changes_never_falls_back_to_unrelated_project(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            root = parent / "videoquality"
            (root / "debian").mkdir(parents=True)
            (root / "VERSION").write_text("0.1.1\n", encoding="utf-8")
            (root / "debian" / "control").write_text(
                "Source: videoquality\n\nPackage: videoquality\n",
                encoding="utf-8",
            )
            (parent / "ecc2_0.1.1_amd64.changes").write_text("other", encoding="utf-8")
            self.assertIsNone(_find_changes(root, "0.1.1"))

    def test_find_rpms_multi_package_and_version_scoped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            root = parent / "dwarfs-utils"
            (root / "debian").mkdir(parents=True)
            (root / "VERSION").write_text("1.2.0\n", encoding="utf-8")
            (root / "debian" / "control").write_text(
                "Source: dwarfs-utils\n\n"
                "Package: dwarfs-fm\n\n"
                "Package: caja-dwarfs\n",
                encoding="utf-8",
            )
            (parent / "dwarfs-fm-1.1.0-1.noarch.rpm").write_text("old", encoding="utf-8")
            cur1 = parent / "dwarfs-fm-1.2.0-1.noarch.rpm"
            cur2 = parent / "caja-dwarfs-1.2.0-1.noarch.rpm"
            cur1.write_text("new", encoding="utf-8")
            cur2.write_text("new", encoding="utf-8")
            (parent / "dwarfs-utils-1.2.0-1.src.rpm").write_text("src", encoding="utf-8")
            (parent / "ecc2-1.2.0-1.noarch.rpm").write_text("other", encoding="utf-8")
            found = {p.name for p in _find_rpms(root)}
            self.assertEqual(found, {cur1.name, cur2.name})


if __name__ == "__main__":
    unittest.main()
