# SPDX-License-Identifier: AGPL-3.0-or-later
"""Upload / publish built packages via ~/.config/zfr/scripts/ hooks.

Hooks (executable scripts; missing → warn, do not fail the build):

  upload_deb / publish_deb
  upload_rpm / publish_rpm
  upload_npm / publish_npm
  upload_vsix / publish_vsix
  upload_pypi / publish_pypi
    (private repowhl/devpi on release; public PyPI is ``zfr publish``)

``upload_*`` receives artifact path(s) as argv. ``publish_*`` is called with
no arguments after a successful upload for that kind (e.g. aptly process /
createrepo rescan). Working directory is the project root.
"""

from __future__ import annotations

import os
import re
import stat
from pathlib import Path

from cmd_run import run_cmd
from fdm import log_line
from .kinds import PackagingKind
from .pypi import find_pypi_artifacts


def _config_scripts_dir() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "zfr" / "scripts"


def _hook_path(name: str) -> Path:
    return _config_scripts_dir() / name


def _warn_missing(name: str, why: str) -> None:
    log_line(
        f"zfr package: warn: missing {_hook_path(name)} ({why}); "
        f"install an executable hook under ~/.config/zfr/scripts/"
    )


def _run_hook(name: str, args: list[str], *, cwd: Path, dry_run: bool) -> bool:
    """Run a hook script. Return True if invoked, False if missing/skipped."""
    path = _hook_path(name)
    if not path.is_file():
        return False
    mode = path.stat().st_mode
    if not (mode & (stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)):
        log_line(f"zfr package: warn: {path} is not executable; chmod +x it")
        return False
    cmd = [str(path), *args]
    if dry_run:
        log_line("+ " + " ".join(cmd))
        return True
    log_line(f"zfr package: {name} → {' '.join(args) if args else '(no args)'}")
    run_cmd(cmd, cwd=cwd, dry_run=False)
    return True


def _control_field_values(control: Path, *fields: str) -> list[str]:
    """Return deduplicated values for any of *fields* in a debian/control file."""
    if not control.is_file():
        return []
    wanted = {f.lower() for f in fields}
    seen: set[str] = set()
    values: list[str] = []
    try:
        text = control.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []
    for line in text.splitlines():
        if not line or line[0].isspace() or ":" not in line:
            continue
        key, val = line.split(":", 1)
        if key.strip().lower() in wanted:
            pkg = val.strip()
            if pkg and pkg not in seen:
                seen.add(pkg)
                values.append(pkg)
    return values


def _changelog_header(root: Path) -> tuple[str, str]:
    """Return ``(source_name, version_without_epoch)`` from debian/changelog."""
    changelog = root / "debian" / "changelog"
    if not changelog.is_file():
        return ("", "")
    try:
        text = changelog.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ("", "")
    m = re.search(r"^(\S+)\s+\(([^)]+)\)", text, re.M)
    if not m:
        return ("", "")
    return (m.group(1), m.group(2).split(":")[-1])


def _debian_names(root: Path) -> tuple[list[str], list[str]]:
    """Return ``(source_names, binary_package_names)`` for a Debian project.

    ``debian/control`` may define a ``Source:`` name distinct from ``root.name``
    and multiple ``Package:`` stanzas.
    """
    control = root / "debian" / "control"
    sources = _control_field_values(control, "Source")
    cl_pkg, _ = _changelog_header(root)
    if cl_pkg and cl_pkg not in sources:
        sources.append(cl_pkg)
    packages = [
        p for p in _control_field_values(control, "Package") if p not in sources
    ]
    if not sources and not packages:
        sources = [root.name]
    return sources, packages


def _debian_versions(root: Path, version: str = "") -> list[str]:
    """Return deduplicated candidate Debian versions (changelog preferred)."""
    out: list[str] = []
    _, cl_ver = _changelog_header(root)
    for v in (version, cl_ver, _project_version(root)):
        if v and v not in out:
            out.append(v)
    return out


