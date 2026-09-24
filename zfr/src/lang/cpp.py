# SPDX-License-Identifier: AGPL-3.0-or-later
"""C++ template language."""
from __future__ import annotations

import re
from pathlib import Path

from i18n import _
from ._puff_helpers import merge_puff, puff_dir_if_exists, puff_generic, puff_paths
from ._spec import LangSpec, WireSpec

NAME = "cpp"


def _puff(tmpl: Path, stem: str, pascal: str) -> list[Path]:
    return merge_puff(puff_paths(tmpl, stem, "src/{stem}.cpp", "tests/{stem}_test.cpp", "{stem}.bash", "man/{stem}.adoc"))


SPEC = LangSpec(
    name=NAME,
    ext_weights={".cpp": 3.0, ".cc": 3.0, ".cxx": 3.0, ".hpp": 2.0, ".hh": 2.0, ".hxx": 2.0, ".h": 0.35},
    wire=WireSpec(kind="c", app_ext="cpp", test_ext="cpp"),
    puff_fn=_puff,
)
