# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for lint browse helpers (fdm HTML, ize map)."""

from __future__ import annotations

import unittest

from support import add_src_to_path

add_src_to_path()


class FdmHtmlTests(unittest.TestCase):
    def test_ordered_channels(self) -> None:
        from fdm import encode_run
        from lint.fdm_html import fdm_to_html

        data = encode_run(1, "out1\n") + encode_run(2, "err1\n") + encode_run(1, "out2\n")
        html = fdm_to_html(data)
        self.assertIn("fdm-out", html)
        self.assertIn("fdm-err", html)
        self.assertIn("out1", html)
        self.assertIn("err1", html)
        # order preserved
        self.assertLess(html.index("out1"), html.index("err1"))
        self.assertLess(html.index("err1"), html.index("out2"))


class IzeMapTests(unittest.TestCase):
    def test_rpm_maps(self) -> None:
        from lint.ize_map import ize_command_for_lint, ize_targets_for_lint

        self.assertIn("ize.rpm", ize_targets_for_lint("rpm.missing"))
        cmd = ize_command_for_lint("rpm.missing")
        self.assertIsNotNone(cmd)
        assert cmd is not None
        self.assertIn("--only", cmd)
        self.assertIsNone(ize_command_for_lint("source.long"))

    def test_posync_maps(self) -> None:
        from lint.ize_map import ize_targets_for_lint

        self.assertEqual(ize_targets_for_lint("layout.posync"), ["ize.posync"])


class IzeOnlyTests(unittest.TestCase):
    def test_is_selected(self) -> None:
        from std import is_selected

        self.assertTrue(is_selected(rule_id="ZI0013", code="ize.rpm", only=set()))
        self.assertTrue(
            is_selected(rule_id="ZI0013", code="ize.rpm", only={"ize.rpm"})
        )
        self.assertFalse(
            is_selected(rule_id="ZI0013", code="ize.rpm", only={"ize.subst"})
        )


class BrowseUiTests(unittest.TestCase):
    def test_shell_has_solve_show_statusbar(self) -> None:
        from lint.browse import _ui
        from lint.browse_page import _shell_html

        _shell_html.cache_clear()
        html = _shell_html("en")
        self.assertIn("a.solve", html)
        self.assertIn("UI.solve", html)
        self.assertIn("add-cmt", html)
        self.assertIn("expand-btn", html)
        self.assertIn("sb-bar", html)
        self.assertIn("findings", html)
        self.assertIn("setUiLang", html)
        self.assertIn("patchRuleState", html)
        self.assertIn("data-theme", html)
        self.assertIn("short-title", html)
        self.assertIn("groupedFindings", html)
        self.assertIn("relatedFilesHtml", html)
        self.assertIn("First file:", html)
        self.assertIn("Related files", html)
        # Expand chevron only on the message row (head row has empty col-exp).
        self.assertIn('col-exp"></td></tr>', html)
        self.assertIn("expand-btn", html)
        self.assertIn("/api/data", html)
        self.assertIn("/api/comment", html)
        self.assertIn("/api/rule-state", html)
        self.assertNotIn("zfr ize --only", html)
        self.assertNotIn("<h1", html)
        ui = _ui("zh_CN")
        self.assertEqual(ui["docs"], "文档")
        self.assertEqual(ui["add_comment"], "添加留言")
        self.assertEqual(ui["solve"], "修复")
        self.assertEqual(ui["project_only"], "仅本项目")
        en = _ui("en")
        self.assertEqual(en["add_comment"], "Add Comment")
        self.assertEqual(en["view_source"], "View source")
        self.assertEqual(ui["view_source"], "查看源码")
        self.assertIn("view-src", html)
        self.assertIn("/api/rule-source", html)
        self.assertEqual(en["first_file"], "First file: %s …")
        self.assertEqual(en["related_files"], "Related files")

    def test_docs_cover_rules(self) -> None:
        from lint.docs import rule_doc_dict
        from std import LINT_RULES

        for rule in LINT_RULES.all_rules()[:20]:
            doc = rule_doc_dict(rule.id, rule.code)
            sections = doc["sections"]
            self.assertTrue(sections)
            self.assertTrue(sections[0]["title"])
            self.assertTrue(sections[0]["body"])

    def test_docs_zh_cn_uses_locale_md(self) -> None:
        from lint.docs import clear_doc_cache, rule_doc_dict

        clear_doc_cache()
        doc = rule_doc_dict("ZL0001", "source.long", lang="zh_CN")
        titles = [s["title"] for s in doc["sections"]]
        self.assertIn("过长文件难于归属", titles)
        fam = rule_doc_dict("ZL0002", "source.size", lang="zh_CN")
        self.assertEqual(fam["sections"][0]["title"], "源码卫生")

    def test_shell_reloads_data_on_locale_change(self) -> None:
        from lint.browse_page import _shell_html

        _shell_html.cache_clear()
        html = _shell_html("en")
        self.assertIn("loadData(lang, { refresh: false })", html)
        self.assertIn("ZFR_BROWSE_DEFAULT_LANG", html)
        self.assertIn("zfr-lint-lang", html)
        # theme | lang at top right; Re-lint after show-all
        header = html[html.index("<header") : html.index("</header>")]
        self.assertIn('id="theme"', header)
        self.assertIn('id="locale"', header)
        self.assertNotIn('id="refresh"', header)
        self.assertLess(html.index("show-all"), html.index('id="refresh"'))


class RuleSourceTests(unittest.TestCase):
    def test_lists_rule_py_not_readme(self) -> None:
        from lint.rule_source import rule_source_paths, rule_source_payload

        names = [p.name for p in rule_source_paths("ZL0100")]
        self.assertIn("rule.py", names)
        self.assertFalse(any(n.lower().startswith("readme") for n in names))
        payload = rule_source_payload("ZL0100")
        self.assertTrue(payload["ok"])
        html = payload["files"][0]["html"]
        self.assertIn("class=\"hl\"", html)
        self.assertIn('class="k"', html)
        self.assertIn("matches", html)
        self.assertNotIn("README", html)


if __name__ == "__main__":
    unittest.main()
