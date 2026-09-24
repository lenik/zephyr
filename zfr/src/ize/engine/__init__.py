# SPDX-License-Identifier: AGPL-3.0-or-later
"""Ize engine: bring a tree up to current zephyr style."""
from __future__ import annotations

from .. import man as _man
from .. import spec as _spec
from ..util import *  # noqa: F403
from i18n import _

convert_man_file = _man.convert_man_file
groff_to_adoc = _man.groff_to_adoc
_man_target = _man._man_target
strip_install_man_paths = _man.strip_install_man_paths
stub_man_adoc = _man.stub_man_adoc
discover_man_stems = _man.discover_man_stems
strip_help2man_blocks = _man.strip_help2man_blocks
render_spec = _spec.render_spec

class Ize:
    def __init__(
        self,
        root: Path,
        *,
        lang: str,
        dry_run: bool = False,
        do_man: bool = True,
        do_subst: bool = True,
        do_mesonize: bool = True,
        do_commit: bool = False,
        author: str | None = None,
        verbose: bool = False,
        color: str = "auto",
        uncheck: list[str] | None = None,
        only: list[str] | None = None,
    ) -> None:
        from std import is_selected, is_suppressed, ize_rule_id, parse_uncheck

        self.root = root
        self.lang = lang
        self.dry_run = dry_run
        self.do_man = do_man
        self.do_subst = do_subst
        self.do_mesonize = do_mesonize
        self.do_commit = do_commit
        self.author = author
        self.verbose = verbose
        self.csr = Csr(color)
        self.changes: list[Change] = []
        self._mesonized = False
        self._current_rule = ""
        self._suppressed = parse_uncheck(uncheck)
        self._only = parse_uncheck(only)
        self._is_suppressed = lambda code: is_suppressed(
            rule_id=ize_rule_id(code),
            code=code,
            suppressed=self._suppressed,
        )
        self._is_selected = lambda code: is_selected(
            rule_id=ize_rule_id(code),
            code=code,
            only=self._only,
        )
        meson = _meson_project_fields(root)
        src, _, _ = _control(root)
        self.name = src.get("Source") or meson.get("name") or root.name
        self.pairs = instantiation_pairs(self.name)
        self.session = None

    def note(self, kind: str, path: str, detail: str, *, rule: str | None = None) -> None:
        self.changes.append(
            Change(kind, path, detail, rule=rule or self._current_rule)
        )

    def _step(self, rule: str, fn) -> None:
        if not self._is_selected(rule):
            if self.verbose:
                self.note("skip", rule, _("not selected via --only"), rule=rule)
            return
        if self._is_suppressed(rule):
            if self.verbose:
                self.note("skip", rule, _("suppressed via -u/--uncheck"), rule=rule)
            return
        prev = self._current_rule
        self._current_rule = rule
        try:
            fn()
        finally:
            self._current_rule = prev

    def write_text(self, path: Path, text: str, detail: str, *, kind: str = "add") -> None:
        rel = _rel(self.root, path)
        existed = path.is_file()
        if existed:
            kind = "update"
        self.note(kind, rel, detail)
        if self.dry_run:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def copy_file(self, src: Path, dest: Path, detail: str) -> None:
        rel = _rel(self.root, dest)
        self.note("add", rel, detail)
        if self.dry_run:
            return
        dest.parent.mkdir(parents=True, exist_ok=True)
        copy_renamed_file(src, dest, self.pairs)
        if dest.name in {"rules", "pre-commit", "host.sh"} or dest.suffix.lower() in {".cmd", ".bat", ".ps1"}:
            mode = dest.stat().st_mode
            dest.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    def run(self) -> int:
        """Deprecated: orchestration lives in ``ize._cmd.cmd_ize``.

        Kept so callers that construct ``Ize`` directly can still run the
        legacy ordered steps when needed.
        """
        self._step("ize.mesonize", self.mesonize)
        self._step("ize.scaffold", self.add_missing_files)
        self._step("ize.debian.control", self.patch_debian_control)
        self._step("ize.debian.rules", self.ensure_debian_rules)
        self._step("ize.debian.docs", self.fix_debian_docs)
        self._step("ize.changelog", self.ensure_changelog_version)
        self._step("ize.stdfiles", self.ensure_std_files)
        self._step("ize.meson.patch", self.patch_meson)
        if self.do_man:
            self._step("ize.man.convert", self.convert_manpages)
            self._step("ize.man.stub", self.ensure_man_stubs)
            self._step("ize.meson.man", self.patch_meson_man_targets)
        self._step("ize.completion", self.ensure_completion)
        self._step("ize.meson.patch", self.patch_meson)
        if self.do_subst:
            self._step("ize.subst", self.subst_versions)
        self._step("ize.c.bas", self.ensure_c_bas)
        self._step("ize.i18n.coverage", self.ensure_i18n_coverage)
        self._step("ize.i18n.po-nowrap", self.ensure_po_no_wrap)
        self._step("ize.i18n.derive", self.derive_i18n_locales)
        self._step("ize.rpm", self.ensure_rpm)
        self._step("ize.rpm.leftover", self.remove_local_rpmbuild)
        from .scripts import ensure_scripts_externalized as _xs

        self._step("ize.posync", lambda: (self.root / "po").is_dir() and _xs(self, targets=("posync",)))
        self._step("ize.scripts", lambda: _xs(self, targets=("look", "install-symlinks", "uninstall-symlinks", "deploy")))
        self.report()
        if self.do_commit:
            self._step("ize.commit", self.commit_changes)
        return 0

    def mesonize(self) -> None:
        from .convert import mesonize as _fn
        _fn(self)

    def add_missing_files(self) -> None:
        from .scaffold import add_missing_files as _fn
        _fn(self)

    def patch_debian_control(self) -> None:
        from .debian_pkg import patch_debian_control as _fn
        _fn(self)

    def ensure_debian_rules(self) -> None:
        from .debian_pkg import ensure_debian_rules as _fn
        _fn(self)

    def fix_debian_docs(self) -> None:
        from .debian_pkg import fix_debian_docs as _fn
        _fn(self)

    def ensure_man_stubs(self) -> None:
        from .meson import ensure_man_stubs as _fn
        _fn(self)

    def ensure_completion(self) -> None:
        from .scaffold import ensure_completion as _fn
        _fn(self)

    def ensure_changelog_version(self) -> None:
        from .debian_pkg import ensure_changelog_version as _fn
        _fn(self)

    def ensure_std_files(self) -> None:
        from .scaffold import ensure_std_files as _fn
        _fn(self)

    def patch_meson(self) -> None:
        from .meson import patch_meson_build
        patch_meson_build(self)

    def convert_manpages(self) -> None:
        from .meson import convert_manpages as _convert_manpages
        _convert_manpages(self)

    def patch_meson_man_targets(self) -> None:
        from .meson import patch_meson_man_targets as _patch
        _patch(self)

    def ensure_rpm(self) -> None:
        from .rpm import ensure_rpm_spec
        ensure_rpm_spec(self)

    def subst_versions(self) -> None:
        from .subst import subst_versions as _subst_versions
        _subst_versions(self)

    def ensure_c_bas(self) -> None:
        from .c_bas import ensure_c_bas as _fn
        _fn(self)

    def _ensure_config_h(self) -> None:
        from .subst import ensure_config_h
        ensure_config_h(self)

    def _ensure_ize_scripts(self, ins: list[Path]) -> None:
        from .subst import ensure_ize_scripts
        ensure_ize_scripts(self, ins)

    def ensure_po_no_wrap(self) -> None:
        from .i18n import ensure_po_no_wrap as _fn
        _fn(self)

    def ensure_i18n_coverage(self) -> None:
        from .i18n import ensure_i18n_coverage as _fn
        _fn(self)

    def ensure_man_locale_coverage(self) -> None:
        from .i18n import ensure_man_locale_coverage as _fn
        _fn(self)

    def derive_i18n_locales(self) -> None:
        from .i18n import derive_i18n_locales as _fn
        _fn(self)

    def remove_local_rpmbuild(self) -> None:
        from .rpm import remove_local_rpmbuild as _fn
        _fn(self)

    def report(self) -> None:
        csr = self.csr
        adds = sum(1 for c in self.changes if c.kind == "add")
        updates = sum(1 for c in self.changes if c.kind == "update")
        converts = sum(1 for c in self.changes if c.kind == "convert")
        skips = sum(1 for c in self.changes if c.kind == "skip")
        head = csr.wrap("zfr ize", csr.bold)
        dry = "  dry-run" if self.dry_run else ""
        print(
            f"{head}: {self.root}  name={self.name}  lang={self.lang}{dry}",
            flush=True,
        )
        kind_color = {
            "add": csr.green,
            "update": csr.yellow,
            "convert": csr.cyan,
            "skip": csr.dim,
            "note": csr.dim,
        }
        shown = [c for c in self.changes if c.kind not in {"skip", "note"} or self.verbose]
        for c in shown:
            tag = csr.wrap(f"{c.kind:7}", csr.bold, kind_color.get(c.kind, ""))
            rid = ""
            if c.rule:
                from std import ize_rule_id

                rid = csr.wrap(ize_rule_id(c.rule), csr.bold, csr.magenta) + " "
            path = csr.wrap(c.path, csr.bold, csr.blue)
            print(f"  {tag} {rid}{path}  {c.detail}", flush=True)
        print(
            f"done: {adds} added, {updates} updated, {converts} converted"
            + (f", {skips} skipped" if self.verbose else ""),
            flush=True,
        )
        if not self.dry_run:
            print("re-run `zfr lint` to check remaining style gaps.", flush=True)


    def commit_message(self) -> str:
        from .commit import commit_message as _commit_message
        return _commit_message(self)

    def _changelog_bullets(self) -> list[str]:
        from .commit import changelog_bullets
        return changelog_bullets(self)

    def bump_for_commit(self) -> str | None:
        from .commit import bump_for_commit as _bump
        return _bump(self)

    def commit_changes(self) -> None:
        from .commit import commit_changes as _commit_changes
        _commit_changes(self)

