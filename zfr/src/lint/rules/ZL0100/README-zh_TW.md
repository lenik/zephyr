# scripts/ci 輔助用於多發行版套件建置

### {title}

scripts/ci 須包含 build-deb/rpm/mingw/ucrt、matrix 輔助、publish-private，以及 verify-release-assets（按 debian Source 解析套件名）。build-deb：bullseye 用 snapshot + allow-downgrades + apt 重試；loong64 改用官方 deb.debian.org。build-rpm：必要時 gem 安裝 asciidoctor。build-mingw：PYTHONUTF8=1。
版面配置約定。預設嚴重程度提示：{sev}。

### lint 做什麼

{detail}
在 `zfr lint` 中由 `{code}` 實作。盡可能附帶
具體修復說明。可用 `-w` / `-e` / `--strict` 重對應嚴重程度。

### 變更樹時

修復可能觸及 packaging、meson.build、原始碼或鷹架
副本。上傳前請 diff Maintainer、Depends、%files 與 *.in 腳本。
