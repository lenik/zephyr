# SPDX-License-Identifier: AGPL-3.0-or-later
"""PyPI / wheel packager (``python -m build`` or ``packaging/pypi`` Makefile)."""

from __future__ import annotations

import shutil
from pathlib import Path

from cmd_run import run_cmd
from fdm import log_line
from .provider import PackagerContext


def find_pypi_artifacts(root: Path) -> list[Path]:
    """Wheels and sdists under packaging/pypi/out or dist/."""
    root = root.resolve()
    hits: list[Path] = []
    for base in (root / "packaging" / "pypi" / "out", root / "dist"):
        if not base.is_dir():
            continue
        hits.extend(sorted(base.glob("*.whl")))
        hits.extend(sorted(base.glob("*.tar.gz")))
    by_name: dict[str, Path] = {}
    for path in hits:
        prev = by_name.get(path.name)
        if prev is None or path.stat().st_mtime >= prev.stat().st_mtime:
            by_name[path.name] = path
    return sorted(by_name.values(), key=lambda p: p.stat().st_mtime)


def has_pypi_packaging(root: Path) -> bool:
    root = Path(root)
    return (root / "packaging" / "pypi" / "Makefile").is_file() or (
        root / "pyproject.toml"
    ).is_file()


class PypiPackager:
    """Build sdist + wheel via packaging/pypi Makefile or ``python -m build``."""

    @property
    def name(self) -> str:
        return "pypi"

    def skip_reason(self, ctx: PackagerContext) -> str | None:
        import subprocess

        if not has_pypi_packaging(ctx.root):
            return "no packaging/pypi or pyproject.toml"
        py = shutil.which("python3") or shutil.which("python")
        if not py:
            return "python3 not found"
        # Prefer system interpreter (venv may shadow ``build``).
        for candidate in ("/usr/bin/python3", py):
            if not Path(candidate).is_file():
                continue
            r = subprocess.run(
                [candidate, "-c", "import build"],
                capture_output=True,
                check=False,
            )
            if r.returncode == 0:
                return None
        return "python3-build (import build) not available"

    def build(self, ctx: PackagerContext) -> bool:
        reason = self.skip_reason(ctx)
        if reason is not None:
            log_line(f"zfr package: skipping pypi ({reason})")
            return False

        makefile = ctx.root / "packaging" / "pypi" / "Makefile"
        log_line("zfr package: building pypi (wheel + sdist)")
        if makefile.is_file():
            run_cmd(
                ["make", "-C", str(makefile.parent), "local"],
                cwd=ctx.root,
                dry_run=ctx.dry_run,
            )
            return True

        out = ctx.root / "packaging" / "pypi" / "out"
        if not ctx.dry_run:
            out.mkdir(parents=True, exist_ok=True)
        py = "/usr/bin/python3" if Path("/usr/bin/python3").is_file() else "python3"
        # ``env -u PYTHONPATH`` avoids zfr's own build.py shadowing pep517 build.
        run_cmd(
            [
                "env",
                "-u",
                "PYTHONPATH",
                "-u",
                "PYTHONHOME",
                py,
                "-m",
                "build",
                "--outdir",
                str(out),
                "--no-isolation",
                str(ctx.root),
            ],
            cwd=ctx.root,
            dry_run=ctx.dry_run,
        )
        return True


def package_pypi(root: Path, *, dry_run: bool = False) -> bool:
    return PypiPackager().build(PackagerContext(root=Path(root), dry_run=dry_run))