def _glob_changes(parent: Path, names: list[str], versions: list[str]) -> list[Path]:
    hits: dict[Path, Path] = {}
    for pkg in names:
        if versions:
            for ver in versions:
                patterns = [
                    f"{pkg}_{ver}_*.changes",
                    f"{pkg}_{ver}.changes",
                ]
                if "-" not in ver:
                    patterns.extend(
                        [
                            f"{pkg}_{ver}-*_*.changes",
                            f"{pkg}_{ver}-*.changes",
                        ]
                    )
                for pat in patterns:
                    for p in parent.glob(pat):
                        if p.is_file():
                            hits[p] = p
        else:
            for p in parent.glob(f"{pkg}_*.changes"):
                if p.is_file():
                    hits[p] = p
    return list(hits.values())


def _newest(paths: list[Path]) -> Path | None:
    if not paths:
        return None
    return max(paths, key=lambda p: (p.stat().st_mtime, p.name))


def _find_changes(root: Path, version: str = "") -> Path | None:
    """Locate the ``.changes`` file for *root*, scoped to its control package names."""
    parent = root.parent
    sources, packages = _debian_names(root)
    versions = _debian_versions(root, version)

    if versions:
        hits = _glob_changes(parent, sources, versions)
        if hits:
            return _newest(hits)
        if packages:
            hits = _glob_changes(parent, packages, versions)
            if hits:
                return _newest(hits)

    # Unversioned fallback: still strictly scoped to this project's names.
    hits = _glob_changes(parent, sources, [])
    if hits:
        return _newest(hits)
    if packages:
        hits = _glob_changes(parent, packages, [])
        if hits:
            return _newest(hits)
    return None


def _project_version(root: Path) -> str:
    for path in (root / "VERSION", root / "debian" / "changelog"):
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if path.name == "VERSION":
            return text.strip().splitlines()[0].strip().lstrip("v")
        m = re.search(r"^\S+\s+\(([^)]+)\)", text, re.M)
        if m:
            return m.group(1).split(":")[-1]
    return ""


def _spec_package_names(root: Path) -> list[str]:
    """Extract ``Name:`` and ``%package`` binary RPM names from any spec file."""
    names: list[str] = []
    seen: set[str] = set()
    spec_dirs = [root / "packaging" / "rpm", root / "rpm"]
    for sdir in spec_dirs:
        if not sdir.is_dir():
            continue
        for spec in sorted(sdir.glob("*.spec")):
            try:
                text = spec.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            base = ""
            for line in text.splitlines():
                m_name = re.match(r"^\s*Name\s*:\s*(\S+)", line, re.I)
                if m_name:
                    val = m_name.group(1).strip()
                    if val and not val.startswith("%"):
                        base = val
                        if val not in seen:
                            seen.add(val)
                            names.append(val)
                    continue
                m_pkg = re.match(r"^\s*%package\s+(.*)$", line)
                if m_pkg:
                    tokens = m_pkg.group(1).split()
                    pkg = ""
                    if "-n" in tokens:
                        idx = tokens.index("-n")
                        if idx + 1 < len(tokens):
                            pkg = tokens[idx + 1]
                    elif tokens:
                        sub = tokens[-1]
                        if base and not sub.startswith("-"):
                            pkg = f"{base}-{sub}"
                    if pkg and not pkg.startswith("%") and pkg not in seen:
                        seen.add(pkg)
                        names.append(pkg)
    return names


def _rpm_package_names(root: Path) -> list[str]:
    seen: set[str] = set()
    names: list[str] = []

    def add(pkg: str) -> None:
        if pkg and pkg not in seen:
            seen.add(pkg)
            names.append(pkg)

    for pkg in _spec_package_names(root):
        add(pkg)
    sources, packages = _debian_names(root)
    for pkg in (*sources, *packages):
        add(pkg)
    add(root.name)
    for pkg in list(names):
        if not pkg.startswith("lib"):
            add(f"lib{pkg}")
    return names


