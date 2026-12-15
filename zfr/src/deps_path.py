# SPDX-License-Identifier: AGPL-3.0-or-later
"""Make runtime deps importable under venv/conda Pythons.

System ``python3`` sees Debian ``dist-packages``; many build wrappers use a
venv that does not. Prefer a sibling ``mesondoc`` checkout, then locate the
installed ``python3-mesondoc`` package via ``dpkg`` (no hardcoded prefixes).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def _tools_dir(tools_dir: Path | None = None) -> Path:
    return tools_dir if tools_dir is not None else Path(__file__).resolve().parent


def _sibling_mesondoc_src(tools_dir: Path) -> Path | None:
    # zfr/src → zfr → zephyr repo root; sibling checkout lives next to zephyr.
    repo = tools_dir.parent.parent
    sibling = repo.parent / "mesondoc" / "src"
    if (sibling / "mesondoc").is_dir():
        return sibling
    return None


def _dpkg_mesondoc_root() -> Path | None:
    try:
        listing = subprocess.check_output(
            ["dpkg", "-L", "python3-mesondoc"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except (FileNotFoundError, subprocess.CalledProcessError):
        return None
    for line in listing.splitlines():
        if line.endswith("/mesondoc/__init__.py"):
            root = Path(line).resolve().parent.parent
            if root.is_dir():
                return root
            break
    return None


def mesondoc_path_candidates(tools_dir: Path | None = None) -> list[Path]:
    """Return import roots that may contain the ``mesondoc`` package."""
    tools = _tools_dir(tools_dir)
    out: list[Path] = []
    sibling = _sibling_mesondoc_src(tools)
    if sibling is not None:
        out.append(sibling)
    deb = _dpkg_mesondoc_root()
    if deb is not None and deb not in out:
        out.append(deb)
    return out


def ensure_mesondoc_on_path(tools_dir: Path | None = None) -> None:
    """Insert mesondoc import roots into ``sys.path`` if not already importable."""
    try:
        import mesondoc  # noqa: F401

        return
    except ImportError:
        pass
    tools = _tools_dir(tools_dir)
    sibling = _sibling_mesondoc_src(tools)
    if sibling is not None:
        s = str(sibling)
        if s not in sys.path:
            sys.path.insert(0, s)
        try:
            import mesondoc  # noqa: F401

            return
        except ImportError:
            pass
    deb = _dpkg_mesondoc_root()
    if deb is None:
        return
    s = str(deb)
    if s not in sys.path:
        sys.path.append(s)
