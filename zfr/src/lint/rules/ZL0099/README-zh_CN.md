# GitHub Actions 的 release-packages 工作流（Docker 矩阵，无嵌套依赖）

期望在 release published 时触发 .github/workflows/release-packages.yml，并带 scripts/ci 辅助脚本。从带 workflow 的提交 overlay scripts/ci 到 release tag；私有发布前须运行 verify-release-assets.sh；上传步骤用 nullglob 并在无产物时跳过。对等依赖用 scripts/ci/deps.conf 且只安装不嵌套构建。Apt 组件为 main。

### {title}

规则 {id}（`{code}`）属于 zephyr packaging/
布局约定。默认严重级别提示：{sev}。

### lint 做什么

{detail}
在 `zfr lint` 中由 `{code}` 实现。尽可能附带
具体修复说明。可用 `-w` / `-e` / `--strict` 重映射严重级别。

### 改动树时

修复可能触及 packaging、meson.build、源码或脚手架
副本。上传前请 diff Maintainer、Depends、%files 与 *.in 脚本。