def _find_rpms(root: Path) -> list[Path]:
    pkg_names = _rpm_package_names(root)
    ver = _project_version(root)
    rpm_vers: list[str] = []
    if ver:
        rpm_vers.append(ver)
        rv = ver.replace("-", "_")
        if rv != ver:
            rpm_vers.append(rv)

    search_roots = [root, root.parent]
    rpm_home = Path.home() / "rpmbuild" / "RPMS"
    if rpm_home.is_dir():
        search_roots.append(rpm_home)

    def collect(versioned: bool) -> list[Path]:
        hits: list[Path] = []
        for base in search_roots:
            if not base.is_dir():
                continue
            for pkg in pkg_names:
                if versioned and rpm_vers:
                    for rv in rpm_vers:
                        hits.extend(sorted(base.rglob(f"{pkg}-{rv}-*.rpm")))
                else:
                    hits.extend(sorted(base.rglob(f"{pkg}-*.rpm")))
        by_name: dict[str, Path] = {}
        for path in hits:
            if path.name.endswith(".src.rpm"):
                continue
            prev = by_name.get(path.name)
            if prev is None or path.stat().st_mtime >= prev.stat().st_mtime:
                by_name[path.name] = path
        return sorted(by_name.values(), key=lambda p: p.stat().st_mtime)

    if rpm_vers:
        versioned_hits = collect(versioned=True)
        if versioned_hits:
            return versioned_hits
    return collect(versioned=False)


def _upload_then_publish(
    *,
    kind: str,
    artifacts: list[Path],
    root: Path,
    dry_run: bool,
) -> None:
    upload = f"upload_{kind}"
    publish = f"publish_{kind}"
    if not artifacts:
        log_line(f"zfr package: no {kind} artifacts to upload")
        return
    if not _hook_path(upload).is_file():
        _warn_missing(upload, f"built {kind} packages need uploading")
        return
    ok = _run_hook(
        upload,
        [str(p) for p in artifacts],
        cwd=root,
        dry_run=dry_run,
    )
    if not ok:
        return
    if not _hook_path(publish).is_file():
        _warn_missing(publish, f"after upload_{kind}; repo may need a rescan/process")
        return
    _run_hook(publish, [], cwd=root, dry_run=dry_run)


def upload_artifacts(
    root: Path,
    kinds: list[PackagingKind],
    *,
    dput_host: str = "",
    dry_run: bool = False,
) -> None:
    """Dispatch to ~/.config/zfr/scripts/ upload_* / publish_* hooks.

    *dput_host* is accepted for CLI compatibility but ignored; configure
    ``upload_deb`` (e.g. ``dput -f s1``) instead.
    """
    if dput_host:
        log_line(
            "zfr package: note: --dput-host is deprecated; "
            "configure ~/.config/zfr/scripts/upload_deb instead"
        )

    names = {k.name for k in kinds}
    root = root.resolve()

    if "deb" in names:
        ver = _project_version(root)
        changes = _find_changes(root, ver)
        if changes is None:
            log_line("zfr package: warn: no .changes file found for deb upload")
        else:
            # Pass .changes; upload_deb (dput) pulls sibling files itself.
            _upload_then_publish(
                kind="deb",
                artifacts=[changes],
                root=root,
                dry_run=dry_run,
            )

    if "rpm" in names:
        _upload_then_publish(
            kind="rpm",
            artifacts=_find_rpms(root),
            root=root,
            dry_run=dry_run,
        )

    if "npm" in names:
        # package.json directory is the artifact root.
        _upload_then_publish(
            kind="npm",
            artifacts=[root],
            root=root,
            dry_run=dry_run,
        )

    if "vsix" in names:
        vsix = sorted(root.glob("*.vsix"), key=lambda p: p.stat().st_mtime)
        if not vsix:
            vsix = sorted(root.rglob("*.vsix"), key=lambda p: p.stat().st_mtime)
        _upload_then_publish(
            kind="vsix",
            artifacts=vsix[-1:] if vsix else [],
            root=root,
            dry_run=dry_run,
        )

    if "pypi" in names:
        _upload_then_publish(
            kind="pypi",
            artifacts=find_pypi_artifacts(root),
            root=root,
            dry_run=dry_run,
        )
