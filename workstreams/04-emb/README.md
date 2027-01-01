# 04 可編輯 EMB 互通

## #666 排針（beec667）

在 format/ 用 emb_reference.py 比對 PES、DST、TBF、EXP，emb_conformance.py 核對四個自製物件案例。各自執行同名 _check.py，應攔下錯誤輸入。判準與限制見 format/FORMAT.md。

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

## 舊版 EMB｜必要條件（2027-01-01）

廠商沒說版本，使用者要求各舊版都能輸出。以下只查官方文件，**全部未實測**。舊版存的檔，新版通常能開；新版存的檔，舊版會拒開。

| 路線 | 文件寫能存到 | 限制 |
| --- | --- | --- |
| 本機 EmbroideryStudio 2027 試用 | [只有最新版](https://docs.wilcom.com/embroiderystudio/29/en/downloads/ReleaseNotes.pdf) | 14 天；不能單獨滿足條件 |
| EmbroideryStudio 正式授權 | [2026 的 28.2 起最低 e4.5.1](https://docs.wilcom.com/embroiderystudio/28/en/OnlineHelp/Release/rn-28-updates/rn-28-updates-9.htm)；2027 推定相同 | 要付費 |
| Truesizer 網頁版 | [可選較早版本](https://help.wilcom.com/portal/en/kb/wilcom-international/wilcom-truesizer/finalize-designs/articles/export-files)，沒列最早到哪 | 要帳號並上傳設計；另有 14 天試用，試用限制未知 |
| Embroidery Web API | [e2 到 Digital Edition](https://help.wilcom.com/portal/en/kb/wilcom-international/embroidery-web-api/ewa-design-recipe/articles/output) | 商用雲端服務，費用與申請未查 |
| e4.1 加 Legacy EMB Element | [e1.8、e1.5、e1、ES2006](https://s3-us-west-2.amazonaws.com/files.wilcomamerica.com/e4/WilcomEmbroideryStudio_4.1_ReleaseNotes.pdf) | 舊產品，能否取得授權未知 |
| **自己寫 EMB（企劃主目標）** | 未定；先從沒加密的舊版試 | 見下節，可行性未證實 |

建議測法：桌面試用轉成最新版 EMB → Truesizer 另存舊版 → 逐版重開驗證。先看 Truesizer 選單實際列出哪些版本。[官方說 2026 可開 e4.5 以後的檔](https://wilcom.com/resources/blog/embroiderystudio-e45-end-of-support)，更舊的未保證，所以不能只交一份最舊版。另存舊版可能把不支援的針法簡化，每版都要重看。

## 自己寫 EMB｜企劃主目標（2027-01-01 使用者重申）

路線由使用者一開始定下：先複刻 Ink/Stitch 的功能 → 用 Wilcom 實際存出 EMB → 多份檔案交叉比對 → 自己寫出同格式的檔。上表其他路線只是備案，不能取代它。

已看到的事實（唯讀檢查本機 617 份 EMB）：

- 外殼是 OLE2；縮圖可解壓，設計名稱等屬性可讀。
- 設計內容在 `DesignDocument`。617 份全部接近亂數（抽看三份約 7.99 bits/byte），也不是一般 zlib。
- [公開的格式整理](https://github.com/broideryfab/embroidery-ksy/tree/main/formats/wilcom_emb)同樣停在這一塊。[Melco](https://melco.zendesk.com/hc/en-us/articles/360018337572-Supported-File-Types) 說新版有專屬加密，可能要存成 1.8 或更舊才讀得到。

推論：單靠比對檔案，解不開加密的新版；沒加密的舊版才適合比對。舊版是否真的沒加密、新版 Wilcom 是否肯開我們寫的舊版，都未驗。

關卡，依序：

1. 取得合法的 1.8 或更舊的樣本，確認設計內容不是亂數。
2. 同一個簡單圖形每次只改一項（尺寸、行距、顏色），比對差異，讀懂格式。
3. 寫出一個矩形，在 Wilcom 開啟、選取、改行距、重存、重開。
4. 過了才擴充到其他針法與版本。

界線：不破解加密、不使用網路流傳的金鑰、不反編譯 Wilcom。[訂閱條款](https://wilcom.com/terms-and-conditions/embroiderystudio)禁止對軟體做逆向工程；比對自己存出的檔案是否也受限，未確認。

## C2｜舊版輸出與可編輯性分開驗收

兩條測試可獨立開始，C2b 不需等 Recycle 商用樣本下載。

| 支線 | 官方依據與操作 | 通過證據 |
| --- | --- | --- |
| C2a：同一份 EMB 輸出兩版 | [Wilcom Truesizer 匯出說明](https://help.wilcom.com/portal/en/kb/wilcom-international/wilcom-truesizer/finalize-designs/articles/export-files)載明可透過 Download Design 選較早的 EMB 格式；先用現成合成／授權樣本，從同一份原檔下載現行及候選舊版。若選單沒有要求版本，記實際清單，不判為通過。 | 兩個獨立實檔、所選的實際版本、在目標舊版開啟；再比較尺寸、物件數、色序與針數。僅用版本選單或檔名不能宣稱兼容。 |
| C2b：SVG 轉成刺繡物件 | [EmbroideryStudio 格式表](https://docs.wilcom.com/embroiderystudio/28/en/ProductHelp/Setup/machine-files/machine-files-17.htm)列可讀 SVG；[物件轉換說明](https://docs.wilcom.com/embroiderystudio/28/en/ProductHelp/Automatic/automatic/automatic-7.htm)明列選取向量後用 Convert，結果套用 Wilcom 當前針法和物件屬性。用固定 30 × 20 mm 矩形，確認為單一填針物件，明確把行距由 0.40 改為 0.50 mm，再儲存、關閉、重開。 | 重開後仍能選單一物件、見到行距 0.50 mm 並回改重算。SVG 上的 Ink/Stitch 設定若未自動帶入，記為「輪廓經轉換可編輯」，不宣稱無損。 |

[EmbroideryStudio 試用條件](https://docs.wilcom.com/embroiderystudio/28/en/OnlineHelp/Release/rn-28-intro/rn-28-intro-11.htm)只讓另存最新版；不拿桌面試用測 C2a 的舊版寫出。[Truesizer 產品頁](https://wilcom.com/workspace/truesizer)列獨立試用入口，Library FAQ 的 e4.5 限制不直接套到獨立 Truesizer；獨立版實際選單、最早版本、帳號可用性未確認。Truesizer 不取代 C2b 的物件改針距。這輪未填表、未上傳檔案、未啟用試用。官方 [Recycle 2025/e4](https://wilcom.com/resources/blog/free-download-recycle-design)連結留作比照，兩份實檔尚未取得。

### #667 Windows｜物件中介格式（beec667）
負責 format/emb_model.py 與 emb_model_check.py。根目錄執行 `python -B workstreams/04-emb/format/emb_model_check.py`，比對九種針法、37 份設計與刪欄反例。
Windows 檢查 3/3 通過，欄位與限制見 format/FORMAT.md。下一步由總控與 04 讀取器協調，真 EMB 未驗。
