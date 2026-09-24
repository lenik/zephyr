# SPDX-License-Identifier: AGPL-3.0-or-later
"""Lint-related CLI and source-size tests."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from support import ROOT, add_src_to_path

add_src_to_path()


class LintStyleInfoDefaultsTests(unittest.TestCase):
    def test_non_interactive_defaults_info_on(self) -> None:
        from terminal import default_for_ai_purpose, default_lint_style_info

        with patch.object(sys.stdout, "isatty", return_value=False):
            self.assertTrue(default_lint_style_info())
            self.assertTrue(default_for_ai_purpose())

    def test_plain_interactive_shell_defaults_info_off(self) -> None:
        from terminal import default_for_ai_purpose, default_lint_style_info

        env = {
            k: v
            for k, v in os.environ.items()
            if k
            not in {
                "TERM_PROGRAM",
                "TERM_PROGRAM_VERSION",
                "VSCODE_PID",
                "VSCODE_GIT_IPC_HANDLE",
                "CURSOR_TRACE_ID",
                "CURSOR_AGENT",
            }
        }
        with patch.object(sys.stdout, "isatty", return_value=True):
            with patch.dict(os.environ, env, clear=True):
                self.assertFalse(default_lint_style_info())
                self.assertFalse(default_for_ai_purpose())

    def test_cursor_terminal_defaults_info_on(self) -> None:
        from terminal import default_for_ai_purpose, default_lint_style_info

        with patch.object(sys.stdout, "isatty", return_value=True):
            with patch.dict(os.environ, {"TERM_PROGRAM": "cursor"}, clear=False):
                self.assertTrue(default_lint_style_info())
                self.assertTrue(default_for_ai_purpose())

    def test_vscode_pid_defaults_info_on(self) -> None:
        from terminal import default_lint_style_info

        env = {k: v for k, v in os.environ.items() if k != "TERM_PROGRAM"}
        env["VSCODE_PID"] = "12345"
        with patch.object(sys.stdout, "isatty", return_value=True):
            with patch.dict(os.environ, env, clear=True):
                self.assertTrue(default_lint_style_info())

    def test_windsurf_terminal_defaults_info_on(self) -> None:
        from terminal import default_lint_style_info

        with patch.object(sys.stdout, "isatty", return_value=True):
            with patch.dict(os.environ, {"TERM_PROGRAM": "windsurf"}, clear=False):
                self.assertTrue(default_lint_style_info())


class GitignoreLintTests(unittest.TestCase):
    def test_backend_requires_generated_ignore(self) -> None:
        from lint.rules.ZL0083.rule import lint
        from lint.session import Session

        with tempfile.TemporaryDirectory(prefix="zfr-gi-") as tmp:
            root = Path(tmp)
            (root / "package.json").write_text("{}\n", encoding="utf-8")
            (root / ".gitignore").write_text("node_modules/\ndist/\n", encoding="utf-8")
            (root / "backend").mkdir()
            findings = lint([], Session(root=root, role="app"))
            missing = [f for f in findings if f.code == "layout.gitignore.backend"]
            self.assertTrue(missing)
            self.assertEqual(missing[0].severity, "warn")

    def test_backend_gitignore_ok(self) -> None:
        from lint.rules.ZL0083.rule import lint
        from lint.session import Session

        with tempfile.TemporaryDirectory(prefix="zfr-gi-ok-") as tmp:
            root = Path(tmp)
            (root / "package.json").write_text("{}\n", encoding="utf-8")
            (root / ".gitignore").write_text("node_modules/\ndist/\n", encoding="utf-8")
            (root / "backend").mkdir()
            (root / "backend" / ".gitignore").write_text(
                "src/generated/\nnode_modules/\ndist/\n",
                encoding="utf-8",
            )
            findings = lint([], Session(root=root, role="app"))
            self.assertTrue(
                any(
                    f.severity == "ok" and f.code == "layout.gitignore.backend"
                    for f in findings
                )
            )


class AiHintReportTests(unittest.TestCase):
    def test_ai_hint_when_pass_and_dirty(self) -> None:
        from finding import Finding
        from lint.report import format_report

        with tempfile.TemporaryDirectory(prefix="zfr-ai-hint-") as tmp:
            root = Path(tmp)
            text = format_report(
                root,
                "demo",
                "c",
                "app",
                [Finding("ok", "layout.LICENSE", "present", "LICENSE")],
                quiet=True,
                style_info=False,
                for_ai_purpose=True,
            )
            # quiet suppresses AI hint; re-run without quiet + patched dirty
            with patch("lint.report._git_working_tree_dirty", return_value=True):
                text = format_report(
                    root,
                    "demo",
                    "c",
                    "app",
                    [Finding("ok", "layout.LICENSE", "present", "LICENSE")],
                    quiet=False,
                    style_info=False,
                    for_ai_purpose=True,
                )
            self.assertIn("AI hint", text)
            self.assertIn("changelog", text.lower())

    def test_no_ai_hint_when_clean(self) -> None:
        from finding import Finding
        from lint.report import format_report

        with tempfile.TemporaryDirectory(prefix="zfr-ai-clean-") as tmp:
            root = Path(tmp)
            with patch("lint.report._git_working_tree_dirty", return_value=False):
                text = format_report(
                    root,
                    "demo",
                    "c",
                    "app",
                    [Finding("ok", "layout.LICENSE", "present", "LICENSE")],
                    quiet=False,
                    style_info=False,
                    for_ai_purpose=True,
                )
            self.assertNotIn("AI hint", text)


class ZephyrLintSourceTests(unittest.TestCase):
    def test_skips_example_commons_module(self) -> None:
        from lint.rules.ZL0001.rule import lint
        from lint.session import Session
        from lint.util import is_example_shared_src

        with tempfile.TemporaryDirectory(prefix="zfr-lint-src-") as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            commons = root / "src" / "commons.py"
            commons.write_text("\n".join(f"x = {i}" for i in range(800)), encoding="utf-8")
            self.assertTrue(is_example_shared_src(root, commons))
            findings = lint([commons], Session(root=root, role="app"))
            # Example commons skipped — only the clean ok for source.long/size.
            self.assertTrue(
                any(f.code == "source.long" and f.severity == "ok" for f in findings)
            )
            self.assertFalse(
                any(f.code == "source.long" and f.severity != "ok" for f in findings)
            )

    def test_template_coverage_skips_commons_and_renames_spec(self) -> None:
        from lint.rules.ZL0079.rule import lint
        from lint.session import Session
        from lint.template import _expected_rel, is_optional_scaffold
        from lint.util import is_example_shared_rel

        self.assertTrue(is_example_shared_rel(Path("src/commons.c")))
        self.assertTrue(is_example_shared_rel(Path("src/commons.h")))
        self.assertTrue(is_example_shared_rel(Path("tests/commons_test.c")))
        self.assertTrue(is_example_shared_rel(Path("tests/test_commons.py")))
        self.assertFalse(is_example_shared_rel(Path("src/app.c")))
        self.assertTrue(is_optional_scaffold("src/Makefile", "clib"))
        self.assertTrue(is_optional_scaffold("src/bulk.h", "clib"))
        self.assertTrue(is_optional_scaffold("src/lib.c", "clib"))
        self.assertTrue(is_optional_scaffold("src/c_pch.h", "clib"))
        self.assertTrue(is_optional_scaffold("packaging/arch/PKGBUILD", "clib"))
        self.assertFalse(is_optional_scaffold("debian/control", "clib"))
        self.assertEqual(
            _expected_rel(Path("packaging/rpm/zephyr.spec"), "myproj").as_posix(),
            "packaging/rpm/myproj.spec",
        )
        self.assertEqual(
            _expected_rel(Path("debian/zephyr.substvars"), "myproj").as_posix(),
            "debian/myproj.substvars",
        )

        with tempfile.TemporaryDirectory(prefix="zfr-tmpl-cov-") as tmp:
            root = Path(tmp)
            (root / "packaging" / "rpm").mkdir(parents=True)
            (root / "packaging" / "rpm" / "demo.spec").write_text("Name: demo\n", encoding="utf-8")
            (root / "debian").mkdir()
            (root / "debian" / "control").write_text(
                "Source: demo\n\nPackage: demo\nDescription: demo\n",
                encoding="utf-8",
            )
            (root / "debian" / "demo.substvars").write_text("misc:Depends=\n", encoding="utf-8")
            (root / "meson.build").write_text("project('demo')\n", encoding="utf-8")
            findings = lint([], Session(root=root, lang="c", role="app"))
            msgs = " ".join(f.message for f in findings if f.code == "template.coverage")
            self.assertNotIn("commons", msgs)
            self.assertNotIn("zephyr.spec", msgs)
            self.assertNotIn("zephyr.substvars", msgs)
            self.assertNotIn("substvars", msgs)
            self.assertNotRegex(msgs, r"packaging/rpm/\S+\.spec")

    def test_clib_optional_scaffold_not_required_gap(self) -> None:
        from lint.rules.ZL0079.rule import lint
        from lint.session import Session

        with tempfile.TemporaryDirectory(prefix="zfr-clib-opt-") as tmp:
            root = Path(tmp)
            # Minimal tree: presence of required debian pieces via empty dirs is
            # still "missing files"; focus on optional src helpers not being
            # labeled required when they appear in the message.
            (root / "meson.build").write_text("project('demo')\n", encoding="utf-8")
            (root / "debian").mkdir()
            (root / "debian" / "control").write_text(
                "Source: demo\n\nPackage: demo\nDescription: demo\n",
                encoding="utf-8",
            )
            findings = lint([], Session(root=root, lang="clib", role="app"))
            msgs = " ".join(f.message for f in findings if f.code == "template.coverage")
            for path in ("src/Makefile", "src/bulk.h", "src/lib.h", "src/c_pch.h", "src/lib.c"):
                if path in msgs:
                    self.assertIn(f"{path} [optional]", msgs)
                    self.assertNotIn(f"{path} [required]", msgs)
            if "packaging/arch/" in msgs or "packaging/arch" in msgs:
                self.assertRegex(msgs, r"packaging/arch/\S+ \[optional\]")
    def test_warns_on_very_long_source(self) -> None:
        from lint.rules.ZL0001.rule import lint
        from lint.session import Session

        with tempfile.TemporaryDirectory(prefix="zfr-lint-long-") as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            long = root / "src" / "big.py"
            long.write_text("\n".join(f"x = {i}" for i in range(1100)), encoding="utf-8")
            findings = lint([long], Session(root=root, role="app"))
            warns = [f for f in findings if f.code == "source.long" and f.severity == "warn"]
            self.assertTrue(warns)
            self.assertIn("big.py", warns[0].file or "")

    def test_medium_source_emits_lint_note(self) -> None:
        from lint.rules.ZL0001.rule import _extract_subdir_fix, lint
        from lint.session import Session

        with tempfile.TemporaryDirectory(prefix="zfr-lint-med-") as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            med = root / "src" / "mid.py"
            med.write_text("\n".join(f"x = {i}" for i in range(650)), encoding="utf-8")
            findings = lint([med], Session(root=root, role="app"))
            notes = [f for f in findings if f.severity == "note" and f.code == "source.long"]
            self.assertEqual(len(notes), 1)
            self.assertIn("mid.py", notes[0].file or "")
            self.assertIn("src/mid/", notes[0].fix or "")
            self.assertIn("package subdirectory", _extract_subdir_fix("src/mid.py"))

    def test_session_reads_and_parses_once(self) -> None:
        from lint.session import Session

        with tempfile.TemporaryDirectory(prefix="zfr-session-cache-") as tmp:
            root = Path(tmp)
            src = root / "src"
            src.mkdir()
            py = src / "a.py"
            py.write_text("x = 1\n", encoding="utf-8")
            reads = {"n": 0}
            orig = Path.read_text

            def counting(self, *args, **kwargs):
                if self == py:
                    reads["n"] += 1
                return orig(self, *args, **kwargs)

            session = Session(root=root, role="app")
            with patch.object(Path, "read_text", counting):
                lines = session.getTextFileLines(py)
                again = session.getTextFileLines("src/a.py")
                tree = session.parseFile(py)
                again_tree = session.parseFile(py)
            self.assertEqual(lines, ["x = 1"])
            self.assertIs(lines, again)
            self.assertEqual(reads["n"], 1)
            self.assertIs(tree, again_tree)
            self.assertEqual(tree.body[0].targets[0].id, "x")

    def test_zfr_package_has_no_source_size_notes(self) -> None:
        from lint import collect_findings

        _name, _lang, _role, findings = collect_findings(ROOT)
        notes = [f for f in findings if f.severity == "note"]
        self.assertEqual(notes, [], "\n".join(f"{f.file}: {f.message}" for f in notes))


class SeverityRemapTests(unittest.TestCase):
    def _findings(self):
        from finding import Finding

        return [
            Finding("note", "a", "n"),
            Finding("warn", "b", "w"),
            Finding("error", "c", "e"),
            Finding("ok", "d", "o"),
        ]

    def test_warning_note_promotes_note(self) -> None:
        from lint.severity import remap_severities

        fs = self._findings()
        remap_severities(fs, as_warning="note")
        self.assertEqual([f.severity for f in fs], ["warn", "warn", "error", "ok"])

    def test_warning_error_demotes_error(self) -> None:
        from lint.severity import remap_severities

        fs = self._findings()
        remap_severities(fs, as_warning="error")
        self.assertEqual([f.severity for f in fs], ["note", "warn", "warn", "ok"])

    def test_warning_warn_noop(self) -> None:
        from lint.severity import remap_severities

        fs = self._findings()
        remap_severities(fs, as_warning="warn")
        self.assertEqual([f.severity for f in fs], ["note", "warn", "error", "ok"])

    def test_error_warn_promotes_warn(self) -> None:
        from lint.severity import remap_severities

        fs = self._findings()
        remap_severities(fs, as_error="warn")
        self.assertEqual([f.severity for f in fs], ["note", "error", "error", "ok"])

    def test_error_note_promotes_note_and_warn(self) -> None:
        from lint.severity import remap_severities

        fs = self._findings()
        remap_severities(fs, as_error="note")
        self.assertEqual([f.severity for f in fs], ["error", "error", "error", "ok"])

    def test_error_wins_over_warning(self) -> None:
        from lint.severity import remap_severities

        fs = self._findings()
        remap_severities(fs, as_warning="note", as_error="note")
        self.assertEqual([f.severity for f in fs], ["error", "error", "error", "ok"])

    def test_cli_parse_levels_and_strict_alias(self) -> None:
        import argparse

        from lint import add_arguments

        p = argparse.ArgumentParser()
        add_arguments(p)
        a = p.parse_args(["-w", "-e"])
        self.assertEqual(a.warning_level, "note")
        self.assertEqual(a.error_level, "warn")
        b = p.parse_args(["--strict"])
        self.assertEqual(b.error_level, "warn")
        c = p.parse_args(["-w=error", "-e=note"])
        self.assertEqual(c.warning_level, "error")
        self.assertEqual(c.error_level, "note")
        # legacy alias
        d = p.parse_args(["-w=info"])
        self.assertEqual(d.warning_level, "note")


if __name__ == "__main__":
    unittest.main()
