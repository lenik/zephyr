# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for ``zfr ci`` GitHub Actions fetch, classify, and release gate."""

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
        "Source: demo\nPackage: demo\nHomepage: https://github.com/lenik/demo\n",
        encoding="utf-8",
    )
    (root / ".github" / "workflows").mkdir(parents=True)
    (root / ".github" / "workflows" / "release-packages.yml").write_text(
        "name: release-packages\n",
        encoding="utf-8",
    )
    (root / "scripts" / "ci").mkdir(parents=True)
    (root / "scripts" / "ci" / "build-deb.sh").write_text(
        "#!/bin/sh\necho deb\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)
    subprocess.run(
        ["git", "remote", "add", "origin", "git@github.com:lenik/demo.git"],
        cwd=root,
        check=True,
        capture_output=True,
    )
    return root


def _write_fake_gh(bindir: Path, *, fail_common: bool, fail_local: bool = False) -> None:
    if fail_common:
        conclusion = "failure"
        log = (
            "Build Debian packages\tRun scripts/ci/build-deb.sh\t"
            "error: scripts/ci/build-deb.sh: docker failed\n"
        )
        step = "Run scripts/ci/build-deb.sh"
    elif fail_local:
        conclusion = "failure"
        log = "Compile\tmeson compile\terror: src/demo.c:12: undefined reference\n"
        step = "meson compile"
    else:
        conclusion = "success"
        log = ""
        step = "Run scripts/ci/build-deb.sh"
    script = bindir / "gh"
    script.write_text(
        f"""#!/bin/sh
if [ "$1" = api ]; then
  echo contributor
  exit 0
fi
if [ "$1" = run ] && [ "$2" = list ]; then
  echo '[{{"databaseId":42,"conclusion":"{conclusion}","status":"completed","workflowName":"release-packages","url":"https://github.com/lenik/demo/actions/runs/42","headBranch":"main","displayTitle":"v0.0.1","createdAt":"2026-12-01T00:00:00Z","updatedAt":"2026-12-01T00:00:00Z","event":"release","name":"release-packages"}}]'
  exit 0
fi
if [ "$1" = run ] && [ "$2" = view ]; then
  case " $* " in
    *" --json "*)
      echo '{{"jobs":[{{"name":"deb","conclusion":"{conclusion}","steps":[{{"name":"{step}","conclusion":"{conclusion}"}}]}}],"conclusion":"{conclusion}","status":"completed","url":"https://github.com/lenik/demo/actions/runs/42","workflowName":"release-packages","displayTitle":"v0.0.1","event":"release","headBranch":"main"}}'
      exit 0
      ;;
    *" --log-failed "*|*" --log "*)
      printf '%s\\n' '{log}'
      exit 0
      ;;
  esac
fi
if [ "$1" = issue ] && [ "$2" = create ]; then
  echo 'https://github.com/lenik/zephyr/issues/11'
  exit 0
fi
if [ "$1" = issue ] && [ "$2" = view ]; then
  echo '{{"number":11,"title":"CI common scripts failed","body":"ci","state":"OPEN","labels":[],"createdAt":"2026-12-01T00:00:00Z","updatedAt":"2026-12-01T00:00:00Z","closedAt":null,"comments":[],"url":"https://github.com/lenik/zephyr/issues/11"}}'
  exit 0
fi
echo "unexpected gh $*" >&2
exit 1
""",
        encoding="utf-8",
    )
    script.chmod(script.stat().st_mode | stat.S_IEXEC)


def _env(bindir: Path, extra: dict[str, str] | None = None) -> dict[str, str]:
    env = {
        "PATH": str(bindir) + os.pathsep + os.environ.get("PATH", ""),
        "ZFR_CI_NO_FETCH": "0",
        "ZFR_CI_LOCAL_OK": "1",
        "ZFR_ISSUES_NO_SYNC": "0",
        "ZFR_ZEPHYR_SOURCE": str(bindir / "missing-zephyr"),
        "ZFR_ZEPHYR_OWNER": "0",
        "ZFR_ZEPHYR_GITHUB": "lenik/zephyr",
        "ZFR_GITHUB_LOGIN": "contributor",
        "HOME": str(bindir / "home"),
    }
    if extra:
        env.update(extra)
    Path(env["HOME"]).mkdir(exist_ok=True)
    return env


class CiCommandTests(unittest.TestCase):
    def test_help_mentions_store(self) -> None:
        proc = run_zephyr("ci", "-h")
        self.assertIn(".config/zfr/ci", proc.stdout)
        self.assertIn("pending", proc.stdout)

    def test_fetch_stores_failed_log(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _project(tmp)
            bindir = Path(tmp) / "bin"
            bindir.mkdir()
            _write_fake_gh(bindir, fail_common=True)
            proc = run_zephyr(
                "ci",
                "fetch",
                "-C",
                str(root),
                "--json",
                "-q",
                env=_env(bindir),
            )
            data = json.loads(proc.stdout)
            self.assertEqual(data["repo"], "lenik/demo")
            self.assertEqual(data["failures"][0]["run_id"], 42)
            log = root / ".config" / "zfr" / "ci" / "runs" / "42" / "failed.log"
            self.assertTrue(log.is_file())
            self.assertIn("scripts/ci/build-deb.sh", log.read_text(encoding="utf-8"))
            errors = run_zephyr(
                "ci",
                "errors",
                "-C",
                str(root),
                "-q",
                "--no-fetch",
                env=_env(bindir),
            )
            self.assertIn("scripts/ci/build-deb.sh", errors.stdout)

    def test_common_ci_reports_when_local_ok(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _project(tmp)
            bindir = Path(tmp) / "bin"
            bindir.mkdir()
            _write_fake_gh(bindir, fail_common=True)
            proc = run_zephyr(
                "ci",
                "check",
                "-C",
                str(root),
                "--json",
                "-q",
                env=_env(bindir),
            )
            data = json.loads(proc.stdout)
            self.assertTrue(data["failures"][0]["common_ci"])
            self.assertTrue(data["failures"][0]["reported"])
            pending = run_zephyr(
                "ci",
                "pending",
                "-C",
                str(root),
                "--json",
                "-q",
                "--no-fetch",
                env=_env(bindir),
            )
            self.assertEqual(pending.returncode, 0)
            self.assertEqual(json.loads(pending.stdout), [])

    def test_project_failure_stays_pending_until_close(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _project(tmp)
            bindir = Path(tmp) / "bin"
            bindir.mkdir()
            _write_fake_gh(bindir, fail_common=False, fail_local=True)
            check = run_zephyr(
                "ci",
                "check",
                "-C",
                str(root),
                "--json",
                "-q",
                env=_env(bindir),
                check=False,
            )
            self.assertEqual(check.returncode, 1)
            data = json.loads(check.stdout)
            self.assertFalse(data["failures"][0]["common_ci"])
            self.assertFalse(data["failures"][0]["reported"])
            pending = run_zephyr(
                "ci",
                "pending",
                "-C",
                str(root),
                "-q",
                "--no-fetch",
                env=_env(bindir),
                check=False,
            )
            self.assertEqual(pending.returncode, 1)
            closed = run_zephyr(
                "ci",
                "close",
                "42",
                "-C",
                str(root),
                "-q",
                env=_env(bindir),
            )
            self.assertIn("42", closed.stdout)
            pending_ok = run_zephyr(
                "ci",
                "pending",
                "-C",
                str(root),
                "--json",
                "-q",
                "--no-fetch",
                env=_env(bindir),
            )
            self.assertEqual(json.loads(pending_ok.stdout), [])

    def test_common_ci_does_not_report_when_local_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _project(tmp)
            bindir = Path(tmp) / "bin"
            bindir.mkdir()
            _write_fake_gh(bindir, fail_common=True)
            env = _env(bindir, {"ZFR_CI_LOCAL_OK": "0"})
            check = run_zephyr(
                "ci",
                "check",
                "-C",
                str(root),
                "--json",
                "-q",
                env=env,
                check=False,
            )
            self.assertEqual(check.returncode, 1)
            data = json.loads(check.stdout)
            self.assertTrue(data["failures"][0]["common_ci"])
            self.assertFalse(data["failures"][0]["reported"])
            self.assertFalse(data["failures"][0]["local_ok"])

    def test_success_run_has_no_pending(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _project(tmp)
            bindir = Path(tmp) / "bin"
            bindir.mkdir()
            _write_fake_gh(bindir, fail_common=False)
            proc = run_zephyr(
                "ci",
                "pending",
                "-C",
                str(root),
                "--json",
                "-q",
                env=_env(bindir),
            )
            self.assertEqual(json.loads(proc.stdout), [])

    def test_release_gate_blocks_unhandled_ci(self) -> None:
        from release.prereqs import check_previous_ci_errors
        from ci_store import save_status

        with tempfile.TemporaryDirectory() as tmp:
            root = _project(tmp)
            save_status(
                root,
                {
                    "fetched_at": "2026-12-01T00:00:00+00:00",
                    "repo": "lenik/demo",
                    "runs": [
                        {
                            "databaseId": 7,
                            "status": "completed",
                            "conclusion": "failure",
                        }
                    ],
                    "failures": [
                        {
                            "run_id": 7,
                            "conclusion": "failure",
                            "workflow": "demo",
                            "common_ci": False,
                            "reported": False,
                            "handled": False,
                        }
                    ],
                },
            )
            with self.assertRaises(SystemExit):
                check_previous_ci_errors(root, need_gh=False)

    def test_release_gate_skips_tree_without_ci(self) -> None:
        from release.prereqs import check_previous_ci_errors

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "debian").mkdir()
            (root / "debian" / "control").write_text(
                "Source: demo\n",
                encoding="utf-8",
            )
            check_previous_ci_errors(root, need_gh=False)


if __name__ == "__main__":
    unittest.main()
