# SPDX-License-Identifier: AGPL-3.0-or-later
"""Zephyr-facing mesondoc queries + session helper.

Prefer ``mesondoc.query`` for BuildDoc predicates. This module re-exports them
and adds session-bound / zephyr-specific helpers.
"""

from __future__ import annotations

from typing import Any

from deps_path import ensure_mesondoc_on_path

ensure_mesondoc_on_path()

from mesondoc.query import (  # noqa: E402, F401
    assignment_names,
    command_refs_path,
    command_strings,
    command_text,
    config_set_keys,
    count_foreach_with,
    find_program_names,
    has_assignment,
    has_call,
    has_config_key,
    has_string_containing,
    iter_string_literals,
    kwarg_string,
    method_first_string_args,
    project_call,
    project_version_script_text,
    run_target_by_name,
    run_target_calls,
    string_literals,
    subdir_names,
)
from mesondoc.ast import Call  # noqa: E402, F401


def try_meson_doc(session: Any, rel: str = "meson.build") -> Any | None:
    """Return BuildDoc for *rel*, or None if missing / unparsable / no mesondoc."""
    if session is None:
        return None
    path = session.root / rel
    if not path.is_file():
        return None
    try:
        return session.meson_doc(rel)
    except Exception:
        return None


def has_version_subst(doc: Any) -> bool:
    return has_config_key(doc, "VERSION", "PROJECT_VERSION")


def has_localedir_config(doc: Any) -> bool:
    if has_config_key(doc, "LOCALEDIR"):
        return True
    return has_string_containing(doc, "LOCALEDIR")


def has_executable_call(doc: Any) -> bool:
    return has_call(doc, "executable")


def count_foreach_puff_man_loops(doc: Any) -> int:
    """Count foreach loops that build puff man pages (zephyr templates)."""
    return count_foreach_with(
        doc,
        iterable_names=frozenset({"puffs", "man_puffs"}),
        right_concat="-man",
        body_call="custom_target",
    )


def run_target_command_strings(call: Call) -> list[str]:
    return command_strings(call)


def run_target_command_text(call: Call) -> str:
    return command_text(call)


def run_target_refs_script(call: Call, name: str) -> bool:
    """True when run_target command references ``scripts/<name>.sh``."""
    if command_refs_path(call, "scripts", f"{name}.sh"):
        return True
    return command_refs_path(call, "scripts", f"{name}.bash")
