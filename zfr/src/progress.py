# SPDX-License-Identifier: AGPL-3.0-or-later
"""Single-line stderr progress for interactive CLIs."""

from __future__ import annotations

import sys
from dataclasses import dataclass

from csr import term_columns


def want_progress(*, quiet: bool = False, stream=None) -> bool:
    """True when a live progress line should be shown.

    Off under ``-q``, and when *stream* (default stderr) is not a TTY.
    """
    if quiet:
        return False
    if stream is None:
        stream = sys.stderr
    try:
        return bool(stream.isatty())
    except Exception:
        return False


@dataclass
class Progress:
    """``\\r`` status line on stderr; no-op when disabled."""

    enabled: bool = False
    prefix: str = ""
    _width: int = 0

    def update(self, current: int, total: int, detail: str = "") -> None:
        if not self.enabled:
            return
        cols = term_columns()
        if total > 0:
            frac = max(0.0, min(1.0, current / total))
            bar_w = min(20, max(8, cols // 5))
            filled = int(round(frac * bar_w))
            bar = "=" * filled + ">" * (1 if filled < bar_w else 0)
            bar = bar[:bar_w].ljust(bar_w, " ")
            pct = f"{int(round(frac * 100)):3d}%"
            head = f"[{bar}] {pct} {current}/{total}"
        else:
            head = "…"
        parts = [p for p in (self.prefix, head, detail) if p]
        line = " ".join(parts)
        max_len = max(8, cols - 1)
        if len(line) > max_len:
            line = line[: max_len - 1] + "…"
        pad = max(0, self._width - len(line))
        sys.stderr.write("\r" + line + (" " * pad))
        sys.stderr.flush()
        self._width = len(line)

    def finish(self) -> None:
        if not self.enabled or self._width <= 0:
            return
        sys.stderr.write("\r" + (" " * self._width) + "\r")
        sys.stderr.flush()
        self._width = 0
