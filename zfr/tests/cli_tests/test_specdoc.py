# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for RPM .spec AST (lint.specdoc) and Session.parseFile cache."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from support import add_src_to_path

add_src_to_path()


_SAMPLE = """\
Name:           demo
Version:        %{version}
%{!?version:%global version 0.0.0}
License:        AGPL-3.0-or-later
URL:            https://example.com/demo
Summary:        Demo package
BuildArch:      noarch
Patch0:         fix-typo.patch
Requires:       bash-shlib

%description
A demo.

%prep
%autosetup -n %{name}-%{version} -p1

%build
meson setup build

%files
%{_bindir}/demo
%{_datadir}/locale/*/LC_MESSAGES/demo.mo
"""


class SpecDocTests(unittest.TestCase):
    def test_parses_tags_macros_sections(self) -> None:
        from lint.specdoc import parse

        doc = parse(_SAMPLE, "demo.spec")
        self.assertEqual(doc.tag("Name").value, "demo")
        self.assertEqual(doc.tag("Version").value, "%{version}")
        self.assertEqual(doc.tag("Version").line, 2)
        self.assertEqual(doc.macro("version").value, "0.0.0")
        self.assertEqual(doc.tag("Patch0").value, "fix-typo.patch")
        self.assertTrue(doc.has_autosetup())
        self.assertIn("%{_bindir}/demo", doc.files_lines())
        self.assertEqual(doc.section("files").line, 20)


class SessionSpecCacheTests(unittest.TestCase):
    def test_spec_parsed_once(self) -> None:
        from lint.session import Session
        from lint.specdoc import SpecDoc

        with tempfile.TemporaryDirectory(prefix="zfr-spec-") as tmp:
            root = Path(tmp)
            rpm = root / "packaging" / "rpm"
            rpm.mkdir(parents=True)
            spec = rpm / "demo.spec"
            spec.write_text(_SAMPLE, encoding="utf-8")
            session = Session(root=root)
            reads = {"n": 0}
            orig = Path.read_text

            def counting(self, *args, **kwargs):
                if self == spec:
                    reads["n"] += 1
                return orig(self, *args, **kwargs)

            with patch.object(Path, "read_text", counting):
                a = session.parseFile(spec)
                b = session.parseFile("packaging/rpm/demo.spec")
                session.getTextFile(spec)
            self.assertIsInstance(a, SpecDoc)
            self.assertIs(a, b)
            self.assertEqual(reads["n"], 1)
            self.assertEqual(a.tag("License").value, "AGPL-3.0-or-later")


if __name__ == "__main__":
    unittest.main()
