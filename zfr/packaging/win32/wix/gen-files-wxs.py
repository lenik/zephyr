#!/usr/bin/python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Generate WiX files.wxs ComponentGroup from a stage directory (heat fallback)."""

from __future__ import annotations

import sys
import uuid
from pathlib import Path


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(f"usage: {argv[0]} <stage_dir> <out.wxs>", file=sys.stderr)
        return 2
    stage, out = Path(argv[1]), Path(argv[2])
    ns = "http://schemas.microsoft.com/wix/2006/wi"
    comps: list[str] = []
    for path in sorted(stage.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(stage).as_posix()
        cid = "c" + uuid.uuid5(uuid.NAMESPACE_URL, rel).hex[:16]
        comps.append(
            f'    <Component Id="{cid}" Directory="INSTALLDIR" Guid="*">\n'
            f'      <File Id="{cid}f" Source="$(var.StageDir)\\{rel.replace("/", "\\")}" KeyPath="yes" />\n'
            f"    </Component>"
        )
    body = "\n".join(comps) or (
        '    <Component Id="Placeholder" Directory="INSTALLDIR" Guid="*">\n'
        "      <CreateFolder />\n"
        "    </Component>"
    )
    out.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        f'<Wix xmlns="{ns}">\n'
        "  <Fragment>\n"
        '    <ComponentGroup Id="AppFiles">\n'
        f"{body}\n"
        "    </ComponentGroup>\n"
        "  </Fragment>\n"
        "</Wix>\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
