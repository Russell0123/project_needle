# Project Needle

以 Ink/Stitch 既有排針能力為核心，把圖稿做成可編輯的刺繡物件；最終驗收是指定 Wilcom 版本能開啟 EMB、選物件、改針距、重算並另存。廠商要 EMB，所以 EMB 通過後才找廠商試繡；DST 只供核對針路。Windows、實繡、EMB 不互相代替。

**[目前進度（白話版）](PROGRESS.md)** · [企劃總綱：初階與終極目標](PROJECT.md) · [素材清冊](docs/MATERIALS.md) · [每次修改的協作規則](docs/HANDOFF.md)

## 第一次接手
1. 先讀 [工作綱準](AGENTS.md)、[交接流程](docs/HANDOFF.md)、[執行決策樹](docs/EXECUTION.md) 與 [現況](PROJECT_STATUS.md)。
2. 只選下表一條工作線，讀該目錄 README。從整合基準開新分支，照它的最小驗收重跑。
3. 提交前寫下本輪目標、改到哪裡、執行命令、結果、未驗事項及下一步。保留現有成果與可維護性。
4. Studio 啟動看 [Windows 指南](WINDOWS.md) 或 [開發指南](STUDIO.md)；[原始專案入口](docs/BASELINE-README.md) 供回溯。

| 工作線 | 入口 | 現況 |
|---|---|---|
| 01 教材與轉錄 | [workstreams/01-lesson](workstreams/01-lesson/README.md) | 自製片轉錄與畫面 OCR 有實測；正式課程尚無完整核看 |
| 02 Studio 介面 | [workstreams/02-studio](workstreams/02-studio/README.md) | Linux 真 Tk 介面回歸通過 |
| 03 排針與 DST | [workstreams/03-routing](workstreams/03-routing/README.md) | 孔邊有警示；診斷版消除底色切角，仍拒絕打樣 |
| 04 可編輯 EMB | [workstreams/04-emb](workstreams/04-emb/README.md) | 三組基準資料已備，待 Wilcom 實機 |
| 05 Windows | [workstreams/05-windows](workstreams/05-windows/README.md) | 三色雲端預檢通過，Windows 實機未驗 |

根目錄是共用 Studio 程式與原開發測試，暫不搬動其 import 和啟動入口。各工作線的 README 指定檔案責任，避免重複改動。私有圖稿、正式課程錄檔、金鑰、第三方安裝包不提交。
