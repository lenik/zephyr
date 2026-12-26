# SPDX-License-Identifier: AGPL-3.0-or-later
"""Language package versions follow debian/changelog."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from support import add_src_to_path, run_zephyr

add_src_to_path()

from manifest_versions import manifest_changes, normalize_version, sync_manifests

ROOT = Path(__file__).resolve().parents[2]


class ManifestVersionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.write("debian/changelog",
                   "demo (1.0.3) unstable; urgency=medium\n\n"
                   "  * Initial release.\n\n"
                   " -- Demo <demo@example.com>  Sun, 27 Dec 2026 00:00:00 +0000\n")
        self.write("debian/control", "Source: demo\n\nPackage: demo\n")
        self.write("src-tauri/Cargo.toml",
                   '[package]\nname = "demo"\nversion = "0.1.0"\n\n'
                   '[dependencies]\nserde = { version = "1.0" }\n')
        self.write("src-tauri/Cargo.lock",
                   'version = 3\n\n[[package]]\nname = "demo"\nversion = "0.1.0"\n\n'
                   '[[package]]\nname = "serde"\nversion = "0.1.0"\n'
                   'source = "registry+https://github.com/rust-lang/crates.io-index"\n')
        self.write("src-tauri/tauri.conf.json", '{"version": "0.1.0"}\n')
        self.write("web/package.json",
                   '{"name": "web", "version": "0.1.0", "dependencies": {"a": "0.1.0"}}\n')
        self.write("pyproject.toml", '[project]\nname = "demo"\nversion = "0.1.0"\n')
        self.write("web/node_modules/a/package.json", '{"version": "0.1.0"}\n')
        self.git("init", "-q")
        self.git("add", "-A")

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def read(self, rel: str) -> str:
        return (self.root / rel).read_text(encoding="utf-8")

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", "-C", str(self.root), *args],
            check=True, capture_output=True, text=True,
        ).stdout

    def test_normalization(self) -> None:
        self.assertEqual(normalize_version("1:1.0.3-2"), "1.0.3")
        self.assertEqual(normalize_version("1.0.3-dirty"), "1.0.3")
        self.assertEqual(normalize_version("v1.0.3"), "1.0.3")
        self.assertEqual(normalize_version("1.0.3~rc1-1"), "1.0.3-rc1")

    def test_lint_and_ize(self) -> None:
        from lint.rules.ZL0104.rule import lint

        session = SimpleNamespace(root=self.root)
        findings = lint([], session)
        warned = {f.file for f in findings if f.severity == "warn"}
        self.assertIn("src-tauri/Cargo.toml", warned)
        self.assertIn("src-tauri/tauri.conf.json", warned)
        self.assertIn("web/package.json", warned)
        self.assertIn("pyproject.toml", warned)

        run_zephyr("ize", "--only", "ZI0006", "-n", cwd=self.root)
        self.assertEqual(json.loads(self.read("web/package.json"))["version"], "0.1.0")
        proc = run_zephyr("ize", "--only", "ZI0006", cwd=self.root)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertFalse([i for i in manifest_changes(self.root) if i["mismatches"]])
        self.assertEqual(json.loads(self.read("web/package.json"))["dependencies"]["a"], "0.1.0")
        self.assertIn('serde = { version = "1.0" }', self.read("src-tauri/Cargo.toml"))
        self.assertIn('name = "demo"\nversion = "1.0.3"', self.read("src-tauri/Cargo.lock"))
        self.assertIn('name = "serde"\nversion = "0.1.0"', self.read("src-tauri/Cargo.lock"))
        self.assertEqual(json.loads(self.read("web/node_modules/a/package.json"))["version"], "0.1.0")

    def test_pre_commit_stages_clean_versions(self) -> None:
        hook = self.root / ".githooks" / "pre-commit"
        hook.parent.mkdir()
        shutil.copy2(ROOT / "githooks" / "pre-commit", hook)
        self.write("web/package.json", '{"name": "web", "version": "1.0.3-dirty"}\n')
        self.write("untracked/package.json", '{"version": "0.1.0"}\n')
        env = dict(os.environ, GIT_INDEX_FILE=str(self.root / ".git" / "index"))
        proc = subprocess.run([str(hook)], cwd=self.root, env=env,
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        for rel in ("src-tauri/Cargo.toml", "src-tauri/Cargo.lock",
                    "src-tauri/tauri.conf.json", "web/package.json", "pyproject.toml"):
            self.assertIn("1.0.3", self.git("show", ":" + rel), rel)
            self.assertNotIn("-dirty", self.git("show", ":" + rel), rel)
        self.assertNotIn("untracked/package.json", self.git("ls-files"))
        self.assertEqual(sync_manifests(self.root), [])

    def test_hooks_embed_shared_implementation(self) -> None:
        source = (ROOT / "src" / "manifest_versions.py").read_text(encoding="utf-8")
        hooks = [ROOT / "githooks" / "pre-commit"]
        meta = ROOT.parent / ".githooks" / "pre-commit"
        if meta.is_file():
            hooks.append(meta)
        for hook in hooks:
            text = hook.read_text(encoding="utf-8")
            embedded = text.split("<<'ZFR_MANIFEST_VERSIONS'\n", 1)[1]
            embedded = embedded.split("\nZFR_MANIFEST_VERSIONS\n", 1)[0] + "\n"
            self.assertEqual(embedded, source, str(hook))
