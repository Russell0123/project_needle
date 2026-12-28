# 04 可編輯 EMB 互通

**接受標準**：目標 Wilcom 重開 EMB 後，可以選個別物件、改輪廓或針距、重算、另存並重開。只成功預覽、選針點或重建針跡不算原生無損。

- 先讀 [EMB 首日驗收](../../docs/emb-interop/README.md)。共用物件由 Studio／Ink/Stitch 提供；本線不自行重做排針。目前首選 SVG → Wilcom 轉刺繡物件 → 存 EMB。
- 固定 30 × 20 mm 矩形與 DST 已備，兩種讀取工具同為 459 筆。材料與驗收表歸本線；未經 Wilcom 實機驗證。
- **下一步**：依序比對原生 EMB、SVG 轉物件、DST 負對照。新版讀舊、舊版寫出、免 Wilcom 寫入是不同結論。試用由使用者同意才啟用。

- [一物件測試包](case-one/README.md)

## Wilcom 交接包

`python wilcom_handoff.py 設計.json 輸出資料夾` 產生 `clean.svg`（乾淨向量）、`objects.csv`（逐物件設定）和 `CHECK.md`（驗收表）。`python wilcom_handoff_check.py` 獨立解析並核對，含破壞反例。三個設計的現成包在 [handoff](handoff/)。

- 平包針雙軌合成一個封閉輪廓：兩條開放線轉換後會是兩條線，不是包針面。角度線端點列在 `CHECK.md`。
- 行距要在 Wilcom 量一次：官方文件對 Tatami 行距有「每列之間」和「兩個前進列之間」兩種說法，可能差兩倍。Tatami 預期填 Studio 行距的兩倍，**實機量過才定案**。
- `CHECK.md` 的「實測記錄」要填：預設樣式是否啟用、平針與三次繡的可變針長開關、弦高、Min Length，以及 Tatami 的 Min Length 與實量相鄰列距。這些沒有預期值，照畫面抄。
- 針法對應標「官方」或「推論」。**Wilcom 匯入、轉換和另存 EMB 都未驗。**

## C1b｜單物件樣本驗收

乾淨副本套補丁後 6 項測試通過。固定樣本：1 個填針物件，色值 `#165CA3`、設定行距 0.40 mm；DST 實測 459 針、51 行。五份 MIT 授權舊檔的摘要重跑一致。這些結果是樣本與讀取器驗證，不是可編輯 EMB 通過。

Recycle Design 2025/e4 兩份官方檔仍未取得，版本比較待做。另一路按既有單物件步驟驗 Wilcom 單選、改距、重新計算、另存再開；試用未動。

## C2｜舊版輸出與可編輯性分開驗收

兩條測試可獨立開始，C2b 不需等 Recycle 商用樣本下載。

| 支線 | 官方依據與操作 | 通過證據 |
| --- | --- | --- |
| C2a：同一份 EMB 輸出兩版 | [Wilcom Truesizer 匯出說明](https://help.wilcom.com/portal/en/kb/wilcom-international/wilcom-truesizer/finalize-designs/articles/export-files)載明可透過 Download Design 選較早的 EMB 格式；先用現成合成／授權樣本，從同一份原檔下載現行及候選舊版。若選單沒有要求版本，記實際清單，不判為通過。 | 兩個獨立實檔、所選的實際版本、在目標舊版開啟；再比較尺寸、物件數、色序與針數。僅用版本選單或檔名不能宣稱兼容。 |
| C2b：SVG 轉成刺繡物件 | [EmbroideryStudio 格式表](https://docs.wilcom.com/embroiderystudio/28/en/ProductHelp/Setup/machine-files/machine-files-17.htm)列可讀 SVG；[物件轉換說明](https://docs.wilcom.com/embroiderystudio/28/en/ProductHelp/Automatic/automatic/automatic-7.htm)明列選取向量後用 Convert，結果套用 Wilcom 當前針法和物件屬性。用固定 30 × 20 mm 矩形，確認為單一填針物件，明確把行距由 0.40 改為 0.50 mm，再儲存、關閉、重開。 | 重開後仍能選單一物件、見到行距 0.50 mm 並回改重算。SVG 上的 Ink/Stitch 設定若未自動帶入，記為「輪廓經轉換可編輯」，不宣稱無損。 |

[EmbroideryStudio 試用條件](https://docs.wilcom.com/embroiderystudio/28/en/OnlineHelp/Release/rn-28-intro/rn-28-intro-11.htm)只讓另存最新版；不拿桌面試用測 C2a 的舊版寫出。[Truesizer 產品頁](https://wilcom.com/workspace/truesizer)列獨立試用入口，Library FAQ 的 e4.5 限制不直接套到獨立 Truesizer；獨立版實際選單、最早版本、帳號可用性未確認。Truesizer 不取代 C2b 的物件改針距。這輪未填表、未上傳檔案、未啟用試用。官方 [Recycle 2025/e4](https://wilcom.com/resources/blog/free-download-recycle-design)連結留作比照，兩份實檔尚未取得。
