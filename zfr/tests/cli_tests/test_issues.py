# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for ``zfr issues`` query and ``zfr report`` (SQLite store)."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from support import add_src_to_path, run_zephyr

add_src_to_path()


def _project(tmp: str) -> Path:
    root = Path(tmp)
    (root / "debian").mkdir()
    (root / "debian" / "control").write_text(
        "Source: demo\nPackage: demo\n",
        encoding="utf-8",
    )
    return root


def subprocess_git_init(root: Path) -> None:
    subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)
    subprocess.run(
        ["git", "remote", "add", "origin", "git@github.com:lenik/zephyr.git"],
        cwd=root,
        check=True,
        capture_output=True,
    )


def _write_fake_gh(bindir: Path) -> None:
    script = bindir / "gh"
    script.write_text(
        """#!/bin/sh
if [ "$1" = api ]; then
  echo contributor
  exit 0
fi
if [ "$1" = issue ] && [ "$2" = list ]; then
  echo '[{"number":4,"title":"from github","body":"synced","state":"OPEN","labels":[{"name":"bug"}],"createdAt":"2026-12-01T00:00:00Z","updatedAt":"2026-12-01T00:00:00Z","closedAt":null,"comments":[]}]'
  exit 0
fi
if [ "$1" = issue ] && [ "$2" = create ]; then
  echo 'https://github.com/lenik/zephyr/issues/9'
  exit 0
fi
if [ "$1" = issue ] && [ "$2" = view ]; then
  echo '{"number":9,"title":"tool bug","body":"steps","state":"OPEN","labels":[],"createdAt":"2026-12-01T00:00:00Z","updatedAt":"2026-12-01T00:00:00Z","closedAt":null,"comments":[],"url":"https://github.com/lenik/zephyr/issues/9"}'
  exit 0
fi
if [ "$1" = issue ] && [ "$2" = close ]; then
  exit 0
fi
if [ "$1" = issue ] && [ "$2" = comment ]; then
  exit 0
fi
echo "unexpected gh $*" >&2
exit 1
""",
        encoding="utf-8",
    )
    script.chmod(script.stat().st_mode | stat.S_IEXEC)


def _local_report(root: Path, title: str, body: str) -> None:
    run_zephyr(
        "issues",
        "report",
        "-C",
        str(root),
        "-t",
        title,
        "-b",
        body,
        "-q",
    )


class ReorderArgsTests(unittest.TestCase):
    def test_flags_move_ahead_of_words(self) -> None:
        from issues import reorder_cli_args

        got = reorder_cli_args(
            ["issues", "report", "-b", "body", "from", "issues"],
            cmd="issues",
        )
        self.assertEqual(
            got,
            ["issues", "-b", "body", "report", "from", "issues"],
        )
        got_repo = reorder_cli_args(
            ["issues", "-r", "zephyr", "report", "ci", "broke"],
            cmd="issues",
        )
        self.assertEqual(
            got_repo,
            ["issues", "-r", "zephyr", "report", "ci", "broke"],
        )
        got_global = reorder_cli_args(
            ["--no-chat", "issues", "--json", "-q"],
            cmd="issues",
        )
        self.assertEqual(got_global, ["--no-chat", "issues", "--json", "-q"])


class FormatTests(unittest.TestCase):
    def test_tsv_when_not_tty(self) -> None:
        from issues import format_issue_list

        text = format_issue_list(
            [
                {
                    "number": 7,
                    "title": "lint crash",
                    "state": "open",
                    "labels": ["bug"],
                }
            ],
            json_out=False,
            tty=False,
        )
        self.assertIn("7\topen\tlint crash\tbug", text)

    def test_json_list(self) -> None:
        from issues import format_issue_list

        text = format_issue_list(
            [{"number": 7, "title": "lint crash", "state": "open", "labels": []}],
            json_out=True,
            tty=False,
        )
        data = json.loads(text)
        self.assertEqual(data[0]["number"], 7)

    def test_view_includes_body_and_comments(self) -> None:
        from issues import format_issue_view

        text = format_issue_view(
            {
                "number": 7,
                "title": "lint crash",
                "state": "open",
                "labels": ["bug"],
                "body": "steps to reproduce",
                "comments": [
                    {
                        "author": "bot",
                        "created_at": "2026-12-01T00:00:00Z",
                        "body": "confirmed",
                    }
                ],
            },
            json_out=False,
        )
        self.assertIn("#7 lint crash", text)
        self.assertIn("steps to reproduce", text)
        self.assertIn("confirmed", text)


