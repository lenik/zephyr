# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for hardcoded path/version lint, tarignore, and cursor-rules refresh."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from support import add_src_to_path

add_src_to_path()


class SourceSizeDocSkipTests(unittest.TestCase):
    def test_docs_and_bash_not_flagged(self) -> None:
        from lint.rules.ZL0001.rule import lint
        from lint.session import Session

        with tempfile.TemporaryDirectory(prefix="zfr-srcsize-") as tmp:
            root = Path(tmp)
            (root / "man").mkdir()
            long = "\n".join(f"line {i}" for i in range(1200))
            adoc = root / "man" / "app.adoc"
            readme = root / "README.md"
            bash = root / "app.bash"
            tiny = root / "src" / "tiny.py"
            (root / "src").mkdir()
            adoc.write_text(long, encoding="utf-8")
            readme.write_text(long, encoding="utf-8")
            bash.write_text(long, encoding="utf-8")
            tiny.write_text("x = 1\n", encoding="utf-8")
            findings = lint(
                [adoc, readme, bash, tiny], Session(root=root, role="app")
            )
            self.assertFalse(
                any(f.code == "source.long" and f.severity != "ok" for f in findings),
                [f.message for f in findings],
            )
            self.assertTrue(
                any(f.code == "source.long" and f.severity == "ok" for f in findings)
            )


class HardcodedLintTests(unittest.TestCase):
    def test_flags_script_path_and_version(self) -> None:
        from lint.rules.ZL0090.rule import lint as lint_path
        from lint.rules.ZL0091.rule import lint as lint_ver
        from lint.session import Session

        with tempfile.TemporaryDirectory(prefix="zfr-hc-") as tmp:
            root = Path(tmp)
            (root / "debian").mkdir()
            (root / "debian" / "changelog").write_text(
                "demo (1.2.3) testing; urgency=medium\n\n  * x\n\n"
                " -- A <a@b.c>  Fri, 11 Sep 2026 00:00:00 +0000\n",
                encoding="utf-8",
            )
            (root / "src").mkdir()
            (root / "src" / "tool.sh").write_text(
                "#!/bin/sh\nDATADIR=/usr/share/demo\necho '1.2.3'\n",
                encoding="utf-8",
            )
            session = Session(root=root, role="app")
            path_codes = {f.code for f in lint_path([], session) if f.severity == "warn"}
            ver_codes = {f.code for f in lint_ver([], session) if f.severity == "warn"}
            self.assertIn("source.hardcoded.path", path_codes)
            self.assertIn("source.hardcoded.version", ver_codes)

    def test_skips_already_templated(self) -> None:
        from lint.rules.ZL0092.rule import lint
        from lint.session import Session

        with tempfile.TemporaryDirectory(prefix="zfr-hc-ok-") as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "src" / "tool.in").write_text(
                "#!/bin/sh\necho @VERSION@ @DATADIR@\n",
                encoding="utf-8",
            )
            findings = lint([], Session(root=root, role="app"))
            self.assertTrue(any(f.code == "source.hardcoded" and f.severity == "ok" for f in findings))


class TarIgnoreTests(unittest.TestCase):
    def test_gitignore_style_patterns(self) -> None:
        from tarignore import TarIgnore

        spec = TarIgnore.from_text(
            "# comment\n"
            "*.o\n"
            "/build/\n"
            "tmp/\n"
            "!tmp/keep\n"
            "secret.txt\n"
        )
        self.assertTrue(spec.match("foo.o"))
        self.assertTrue(spec.match("build", is_dir=True))
        self.assertTrue(spec.match("build/x"))
        self.assertTrue(spec.match("tmp/a"))
        self.assertFalse(spec.match("tmp/keep"))
        self.assertTrue(spec.match("secret.txt"))
        self.assertFalse(spec.match("readme.md"))

    def test_dist_honors_tarignore(self) -> None:
        from dist import _directory_archive
        from tarignore import TarIgnore
        import tarfile

        with tempfile.TemporaryDirectory(prefix="zfr-dist-ti-") as tmp:
            root = Path(tmp) / "proj"
            root.mkdir()
            (root / "keep.txt").write_text("ok\n", encoding="utf-8")
            (root / "drop.me").write_text("no\n", encoding="utf-8")
            (root / ".tarignore").write_text("drop.me\n", encoding="utf-8")
            dest = Path(tmp) / "out.tar.gz"
            _directory_archive(
                root,
                dest,
                "proj-1.0",
                fmt="gz",
                tarignore=TarIgnore.load(root),
            )
            with tarfile.open(dest, "r:gz") as tf:
                names = set(tf.getnames())
            self.assertTrue(any(n.endswith("keep.txt") for n in names))
            self.assertFalse(any(n.endswith("drop.me") for n in names))


class CursorRulesPreferSourceTests(unittest.TestCase):
    def test_prefers_in_tree_cursor_rules(self) -> None:
        from cursor_rules import RULE_NAMES, cursor_rule_src

        for name in RULE_NAMES:
            src = cursor_rule_src(name)
            self.assertIsNotNone(src, name)
            assert src is not None
            self.assertTrue(src.is_file(), name)
            # Checkout → monorepo .cursor/rules (single source of truth).
            resolved = src.resolve()
            self.assertEqual(resolved.name, name)
            self.assertEqual(resolved.parent.name, "rules")
            self.assertEqual(resolved.parent.parent.name, ".cursor")

    def test_ships_author_rule(self) -> None:
        from cursor_rules import cursor_rule_src

        src = cursor_rule_src("author.mdc")
        self.assertIsNotNone(src)
        assert src is not None
        text = src.read_text(encoding="utf-8")
        self.assertIn("Maintainer", text)
        self.assertIn("bodz.net", text)
        self.assertIn("<package>@bodz.net", text)
        self.assertNotIn("Lenik (谢继雷)", text)


if __name__ == "__main__":
    unittest.main()
