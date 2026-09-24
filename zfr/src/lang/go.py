# SPDX-License-Identifier: AGPL-3.0-or-later
"""Go template language."""
from __future__ import annotations

import re
from pathlib import Path

from i18n import _
from ._puff_helpers import merge_puff, puff_dir_if_exists, puff_generic, puff_paths
from ._spec import LangSpec, WireSpec

NAME = "go"


def _puff(tmpl: Path, stem: str, pascal: str) -> list[Path]:
    return merge_puff(puff_dir_if_exists(tmpl, f"cmd/{stem}"), puff_paths(tmpl, stem, "{stem}.bash", "man/{stem}.adoc", "po/{stem}.pot"))


SPEC = LangSpec(
    name=NAME,
    ext_weights={".go": 4.0},
    name_weights={"go.mod": 30.0, "go.sum": 8.0},
    depends=((re.compile(r"\bgolang(?:-go)?\b", re.I), 12.0),),
    wire=WireSpec(kind="go"),
    puff_fn=_puff,
)
