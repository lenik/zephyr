# Language package versions match debian/changelog

`debian/changelog` is the source of truth for the project version. This rule
checks committed version fields in Cargo.toml, package.json, pyproject.toml,
tauri.conf.json, and similar language manifests, as well as the local package
entries in supported lockfiles. Dependency versions are left unchanged.

The upstream version excludes the Debian epoch and revision. Committed
manifests never receive a `-dirty` suffix.

`zfr ize` stamps these fields and refreshes `.githooks/pre-commit`, which keeps
them synchronized on subsequent commits.