class QueryDispatchTests(unittest.TestCase):
    def test_help(self) -> None:
        proc = run_zephyr("issues", "-h")
        self.assertIn("issues.sqlite", proc.stdout)
        self.assertIn("--json", proc.stdout)
        self.assertIn("--repo", proc.stdout)
        report = run_zephyr("report", "-h")
        self.assertIn("zephyr", report.stdout)
        self.assertIn("issues", report.stdout)

    def test_report_list_view_close_pending(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _project(tmp)
            created = run_zephyr(
                "issues",
                "report",
                "-C",
                str(root),
                "-t",
                "demo title",
                "-b",
                "demo body",
                "--json",
                "-q",
            )
            data = json.loads(created.stdout)
            self.assertEqual(data["title"], "demo title")
            self.assertEqual(data["body"], "demo body")
            self.assertEqual(data["state"], "open")
            num = str(data["number"])
            db = root / ".config" / "zfr" / "issues.sqlite"
            self.assertTrue(db.is_file())

            listed = run_zephyr(
                "issues",
                "-C",
                str(root),
                "--json",
                "-q",
            )
            items = json.loads(listed.stdout)
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]["title"], "demo title")

            viewed = run_zephyr("issues", "-C", str(root), num, "-q")
            self.assertIn("demo title", viewed.stdout)
            self.assertIn("demo body", viewed.stdout)

            pending = run_zephyr(
                "issues",
                "pending",
                "-C",
                str(root),
                "--json",
                "-q",
                check=False,
            )
            self.assertEqual(pending.returncode, 1)
            self.assertEqual(json.loads(pending.stdout)[0]["number"], data["number"])

            closed = run_zephyr(
                "issues",
                "close",
                num,
                "-C",
                str(root),
                "-q",
            )
            self.assertIn(f"closed #{num}", closed.stdout)

            pending_ok = run_zephyr(
                "issues",
                "pending",
                "-C",
                str(root),
                "--json",
                "-q",
            )
            self.assertEqual(pending_ok.returncode, 0)
            self.assertEqual(json.loads(pending_ok.stdout), [])

    def test_report_dry_run_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _project(tmp)
            proc = run_zephyr(
                "issues",
                "report",
                "-C",
                str(root),
                "-t",
                "demo title",
                "-b",
                "demo body",
                "-n",
                "--json",
                "-q",
            )
            data = json.loads(proc.stdout)
            self.assertTrue(data["dry_run"])
            self.assertEqual(data["title"], "demo title")
            self.assertEqual(data["body"], "demo body")
            self.assertTrue(str(data["db"]).endswith("issues.sqlite"))
            self.assertFalse((root / ".config" / "zfr" / "issues.sqlite").exists())

    def test_issues_report_is_same_dry_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _project(tmp)
            proc = run_zephyr(
                "issues",
                "report",
                "-C",
                str(root),
                "from",
                "issues",
                "-b",
                "body",
                "-n",
                "--json",
            )
            data = json.loads(proc.stdout)
            self.assertEqual(data["title"], "from issues")

    def test_search_words(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _project(tmp)
            _local_report(root, "lint crash", "boom")
            _local_report(root, "docs typo", "readme")
            found = run_zephyr(
                "issues",
                "-C",
                str(root),
                "crash",
                "--json",
                "-q",
            )
            items = json.loads(found.stdout)
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]["title"], "lint crash")

    def test_report_requires_title(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _project(tmp)
            proc = run_zephyr("report", "-C", str(root), "-n", check=False)
            self.assertEqual(proc.returncode, 2)

    def test_prefix_is_unique(self) -> None:
        proc = run_zephyr("issu", "-h")
        self.assertIn("issues.sqlite", proc.stdout)

    def test_release_gate_blocks_open_issues(self) -> None:
        from release.prereqs import check_local_issues
        from issues_store import create_issue, issues_db_path

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "src" / "zfr").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
            (root / "src" / "lib.py").write_text("# stub\n", encoding="utf-8")
            (root / "debian").mkdir()
            (root / "debian" / "control").write_text(
                "Source: zephyr\n",
                encoding="utf-8",
            )
            create_issue(issues_db_path(root), title="block release", body="")
            with self.assertRaises(SystemExit):
                check_local_issues(root)

    def test_release_gate_fresh_process_without_nested_zfr(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _project(tmp)
            (root / ".cursor" / "rules").mkdir(parents=True)
            (root / ".cursor" / "rules" / "version.mdc").write_text(
                "# Version\n", encoding="utf-8"
            )
            src = Path(__file__).resolve().parents[2] / "src"
            code = (
                "import sys\n"
                "from pathlib import Path\n"
                "sys.path.insert(0, sys.argv[1])\n"
                "from release.prereqs import check_local_issues\n"
                "from issues_store import create_issue, issues_db_path\n"
                "root = Path(sys.argv[2])\n"
                "check_local_issues(root)\n"
                "create_issue(issues_db_path(root), title='block release', body='')\n"
                "try:\n"
                "    check_local_issues(root)\n"
                "except SystemExit:\n"
                "    sys.exit(0)\n"
                "sys.exit(3)\n"
            )
            proc = subprocess.run(
                [sys.executable, "-c", code, str(src), str(root)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("open local issues remain", proc.stdout + proc.stderr)

    def test_release_gate_skips_unrelated_project(self) -> None:
        from release.prereqs import check_local_issues
        from issues_store import create_issue, issues_db_path

        with tempfile.TemporaryDirectory() as tmp:
            root = _project(tmp)
            create_issue(issues_db_path(root), title="stay open", body="")
            check_local_issues(root)

    def test_release_gate_blocks_template_project(self) -> None:
        from release.prereqs import check_local_issues
        from issues_store import create_issue, issues_db_path

        with tempfile.TemporaryDirectory() as tmp:
            root = _project(tmp)
            (root / ".github" / "workflows").mkdir(parents=True)
            (root / ".github" / "workflows" / "release-packages.yml").write_text(
                "name: release-packages\n",
                encoding="utf-8",
            )
            (root / "scripts" / "ci").mkdir(parents=True)
            (root / "scripts" / "ci" / "build-deb.sh").write_text(
                "#!/bin/sh\n",
                encoding="utf-8",
            )
            create_issue(issues_db_path(root), title="block release", body="")
            with self.assertRaises(SystemExit):
                check_local_issues(root)

    def test_list_does_not_merge_github(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _project(tmp)
            subprocess_git_init(root)
            bindir = Path(tmp) / "bin"
            bindir.mkdir()
            _write_fake_gh(bindir)
            env = {
                "PATH": str(bindir) + os.pathsep + os.environ.get("PATH", ""),
                "ZFR_ISSUES_NO_SYNC": "0",
                "ZFR_GITHUB_LOGIN": "lenik",
            }
            listed = run_zephyr(
                "issues",
                "-C",
                str(root),
                "--json",
                "-q",
                env=env,
            )
            items = json.loads(listed.stdout)
            self.assertEqual(items, [])

    def test_pull_upserts_sqlite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _project(tmp)
            subprocess_git_init(root)
            bindir = Path(tmp) / "bin"
            bindir.mkdir()
            _write_fake_gh(bindir)
            env = {
                "PATH": str(bindir) + os.pathsep + os.environ.get("PATH", ""),
                "ZFR_ISSUES_NO_SYNC": "0",
                "ZFR_GITHUB_LOGIN": "lenik",
            }
            pulled = run_zephyr(
                "issues",
                "pull",
                "-C",
                str(root),
                "--json",
                "-q",
                env=env,
            )
            self.assertEqual(json.loads(pulled.stdout)["pulled"], 1)
            listed = run_zephyr(
                "issues",
                "-C",
                str(root),
                "--json",
                "-q",
                env=env,
            )
            items = json.loads(listed.stdout)
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]["title"], "from github")
            self.assertEqual(items[0]["github_number"], 4)

    def test_repo_lists_github_without_sqlite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _project(tmp)
            subprocess_git_init(root)
            bindir = Path(tmp) / "bin"
            bindir.mkdir()
            _write_fake_gh(bindir)
            env = {
                "PATH": str(bindir) + os.pathsep + os.environ.get("PATH", ""),
                "ZFR_ZEPHYR_GITHUB": "lenik/zephyr",
                "ZFR_GITHUB_LOGIN": "lenik",
            }
            listed = run_zephyr(
                "issues",
                "-C",
                str(root),
                "-r",
                "zephyr",
                "--json",
                "-q",
                env=env,
            )
            items = json.loads(listed.stdout)
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]["title"], "from github")
            self.assertFalse((root / ".config" / "zfr" / "issues.sqlite").exists())

    def test_report_goes_to_zephyr_github(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _project(tmp)
            home = Path(tmp) / "home"
            home.mkdir()
            bindir = Path(tmp) / "bin"
            bindir.mkdir()
            _write_fake_gh(bindir)
            env = {
                "HOME": str(home),
                "PATH": str(bindir) + os.pathsep + os.environ.get("PATH", ""),
                "ZFR_ISSUES_NO_SYNC": "0",
                "ZFR_ZEPHYR_OWNER": "0",
                "ZFR_ZEPHYR_SOURCE": str(Path(tmp) / "missing-zephyr"),
                "ZFR_ZEPHYR_GITHUB": "lenik/zephyr",
                "ZFR_GITHUB_LOGIN": "contributor",
            }
            proc = run_zephyr(
                "report",
                "-C",
                str(root),
                "-t",
                "tool bug",
                "-b",
                "steps",
                "--json",
                "-q",
                env=env,
            )
            data = json.loads(proc.stdout)
            self.assertEqual(data["github_number"], 9)
            self.assertIn("github.com/lenik/zephyr/issues/9", data["url"])
            self.assertFalse((root / ".config" / "zfr" / "issues.sqlite").exists())

    def test_publish_gate_blocks_open_github_issues(self) -> None:
        from release.prereqs import check_github_issues

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "src" / "zfr").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
            (root / "src" / "lib.py").write_text("# stub\n", encoding="utf-8")
            (root / "debian").mkdir()
            (root / "debian" / "control").write_text(
                "Source: zephyr\nHomepage: https://github.com/lenik/zephyr\n",
                encoding="utf-8",
            )
            subprocess_git_init(root)
            bindir = Path(tmp) / "bin"
            bindir.mkdir()
            _write_fake_gh(bindir)
            old_path = os.environ.get("PATH", "")
            old_sync = os.environ.get("ZFR_ISSUES_NO_SYNC")
            os.environ["PATH"] = str(bindir) + os.pathsep + old_path
            os.environ["ZFR_ISSUES_NO_SYNC"] = "0"
            try:
                with self.assertRaises(SystemExit):
                    check_github_issues(root)
            finally:
                os.environ["PATH"] = old_path
                if old_sync is None:
                    os.environ.pop("ZFR_ISSUES_NO_SYNC", None)
                else:
                    os.environ["ZFR_ISSUES_NO_SYNC"] = old_sync


if __name__ == "__main__":
    unittest.main()
