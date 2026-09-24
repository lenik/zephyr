# GitHub Actions release-packages workflow (Docker matrix, no nested deps)

Expect .github/workflows/release-packages.yml triggered on release published, plus scripts/ci helpers. Overlay scripts/ci from the workflow commit onto release tags; verify-release-assets.sh must run before private publish; upload steps use nullglob and skip empty dirs. Peer deps use scripts/ci/deps.conf and install-only fetch (never nested-build). Apt component is main.

### {title}

Rule {id} (`{code}`) is part of the zephyr packaging/
      layout contract. Default severity hint: {sev}.


### What lint does

{detail}
      Implemented under `{code}` in `zfr lint`. Findings carry
      a concrete fix string when possible. Remap severity with
      `-w` / `-e` / `--strict`.


### Changing the tree

Fixes may touch packaging, meson.build, sources, or scaffold
      copies. Diff Maintainer, Depends, %files, and *.in scripts
      before upload.
