# SPDX-License-Identifier: AGPL-3.0-or-later
"""``zfr report`` — shortcut for ``zfr issues --repo zephyr report``."""

from __future__ import annotations

import argparse

from cli import register_command
from issues import (
    REPORT_DESCRIPTION,
    REPORT_HELP,
    add_report_arguments,
    run_report,
)

NAME = "report"
HELP = REPORT_HELP
DESCRIPTION = REPORT_DESCRIPTION


def add_arguments(p: argparse.ArgumentParser) -> None:
    add_report_arguments(p)


def run(args: argparse.Namespace) -> int:
    if not getattr(args, "repo", None):
        args.repo = "zephyr"
    return run_report(args)


def register(sub: argparse._SubParsersAction) -> None:
    register_command(
        sub,
        NAME,
        help=HELP,
        description=DESCRIPTION,
        add_arguments=add_arguments,
        run=run,
    )
