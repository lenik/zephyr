# SPDX-License-Identifier: AGPL-3.0-or-later
"""C template language."""
from __future__ import annotations

import re
from pathlib import Path

from i18n import _
from ._puff_helpers import merge_puff, puff_dir_if_exists, puff_generic, puff_paths
from ._spec import LangSpec, WireSpec

NAME = "c"


def _puff(tmpl: Path, stem: str, pascal: str) -> list[Path]:
    return merge_puff(puff_paths(tmpl, stem, "src/{stem}.c", "tests/{stem}_test.c", "{stem}.bash", "man/{stem}.adoc"))


SPEC = LangSpec(
    name=NAME,
    ext_weights={".c": 2.0},
    wire=WireSpec(kind="c", app_ext="c", test_ext="c"),
    puff_fn=_puff,
)
