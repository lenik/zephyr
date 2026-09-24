# SPDX-License-Identifier: AGPL-3.0-or-later
"""Ize engine helpers — Autotools/CMake → Meson via 2meson."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from . import Ize


def mesonize(ize: "Ize") -> None:
    """Convert Autotools/CMake to Meson via 2meson (default on)."""
    from ..mesonize import find_2meson, has_foreign_build, run_2meson

    if not ize.do_mesonize:
        if ize.verbose:
            ize.note("skip", "2meson", "--no-mesonize")
        return
    if not has_foreign_build(ize.root):
        if ize.verbose:
            ize.note("skip", "2meson", "no Autotools/CMake sources")
        return
    exe = find_2meson()
    if exe is None:
        raise SystemExit(
            "zfr ize: Autotools/CMake detected but 2meson not found in PATH "
            "(install 2meson or set ZFR_2MESON)"
        )
    # Force overwrite when meson.build already exists alongside configure.ac
    # so a prior partial conversion can be refreshed.
    force = True
    detail = f"via {exe}"
    if ize.dry_run:
        ize.note("convert", "meson.build", f"would run 2meson {detail}")
        code, out = run_2meson(
            ize.root, dry_run=True, force=force, verbose=ize.verbose
        )
        if code != 0:
            raise SystemExit(f"zfr ize: 2meson dry-run failed (exit {code}):\n{out}")
        ize._mesonized = True
        return
    code, out = run_2meson(
        ize.root, dry_run=False, force=force, verbose=ize.verbose
    )
    if code != 0:
        raise SystemExit(f"zfr ize: 2meson failed (exit {code}):\n{out}")
    ize._mesonized = True
    ize.note("convert", "meson.build", f"2meson {detail}")
    if ize.verbose and out.strip():
        for line in out.strip().splitlines()[:20]:
            ize.note("note", "2meson", line.strip())
