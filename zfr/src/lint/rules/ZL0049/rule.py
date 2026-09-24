# SPDX-License-Identifier: AGPL-3.0-or-later
"""ZL0049: rpm.files.completion_basename"""

from __future__ import annotations

from pathlib import Path
from typing import Any

ID = "ZL0049"
CODE = 'rpm.files.completion_basename'
PRIORITY = 100.0
DEPENDENCIES: list[str] = []
GLOBS = ['/packaging/rpm/', '/rpmbuild/', '/debian/', '/meson.build']
DEFAULT_SEVERITY = 'error'
IZEABLE = True
IZE_TARGETS = ['ZI0013', 'ZI0020']
TITLE = "RPM completion basename matches Meson"
DETAIL = None


def matches(pathname: str, session: Any = None) -> bool:
    return True


def lint(files: list[Path], session: Any = None) -> list:
    if session is None:
        return []

    del files
    import re
    from finding import Finding
    from i18n import _
    from lint.rpm_ctx import iter_specs, project_name
    from ize.rpm_files import meson_rpm_files

    name = project_name(session)
    expected = meson_rpm_files(session.root, name)
    if not expected:
        return []
    out = []
    for _path, rel, doc in iter_specs(session):
        lines = doc.files_lines()
        files = doc.section("files")
        for ln in lines:
            m = re.search(
                r"%\{_datadir\}/bash-completion/completions/([^\s*]+)\s*$",
                ln,
            )
            if not m:
                continue
            listed = m.group(1)
            for e in expected:
                if "/bash-completion/completions/" not in e:
                    continue
                want = e.rsplit("/", 1)[-1]
                if want == listed + ".sh":
                    line = None
                    if files:
                        for n, text in files.lines:
                            if text.strip() == ln:
                                line = n
                                break
                    out.append(
                        Finding(
                            "error",
                            CODE,
                            _(
                                "%files lists completion {listed!r} but Meson "
                                "installs {want!r} (File not found)"
                            ).format(listed=listed, want=want),
                            rel,
                            line=line or (files.line if files else None),
                            fix=_(
                                "Use the installed basename ({}). Or run `zfr ize`."
                            ).format(want),
                        )
                    )
    return out
