# 交接前 Git 歷史

GitHub 無法使用這個環境的 Git CLI 認證，初始化採用已授權的 GitHub 介面。完整原 Git 物件以 `Needle-Studio-EMB-first.bundle.part*` 保存，未將歷史重寫成假提交。基準 `fb89594`，48 筆提交，分支 `needle/emb-first-integration`。本儲存庫初始快照在其上新增工作線、測試資料與綱準。

```sh
cat Needle-Studio-EMB-first.bundle.part* > Needle-Studio-EMB-first.bundle
sha256sum -c SHA256SUMS
git clone --branch needle/emb-first-integration Needle-Studio-EMB-first.bundle needle-legacy
```

Windows PowerShell 可用 `Get-FileHash` 比對 `SHA256SUMS`；合併二進位片段須用 Git Bash 上述指令或 `copy /b`，不可用文字模式。只在必要時取出舊 Git；日常從本 repo 的 main 開工作分支。
