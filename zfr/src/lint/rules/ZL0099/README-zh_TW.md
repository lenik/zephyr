# GitHub Actions 的 release-packages 工作流程（Docker 矩陣，無巢狀依賴）

期望在 release published 時觸發 .github/workflows/release-packages.yml，並帶 scripts/ci 輔助腳本。從帶 workflow 的提交 overlay scripts/ci 到 release tag；私有發佈前須執行 verify-release-assets.sh；上傳步驟用 nullglob 並在無產物時跳過。對等依賴用 scripts/ci/deps.conf 且只安裝不巢狀建置。Apt 組件為 main。

### {title}

規則 {id}（`{code}`）屬於 zephyr packaging/
版面配置約定。預設嚴重程度提示：{sev}。

### lint 做什麼

{detail}
在 `zfr lint` 中由 `{code}` 實作。盡可能附帶
具體修復說明。可用 `-w` / `-e` / `--strict` 重對應嚴重程度。

### 變更樹時

修復可能觸及 packaging、meson.build、原始碼或鷹架
副本。上傳前請 diff Maintainer、Depends、%files 與 *.in 腳本。
