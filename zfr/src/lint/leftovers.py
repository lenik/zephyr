# SPDX-License-Identifier: AGPL-3.0-or-later
"""Leftover-token helpers."""

from __future__ import annotations

import re

# Instantiated apps call the zfr CLI for version/dist. The tool name "zfr"
# is never a leftover template token. Legacy lines that still say
# "zephyr version" contain the placeholder word and are exempted here.
_ZEPHYR_CLI_LINE = re.compile(
    r"zephyr\s+version"
    r"|zephyr\s+dist"
    r"|zephyr\s+is expected"
    r"|zephyr\s+on PATH"
    r"|zephyr not found"
    r"|command\s+-v\s+zephyr"
    r"|tools/zephyr"
    r"|`zephyr\s+",
    re.I,
)


def _leftover_line(line: str, token: re.Pattern[str]) -> bool:
    if not token.search(line):
        return False
    return not _ZEPHYR_CLI_LINE.search(line)
