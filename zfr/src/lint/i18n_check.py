# SPDX-License-Identifier: AGPL-3.0-or-later
"""gettext catalog helpers shared by i18n.* rules."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from l10n import linguas_for_level, parse_l10n_level
from .util import _read

_POEDIT_HINT = None  # set lazily via poedit_hint()

# Completion at or below this ratio means "effectively untranslated".
PO_MIN_RATIO = 0.20


def parse_linguas(path: Path, text: str | None = None) -> list[str]:
    """Parse ``LINGUAS`` lines from *text*, or read *path* when *text* is None."""
    if text is None:
        if not path.is_file():
            return []
        text = _read(path)
    out: list[str] = []
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            out.append(line)
    return out


# Back-compat alias
_parse_linguas = parse_linguas


def resolve_l10n_level(l10n_level: str) -> str:
    try:
        return parse_l10n_level(l10n_level)
    except (argparse.ArgumentTypeError, ValueError, TypeError):
        return "L1"


def required_locales(l10n_level: str) -> list[str]:
    level = resolve_l10n_level(l10n_level)
    if level == "L0":
        return []
    return list(linguas_for_level(level))


def poedit_hint() -> str:
    global _POEDIT_HINT
    if _POEDIT_HINT is None:
        from i18n import _

        _POEDIT_HINT = _(
            "Prefer `poedit` for catalog updates (no custom patch scripts). "
            "Translate new msgids yourself, then batch-apply:\n"
            "  poedit -l ab,de,fg <<EOT\n"
            "  <msgid>\\t<ab>\\t<de>\\t<fg>\n"
            "  ...\n"
            "  EOT\n"
            "For whole-document README/man (adoc), `googletranslator` with "
            "http-proxy http://localhost:8118 can help; do not use it for gettext."
        )
    return _POEDIT_HINT


def linguas_set(session: Any) -> set[str]:
    """Locales listed in ``po/LINGUAS`` (empty if missing/empty)."""
    linguas_path = session.root / "po" / "LINGUAS"
    if not linguas_path.is_file():
        return set()
    return set(parse_linguas(linguas_path, text=session.getTextFile(linguas_path)))


@dataclass
class PoCatalogScan:
    """Aggregated per-catalog stats for wrap / quality / placeholder rules."""

    wrapped: list[str] = field(default_factory=list)
    low_completion: list[str] = field(default_factory=list)
    placeholder_locales: list[str] = field(default_factory=list)
    ok_stats: list[str] = field(default_factory=list)
    keep_english_count: int = 0
    has_po_files: bool = False


def scan_po_catalogs(po: Path) -> PoCatalogScan:
    """Scan ``*.po`` under *po*; returns data (not Findings)."""
    from i18n import _
    from translate.po_format import po_has_line_wrapping, read_po_text
    from translate.po_files import (
        catalog_completion_ratio,
        catalog_translation_stats,
        intentional_keep_english_msgids,
        is_english_locale,
    )

    result = PoCatalogScan(has_po_files=bool(list(po.glob("*.po"))))
    keep_english = intentional_keep_english_msgids(po)
    result.keep_english_count = len(keep_english) if keep_english else 0
    ke: set[str] | None = keep_english if keep_english else None

    for po_file in sorted(po.glob("*.po")):
        try:
            body = read_po_text(po_file)
        except OSError:
            continue
        if po_has_line_wrapping(body):
            result.wrapped.append(po_file.name)
        loc = po_file.stem
        eng = is_english_locale(loc)
        ratio = catalog_completion_ratio(body, english_locale=eng, keep_english=ke)
        translated, total, copies, empty = catalog_translation_stats(
            body, english_locale=eng, keep_english=ke
        )
        if total <= 0:
            continue
        pct = int(round(ratio * 100))
        label = f"{po_file.name} ({pct}% {translated}/{total}"
        if copies and not eng:
            label += f", {copies} omitted"
        if empty:
            label += f", {empty} empty"
        label += ")"
        if not eng and (copies or empty):
            bits: list[str] = []
            if empty:
                bits.append(_("%d empty") % empty)
            if copies:
                bits.append(_("%d omitted msgid-copy") % copies)
            result.placeholder_locales.append(
                f"{po_file.name} ({', '.join(bits)}; {pct}% done)"
            )
        if not eng and ratio <= PO_MIN_RATIO:
            result.low_completion.append(label)
        else:
            result.ok_stats.append(label)
    return result


def cached_po_catalog_scan(session: Any) -> PoCatalogScan | None:
    """Session-cached ``scan_po_catalogs`` when ``po/`` exists and LINGUAS is non-empty."""
    po = session.root / "po"
    if not po.is_dir():
        return None
    if not linguas_set(session):
        return None
    cache = session.options
    key = "_i18n_po_catalog_scan"
    if key not in cache:
        cache[key] = scan_po_catalogs(po)
    return cache[key]
