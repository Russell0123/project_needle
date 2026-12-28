# Project Needle｜執行樹與驗收順序

主目標：借用 Ink/Stitch 的製版能力，把設計交付成可在指定 Wilcom 版本選物件、修改並重算的 EMB。功能對照是查缺，不是釋出門檻。現有 Studio 保留作簡化操作台，不重寫已有的排針引擎。

```text
Project Needle
├─ A 原生 EMB 可行性（主線；可先行）
│  ├─ 建 1 個最新 EMB 正對照，另用 DST 作負對照
│  ├─ Wilcom：SVG／向量 → 刺繡物件 → EMB → 重開改參數
│  └─ 有證據才決定官方轉接或另做寫入；舊版另開驗收
├─ B Ink/Stitch 引擎／物件接線（可並行）
│  └─ 把可編輯輪廓與參數留在 SVG／Studio；既有 CLI 產針
├─ C Studio 操作介面（可並行）
│  └─ 只補會阻礙開檔、修改物件、預覽與交付的功能
├─ D 針路與交付驗證（可並行）
│  └─ 獨立回讀 DST、孔洞與色序；通過才進 Windows 真圖及試繡
└─ E 教學資料（可並行，不阻塞 A–D）
   └─ 公開字幕優先 → 合法音訊轉錄＋關鍵畫面 → 時間碼手冊
```

主 repo 已建立並使用 `main`；dev.10 `c4cedb7` 是早期整合基準，不是目前 HEAD。從最新交接指定的版本開分支；各模組分支只碰負責檔案。改到 `studio.py` 或物件 JSON 規格時先在各自分支做小提交，由整合者處理重疊並回歸。A 的實機結果是宣稱 EMB 支援的唯一門檻，不能由 B、C 或 DST 成功替代。任何一條準備完成，不必等 E 才開始驗。

| 模組 | 工作入口 |
|---|---|
| A EMB | [docs/emb-interop](emb-interop/README.md) |
| B 引擎 | [docs/inkstitch-adapter](inkstitch-adapter/README.md) |
| C 圖層 | [docs/studio-layers](studio-layers/README.md) |
| D 針路 | [docs/preflight](preflight/README.md) |
| E 教學 | [docs/needlelearn](needlelearn/README.md) |

可公開來源只記連結與目錄；自製測資放現有測試目錄。私人圖稿、正式課件音訊／影片、第三方安裝包、帳密與金鑰不提交 Git，這份分工也不授權公開發布。
