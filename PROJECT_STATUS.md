# 2027-01-01 · #666 EMB 對照與驗收

Windows 離線讀 143 份機器檔，1,981 組中 1,417 組尺寸色段合格，其中 306 組逐針吻合率達 99%。四個自製案例逐欄反例 92/92 攔截。見 workstreams/04-emb/format/FORMAT.md。未讀寫 EMB，Wilcom、實繡未驗。

# 2026-12-30 · 建議順序：相鄰但反過來繡的連接線 · claude/route-order

督導重現：原本相鄰的兩件，有一件反過來繡後新露出 1.6 mm，沒有擋到。原因是只比是不是同一對。現在方向、前面的物件、附近物件的先後都沒變，才算原本就有。該例維持原順序並加進檢查，6 種改壞都抓到。37 份舊專案有建議的前後都是 20 份。這次沒有重跑真 DST；Linux、實繡未驗。

# 2026-12-30 · 建議順序：首末針位置用最壞情況判斷 · claude/route-order

- 起因：督導 #636，鋸齒末端接同色色塊會露出 1.1–2.8 mm 的線。
- 真 DST（Ink/Stitch 3.3.0）量首末針離模型點多遠：平針、三次繡、逐針、指定起收點 0；鋸齒固定差半寬，落在左右兩側；平包針自動起針差到 3.0 mm；輪廓填法收針差到 22 mm（停在另一頭）；波紋收針差到 0.61 mm；填針、圓形填法 0–0.1 mm。
- 做法：首末針可能的位置全部看過，只要有一種會露在別的顏色上，就維持原順序。
- 另以隨機圖形的真 DST 核對 105 份共 420 對：77 對真的露出，全部有擋到；46 對沒露出也被保守擋下。重跑 `python ../../control/quiet.py python -B -X utf8 route_order_dst.py --ends 45 --seed 7`。
- 37 份舊專案有建議的份數：前 20、後 20。
- 未驗：Linux、實繡。

# 2026-12-30 · 建議順序：線條末端露出的連接線 · claude/route-order

督導重現：從鋸齒末端接出去的短線露在藍底上，沒有擋到。原因是把末端當成圓頭。現在寬度只算兩側；圍成一圈但中間空的平針、逐針、平包針，也不再當成蓋得住。督導的三例都維持原順序，已加進 route_order_check.py，6 種改壞都抓到。44 份舊專案與自製圖形的建議和修改前相同。只驗估算，沒有重跑 DST；Linux、實繡未驗。

# 2026-12-30 · 尖角洞獨立驗收（604ea7a）

督導另以 76 種洞形量實際 DST：線跑進洞最深 0.87 降到 0.23 mm，跳針未增加，關閉後輸出與未開相同，37 份舊設計不變。很細長的菱形有 4 種為 0.21–0.23 mm，因此不可寫成「所有洞形都不超過 0.2 mm」。實繡未驗。
# 2026-12-30 · 建議繡的順序接上 Studio · claude/route-order

- 做完：「針路」選單加「建議繡的順序…」。先說會省多少（估算）、改哪幾件，按套用才改，一次 Ctrl+Z 全部復原；沒有更好的順序就直說。
- 新規則：新順序若多出同色、短於 3 mm、露在別的顏色上面的連接線，就維持原順序。
- Windows 實測：Ink/Stitch 真 DST 量到相距 2 mm 接著繡會在空隙留下紅線，隔著別件或相距 3.5 mm 沒有。7 份自製圖形改前改後，沒有變差、上下翻轉或露底。15 種改壞都抓到。
- 限制：連接線壓在布上（底下沒有別的顏色）不算在規則內。位置是估算，實際以 DST 為準。
- 未驗：Linux、實繡、真人看過問題視窗的樣子。

# 2026-12-29 · 物件順序建議 DST 實測 · claude/route-order

Windows 以 Ink/Stitch 3.3.0 量 11 份舊專案與 7 份自製圖形，改前改後各匯出一次。舊專案 8 份建議改，移動距離都縮短（最多 95.0→44.1 mm），跳針、剪線總數、換色不變；3 份維持原順序。自製圖形合併同色後換色減少，但同色中間要剪的線等量增加。沒有一份變差、上下翻轉或露底。起針點換位置時，自動起收點的填針與平包針會重排走法，不是逐針相同。關掉疊放限制的反例抓到翻轉。圓形、輪廓填法的估算偏樂觀（估 14.7，實測 37.6 mm）。重跑 `python -B -X utf8 route_order_check.py`、`python ../../control/quiet.py python -B -X utf8 route_order_dst.py`。介面未接，Linux、實繡未驗。
# 2026-12-30 · 多洞外框不橫越洞 · claude/holes-core

- 查核：新增、刪除、改點，整合版的 hole_ops.py 都已有，這條分支改用整合版的。整合版缺的是外框：九宮格、一排三洞描邊時，各有 2 筆跳針橫越洞。
- 做完：照洞的編號描會橫越時，才改照遠近重排；找不到完全不橫越的路，就維持原本的先後。沒有洞、一個洞的外框和原本相同。
- 只影響新產生的外框。總控同意更正 hole_ops_check.py 一條寫死先後的斷言，並加九宮格、一排三洞兩例，舊做法會失敗。
- 介面、Linux、實繡未驗。

# 2026-12-29 · 多個洞的底層 · claude/holes-core

- 做完：同一件可一個一個新增、替換、刪除洞（最多 20 個），拖點、加點、刪點可指定第幾個洞。多洞外框依遠近決定先後與起點，不依洞的編號，避開橫越洞的移動。
- Windows 實測：新增三個、刪中間、復原，其餘兩個不變。`holes_check.py` 含真 DST 通過，九宮格與一排三洞的圈間移動橫越洞 0 筆。37 份舊專案存檔、SVG、DST 與起點 0d6c6be 相同。既有檢查 42 支通過；另有 13 種故意改壞都抓得到。
- 沒跑：`desktop_check.py`、`annotate_console_check.py`、`commands_check.py`（需 Linux）。`bridge_check.py` 在舊版 7f5010d 就失敗，本次略過。
- 限制：洞太高時，有些排法仍須穿過一次。換色後由填針走到外框起點的那一筆由 Ink/Stitch 決定，未處理。
- 未驗：介面操作、Linux、實繡。


# 2026-12-30 · #623 尖角洞連接線

Studio 新增尖角洞時啟用原生外側連接，未改底針退距。舊 37 份 JSON、SVG 不變，隔離 GUI 復原與存檔重開通過。30 案回讀既有 Windows Ink/Stitch DST，菱形 0.6655→0.1664 mm，圓保持 0.1898 mm。舊移針模擬已移除。打樣規則不變，4 mm 上限測例仍有超限。新 CLI、督導覆驗、實繡未驗。

# 2026-12-29 · #499 洞邊診斷（14e5fe6）

Windows 由總控以 Ink/Stitch 產 30 案及 6 個對照，回讀 output/corners499。10 mm 菱形 0° 最大侵入 0.4534 mm，面針上限改 1 仍相同，去底針 0.2384、關閉兩層 underpath 0.1414，皆未清零。三角、圓另有端點入孔。設定 4 mm 實測最長 4.001–4.101 mm，打樣仍擋。洞間 1.5 mm 提醒已寫，畫面、修正、37 舊案與實繡未驗。
# 2026-12-29 · 工具圖示與毫米尺規 · claude/ui-parts

新增 icons.py（四個工具三種顏色、App 圖示）與 ruler.py，全部自己畫，不加套件。Windows 隔離桌面 icons_check.py、ruler_check.py 通過，100%、150% 截圖看過，11 種改壞都抓到。暫存副本把尺規接進 Studio 後，studio_actions、studio_ux、workspace、windows_dpi 四支檢查通過。正式 Studio 尚未接上，工作列圖示、Linux 未驗。

# 2026-12-29 · #482 Wilcom 交接

Windows 以 output 下獨立暫存目錄執行 wilcom_handoff_check.main() 通過。平包針與填針的每側補償列入 CSV 和 CHECK.md，零值不改舊包。三份舊包逐位元組相同，v3 兩洞禁止補償。漏寫補償、跳過驗證兩個反例均抓到。系統暫存目錄 WinError 5，外部重跑、Wilcom 欄位及實繡未驗。

# 2026-12-29 · #444 收縮補償與方向線量測

Windows 合成 DST 在方向線中點附近量得 S 形轉 15.35–21.76°、直角 25–32.28°、整圈 6–8.89°。原先量到開頭十針，不能代表局部轉角。平包針收縮補償實測每側等量外移，方填針設定 0.2、0.5 mm 時外移 0.4、0.7 mm，含孔會侵孔，已擋下。隔離 GUI、16 案回放、26 舊 SVG 通過。只加一側時 9.1 mm 反例失敗。完整外跑待總控，Linux、實繡未驗。

# 2026-12-29 · #345 平包針方向線

Windows 隔離桌面新增至 20 條、逐條刪除、成對建立、拖兩端通過。反向停用顛倒判定會失敗。4 份原專案另存、26 份 SVG、4 份既有 DST 回放一致。更正後角度見 #444。直角最大同側鄰距 0.600→1.118 mm。完整外跑待總控，Linux、實繡未驗。未提交。

# 2026-12-29 · #325 平包針預設值省略

Windows 隔離桌面 satin_storage_check.py 通過，新建、開關選項、存檔重開、舊預設、復原重做均符合。故意停用省略邏輯時第 22 行失敗。studio_check.py 原第 54 行通過，沙盒內第 100 行因 Ink/Stitch 快取受限未完成。26 份舊 SVG 一致。Linux、實繡未驗。

# 2026-12-29 · #293 平包針參數 · e917d0d

| 合成 | Windows | Linux | 實繡 |
|---|---|---|---|
| 15 mm 色帶雙底針並分割，160→628 針，最長 7.503→5.004 mm | 總控外跑、排針回讀。26 舊 SVG 基準及 4 舊 DST 相同。隔離桌面欄位通過，破壞沿邊參數被抓到 | 未驗 | 露底與收縮未驗 |

命令與參數見 02 README。沙盒內 Ink/Stitch 快取無法寫入。整合起訖點後需重跑。

# 2026-12-29 · 03 排針 #211 · b444e98

Windows 實測根目錄與 docs/ 離線回放符合 CSV，整合測試 5/5。合成 20,010 針的 repair 五次中位 0.255 秒，與基準逐位元組一致。未改引擎。本輪 CLI 重算、Linux、實繡未驗。

# 2026-12-29 · 03 排針 #132

| 合成 | Windows | Linux | 實繡 |
|---|---|---|---|
| 三色、badge/before、commands/unsafe、rungs/crossing 和 movement 改動區間最短均 0.3 mm，區間外指令位元組不變 | 離線 25/25，兩項移除防護反測均失敗；CLI 待總控重跑 | 未驗 | 斷線、堆線未驗 |

極短且夾在跳針間的測例最佳局部解 0.282843 mm。詳見 03 README，孔洞預檢不變。

# 2026-12-29 · 03 排針 #98 · 基準 f66d8f1

Studio 匯出後只對可確定的主人切角補針，保留原稽核。重跑方式見 03 README。

| 合成 | Windows | Linux | 實繡 |
|---|---|---|---|
| 三色切角 3→0，菱形、凹孔、兩孔、第二色、深切拒出、錯點回復通過 | Studio Python 離線 21/21，既有無孔 DST 回放逐位元組一致。CLI 快取資料庫無法開啟，重新產針未驗 | 未驗 | 短針、堆線及剪線未驗 |

# 2026-12-29 · 03 排針 #41、#47 · 基準 86df717

孔洞限主人，來源不明與未解決跨孔跳針仍擋。定位假設換色斷線。驗收命令見 03 README。

| 合成 | Windows | Linux | 實繡 |
|---|---|---|---|
| 主人切角 3→0，銅色 187 筆覆蓋、3 筆定位，原始拒出、診斷繞行後可打包 | 離線 15/15，反轉歸屬後測試失敗；CLI 未驗 | 未驗 | 剪線與浮線未驗 |

# 2026-12-29 · 03 排針 #21 · 基準 23ad6ce

只報告，不改打包。重跑命令與判定限制見 workstreams/03-routing/README.md。

| 合成 | Windows | Linux | 實繡 |
|---|---|---|---|
| CSV 重建 DST，繞行後全禁 187、允許第 2 色段 0，另有 3 跳 | 13/13 通過，停用剪線候選判定時 1 項如預期失敗 | 未驗 | 剪線、浮線、遮蔽未驗 |

此為舊規則紀錄，後續判定見 #47。

# 2026-12-27 · PN-00 完成／PN-01 部分完成 · v0.1.0

父任務 6b30e093-d5f0-83ee-b4fa-9c25b7b85107，未提供可驗證任務網址。空白起始，基準 300cb40，實作 d3c686c。main 與 pn01 皆保留，無遠端。僅做本機合成測試，未動 Wilcom、付費、聯絡或發布。

- reports/environment.txt 記錄 Debian 13、CPU 配額 2 核、8 GiB RAM、起始可用 7.5 GiB、版本。無 nvidia-smi，採 CPU。網路只驗證 PyPI DNS 及 loopback，未測依賴下載、對外影片或工作階段最長時限。使用預裝 Python 模組，requirements.txt 鎖定觀測版本，未另行乾淨安裝。
- 執行命令見 README。reports/browser.log 和 check.log 對應 example/ 的首次雙集實錄與 CLI。錄影中提示音皆約 1.307 秒，對話框 1.5／1.4 秒，欄位 2.7／2.6 秒。原片對話框 1.3 至 1.55 秒，數值 0.4 → 0.8 mm 於 2.5 秒，純測試值。
- 最終 reports/retest.log 瀏覽器替身 3 項通過、0 失敗（錯誤網址、單集、接播）。reports/recheck.log 四組通過、0 失敗（兩份錄影音畫、三種輸入與偏移、錯誤、續跑）。重測提示音 1.307 秒，對話框 1.4 秒、數值區域變更 2.6 秒。用像素差驗欄位，未辨字。續跑在集界停止，重跑與乾淨輸出逐檔一致，SQLite 比較查詢內容。
- 原生載入 1 項受阻。Chromium 啟動時未出現外掛，明確載入回覆管理政策禁止，見 reports/native-block.log。未更改政策。面板、媒體錄製及下載為實跑，分頁 API、儲存用替身。未驗原生跨頁、選擇器、長時背景、通宵、真人中文、OCR。無語音與 OCR 後端，輸出標 skipped。
- Bilibili 0／50 核對，未取得擷取授權，無課程知識結論。下一步先在允許的 Chrome 重測合成片（含停止續播與分頁分享），確認權利與本機模型後再驗 014、015、030，逐集查缺才擴大。後續階段未執行。

## 2026-12-27 PN-01 複測

基準 a44c543。已確認 Chromium 安裝封鎖政策。原生 3 項未測。既有錄影 CLI 四組通過，詳見 [Windows 檢查單](docs/PN-01-Windows-Chrome.md)、reports/replay.log 及 [EMB 參考索引](docs/EMB-reference-index.md)。

## 2026-12-27 · v0.2.0 多來源匯入

由 0bf6b61 建立 codex/pn01-sources。[來源核對紀錄與測試命令](knowledge/verification.md)。reports/sources.log 新增 4 組、reports/sources-regression.log 回歸 4 組，全部通過。54 筆登記，第一部 0/50 核看，1 張作者章節說明卡待驗證。未下載真實教材。下一步取得授權字幕後比對 014、015、030。不變更瀏覽器政策。

## 2026-12-27 · PN-03 v0.3.0

codex/pn03 從 Project-Needle-v0.2.0.bundle 的 56b46190c3a5645465fea2e76d29d88025abc926 分出，來源 SHA256 ed7ec80a4d09b06bac437c0bcab7201adc428d0f11efeae9844fea78df25f65d。自製夾具與編碼器，獨立驗證使用 PyPI pyembroidery 1.5.1（參照 DstReader 位元配置）。Python 3.12.14 Linux。

reports/pn03.log 記錄 README 重跑、逐針回讀、三段與線表順序、尺寸、拒絕孔洞、輸出逐位元組比對。只改 sun 行距，115 → 60 針，另兩段 81、62 針座標不變。reports/pn03-regression.log 記錄 python tests/check.py example/capture 和 python tests/sources_check.py。未重測瀏覽器、Windows 或機台，尚待試繡。

## 2026-12-27 · v0.4.0 Ink/Stitch

由 440fc7a 分出 codex/inkstitch。Linux 官方 3.3.0 CLI 實測及獨立回讀見 reports/ink.log。原圖與 sun 行距 0.5 → 1 mm 均為 50 × 50 mm、藍橙綠。PN-03 落針 258 → 203，Ink/Stitch 356 → 273。兩者各自的外框與山脊逐針不變。未驗證 GUI 操作、其他平台、其他圖案或機台，未寫 EMB，無量產判定。

## PN-03 獨立複核：量化後針步上限

基於 440fc7a 修正：0.2 mm 斜線原本可產生約 0.283 mm 針步，現在在 0.1 mm 格點量化後重查上限並僅細分超限段。執行 `python pn03/test_quantization.py -v`，4 項通過，原版前後各四個範例檔逐位元組不變。未做實機試繡或 EMB 驗證。

## v0.4.1 · codex/inkstitch

從 v0.4.0 (5f78023) 整合 PN-03-quantization.patch (04d8429，SHA256 9632f14db6e637942286f2904465d0aa41b053e5b2b1d95483e1d96858ca630f)。依 PN-03-quantization-test.md 複驗，手動合併狀態紀錄。新增 0.4 × 0.4 mm 斜線實際 DST 回讀，最長針步 0.282843 → 0.141421 mm，上限 0.2 mm。另掃描 49,284 組。8 個原型範例檔逐位元組一致，Ink/Stitch 3.3.0 Linux CLI 兩次逐針比對通過。見 reports/quantization.log。未實機試繡、未測 Windows、未寫入或驗證 EMB。

## desktop-tk（基準 5f78023）
新增獨立繁中 Tk 介面，見 DESKTOP.md 與 desktop.png。Debian 13 系統 Python + Xvfb 已跑 desktop_check.py，含選取、移動、參數、預覽、復原、存取及四檔比對。ink/check.py 夾具、pn03/check.py（pyembroidery 1.5.1）通過。未驗 Windows、原生對話框、實機繡製、即時 Ink/Stitch CLI 或平行量化修正。未改後端。

## v0.5.0 整合測試版
release-v0.5.0 自 d067400 合併 desktop-tk 201dfb9。保留影音、來源、CLI 及量化修正。僅整合與補文件。Windows 上手見 WINDOWS.md，實測摘要見 reports/v0.5.0.log。Debian 13 真實 Tk 視窗重跑儲存、重開與匯出四檔比對，截圖與原圖一致。量化 4 項、49,284 組掃描、DST 回讀、Ink/Stitch 離線夾具、來源索引、既有錄影及新 Chromium 本機雙集錄影回歸均通過。本次未重跑外部 CLI。測試替代原生對話框、Chrome API。未驗 Windows、真 Bilibili、實繡、EMB 或 AI，未啟用 Wilcom。

## 0.6.0-dev.1 ｜ 開發預覽
studio-preview 由 v0.5.0 43e1057 分出。見 STUDIO.md、coverage.json、COVERAGE.md、reports/studio.log。53 列中 16 列按限定範圍完成 Tk 實測，2 列僅後端，35 列未接入，不推估總體百分比。Linux Xvfb 從底圖、繪製及節點編輯到官方 CLI 輸出與逐點回讀通過，四段 402、28、57、97 點。原版桌面、PN-03、官方 CLI、影音與來源回歸通過。未驗 Windows、原生對話框、實機或真實課程，尚無 EMB 與 AI。本批未達大部分功能，不作正式交付。

## v0.6.0-dev.2 ｜ 曲線與單孔布章
從 ec0a6db 分出 studio-curves。Linux 實際 Tk 編輯、播放與官方 Ink/Stitch 3.3.0 匯出，位元獨立解碼。自製布章孔洞內部無落針，單改行距 0.45 → 0.65 mm 後填針 786 → 553，另三段逐點一致，色序未變。紀錄見 reports/badge.log、STUDIO.md、example/badge。53 列維持原 ID，17 項 UI 實測、2 項僅後端、34 項未接入。dev.1 v2 文件可重開。Studio、舊桌面、量化、官方 CLI、來源索引、影音與合成本機 Chromium 回歸通過。未驗實際尺寸、跳針、剪線。Windows 未驗，未實繡，未實作 EMB。開發預覽，非正式版。

## v0.6.0-dev.3 ｜ 打樣包
從 d686d24 建 studio-sample。新 sample-badge.json 修正早期切孔角及填針超設定值的選樣問題，保留舊檔。Linux 真實 GUI 輸出 ZIP，雙解碼核對 883 點，44 × 44 mm，4 色段、3 次換色、7 筆跳針，孔內無普通針步。詳見 SAMPLE.md 與 reports/sample.log。布章、Studio、舊桌面、量化、CLI、來源與錄影夾具回歸通過。實際跳剪、實物尺寸、Windows 與實繡未驗。未聯繫、未啟用 Wilcom、未製作 EMB。

## v0.6.0-dev.4 ｜ 六色製版開發預覽
studio-thread 從 865a0cb 分出。完成物件線色與獨立針位、手動針點、Zigzag、手動首尾鎖針和 Zigzag 起退鎖針分控。Linux Xvfb 真實 Tk 編輯舊版四色專案後新增兩段，官方 Ink/Stitch 3.3.0 重算，逐點核對原四段不變。六色 931 點、5 次換色、13 筆跳針。只改線材與針位不改 DST。參見 THREADS.md、reports/threads.log。53 個識別碼不變，21 項 UI 已驗，另 2 項僅後端、30 項未接入。測試品牌與色號為虛構。剪線、實體對色未知，Windows、實機、EMB 未驗，未啟動 Wilcom。

## v0.6.0-dev.5 ｜ 平包針方向與通用打樣檢查
studio-rungs 自 688de10 分出。三條方向線、固定間距與依中心線長度及目標週期換算。Linux Tk 修改同一曲線，雙軌與其他三段不變。DST 獨立回讀及非內建偏心方孔、雙菱形孔、穿孔針步、跳針與舊版回歸見 RUNGS.md 及 reports/rungs.log。53 列，22 列限定範圍 UI 已驗，2 列僅後端，29 列未接入。帶孔設計固定畫布原點，舊專案需重算。無跨布料門檻，剪線與實體線色未知。未驗 Windows、實繡與 EMB，未啟動 Wilcom。

## 0.6.0-dev.6 ｜ studio-advanced 自 7704b97
Linux Tk / Ink/Stitch 3.3.0 已測同一七邊形四種針法八次匯出、獨立逐點回讀、參數記憶與節點復原。53 列中 25 列具 UI 實測，2 列僅後端，26 列未接。帶孔輪廓版因第二段超限停止打包，圓形版成功，Ripple 拒絕帶孔。詳見 ADVANCED.md 和 reports/advanced.log。舊版 GUI、量化、短針、後端、來源和合成影音回歸通過。Windows、機台、實繡、實體線、剪線、EMB、AI 和真實 Bilibili 未驗。未啟用 Wilcom。

## 0.6.0-dev.7 ｜ studio-commands 自 d920f0c
Linux Tk 與 Ink/Stitch 3.3.0 實測榻榻米起終點、三次繡反向、物件後剪線意圖及色段移動清單。原版與修改版均產六檔打樣包，孔角反例被擋。獨立比對確認同路線開啟剪線只新增三筆往返跳針，實機結果未知。批次與 GUI 產生相同 DST。53 列中 26 列 UI 實測，2 列僅後端，25 列未接。舊版 GUI、量化、短針、進階針法、來源與合成影音回歸通過。未驗 Windows、實繡、實體線、EMB、AI 和真實 Bilibili。未啟動 Wilcom。見 COMMANDS.md 與 reports/commands.log。

## dev.7-win1 ｜ windows-launch 自 1ade417
只修 Windows 啟動、診斷與文件，製版程式及版本標題沿用 dev.7。Linux Xvfb 實測缺 pyembroidery 與 CLI 時兩個介面均可開啟，完整依賴下舊版 GUI、Studio 官方重算及打樣包、離線核對通過。見 reports/windows-launch.log。Windows cmd、3.12.10 實機、官方 Windows 安裝與 CLI 尚未驗證。未改使用者電腦。

## 0.6.0-dev.8 ｜ studio-production 自 3742707
Linux Tk 已實測兩個使用者自訂榻榻米預設關閉重開、同針法指定物件套用、拒絕錯誤針法與過期工作單。官方 3.3.0 DST 獨立回讀符合兩張單頁 A4 工作單，B 超設定並明示暫停生產。27 列 UI 實測，2 列僅後端，24 列未接。既有 GUI、量化、來源與合成影音回歸通過。保留 Windows 啟動腳本，Linux 缺後端時可開介面。Windows、實體列印、實繡、剪線、線材、EMB、AI 和真實 Bilibili 未驗。見 PRODUCTION.md 及 reports/production.log。

## 0.6.0-dev.9 ｜ studio-svg 自 35caf01
公制 SVG 限定子集轉可編輯物件，手動確認後依來源順序附加。Linux Tk、官方 3.3.0、雙色帆船拖點與重開、獨立回讀、打樣包、24 個拒絕案例及既有 GUI、量化、來源與合成影音回歸通過。53 列中 28 列 UI 實測、2 列僅後端、23 列未接。保留 Windows 啟動，Windows 實機、剪線、實繡、EMB、AI 與真實 Bilibili 未驗。詳見 SVG.md 與 reports/svg.log。

## 0.6.0-dev.10 ｜ studio-workspace 自 033e604
只改第一批 Studio 工作區，未變更引擎、檔案格式或 Windows 啟動腳本。Linux Tk 實測底圖、縮放平移、拖點復原、圖層選取、針法、預覽、直接匯出及既有 GUI 回歸。兩色帆船輸出 SVG 與 DST 各自等同 dev.9，獨立逐點回讀 267、44 針。見 WORKSPACE.md 和 reports/workspace.log。Windows 實機、高 DPI、原生對話框、印表機、機台剪線和實繡未驗。功能表維持原範圍。

## dev.10 整合候選：並行分工
參見 [執行樹](docs/EXECUTION.md)。合併候選包含單孔 SVG 匯入、孔邊稽核與來源群組成員檢視。原生 EMB 即日起列為獨立優先驗證，不以 53 項移植完成度阻擋。尚未合併到外部遠端。

### #22、#34 Windows DPI（95349e1）

Claude 在 2560×1600、144 DPI 實測 #22 字體清晰，但最小視窗有 9 個控制項受壓。#34 依 DPI 調整視窗、參數區與畫布留白。

| 合成 | Windows | Linux | 實繡 |
| --- | --- | --- | --- |
| 100%／150% 拖點、SVG 一致，150% 預設 2160×1486、最小 1470×930 | DPI 感知 0 → 1。圖層 3 項、SVG 含 24 項拒絕案例通過。Ink/Stitch 兩份 DST 逐位元組一致（3197 bytes） | 未驗 | 未驗 |

沙盒內以 runpy 在測試行程將 tempfile.TemporaryDirectory 換成 output 下的一般唯一目錄。Claude 在沙盒外以真視窗驗過：預設與最小尺寸均無裁切，12 支 GUI／CLI 回歸全部通過（步驟見 [05](workstreams/05-windows/README.md)）。跨螢幕縮放未驗。
## 2026-12-29 · Wilcom 交接包（codex/04-handoff）
自 main 95349e1 新增 `wilcom_handoff.py` 與 `wilcom_handoff_check.py`，把 Studio JSON 轉成 `clean.svg`、`objects.csv`、`CHECK.md`。Windows Python 3.12.10 實測晨嶺 3 物件、布章 4 物件（含 1 孔）、單物件矩形 1 物件，獨立解析後尺寸、物件數、順序、顏色、節點、曲線與孔洞相符，重跑逐位元組相同；其餘針法用自製夾具核對；10 個破壞反例與交叉雙軌都被抓到。產出在 `workstreams/04-emb/handoff`。未驗：Wilcom 匯入、轉換、行距換算、另存與重開 EMB。未改製版核心，未安裝 Wilcom。
## 2026-12-29｜01 教材 #44

Windows 文件檢查（95349e1）｜Python -B 以 csv 比對 50 個標題，8 張卡欄位通過，urllib 預設驗證查 15 個官方來源均 HTTP 200。合成、Linux、實繡未測。正式課程完整核看 0/50。下一步由 Claude 核對 workstreams/01-lesson/cards/README.md 的 12 題。

### #89 Windows 自動尋找 Ink/Stitch（78cd2a4）

合成查找與缺檔回呼 3/3 通過。Windows 清空 PATH、移除 CLI 和設定檔變數，改色晨嶺匯出後回讀 795 落針、三色段，與 QA 參考 DST 位元組一致。測試程序使用 output 下普通目錄替代沙盒受限的暫存目錄。Linux、檔案總管雙擊及實繡未驗。

### Studio 體驗修正 F1、F2（4597083 → codex/studio-ux）

- F1：預覽與編輯的位置一致，尺規、格線和底圖保留。沒有孔的設計，Ink/Stitch 會先置中再寫 DST，所以預覽同時多算一份原點固定的對照，以兩份實際落針相減取得中心。對照失敗只提醒，不擋匯出。
- F2：Ctrl+S 存回目前檔案，Ctrl+Shift+S 另存；標題顯示檔名與未存記號；關閉或開啟別的檔案時問「儲存／不儲存／取消」。先寫暫存檔再替換，失敗時原檔與內容都保留。

Windows 實測 `python -B studio_ux_check.py`（真視窗與 Ink/Stitch）：ridge、離中心且有寬度的 Zigzag、孔邊繞行，對位差都在 0.05 mm 內；ridge 的 DST 仍是 794aaa7c468b。五種故意改壞都會失敗。workspace、layers、studio、production、svg、commands、windows_cli、hole_detour、windows_dpi（含 --gui、--dst）檢查通過。未驗：Linux、系統選檔視窗的外觀、實繡。F3～F5 未做。

### #238 Studio 復原、提示與警告（aebdd4e）

| 合成 | Windows | Linux | 實繡 |
| --- | --- | --- | --- |
| 100%／150% 座標、拖點及 SVG 一致 | quiet.py 隔離桌面通過 studio_actions_check，含草稿復原及重做、輸入焦點、狀態列與稽核視窗選取第 2 件、匯出後保留警告。晨嶺 edited.json 直接經 SVG 及 Ink/Stitch 核對，SVG 與 DST 均和 QA 相同，795 落針 | 未驗 | 未驗 |

資料夾測試只核對開啟目標。studio_states_check 七個狀態檢查通過，結束時清理暫存目錄遇 WinError 5。由總控在沙盒外用 quiet.py 複驗含 GUI 和 CLI 的完整流程。

#250 隔離 Windows Tk 複驗：studio_actions_check.py 修前重現一次空白鍵兩次播放及 3.099999 誤顯示為 3.1，修後 exit 0。獨立建立空暫存目錄，未啟動 Tk、未開檔，列目錄及刪除均回 WinError 5，屬沙盒權限限制。總控外部複驗、Linux、實繡未驗。

#257 Windows 隔離桌面。Tk 模擬 96／144 DPI，預設與最小視窗修前警告使底欄 33→34／41→48 px，四案尺規均移動。修後底欄固定 34／48 px，警告及資料夾出現、消失時畫布尺寸與 22 個尺規座標不變，零裁切。studio_actions_check 通過。studio_ux_check 以 output 代暫存目錄，首次 Ink/Stitch 建快取遇 WinError 183，同目錄重跑通過，晨嶺對位差 0.046 mm，DST 不變。總控外部重跑未驗。

## 2026-12-29 · Wilcom 交接包補實測欄位（codex/04-handoff）
`CHECK.md` 新增「實測記錄」：預設樣式、可變針長開關、弦高、Min Length、實量相鄰列距。`objects.csv` 新增「預期 Wilcom 行距 mm（未驗）」與「實測要記」。Tatami 預期填兩倍，實機量過才定案。三個範例重產，獨立檢查與 15 個破壞反例通過。未驗：Wilcom 實機。

### #265 即時編輯、單一物件清單、描圖提示（81bf4f3）

| 合成 | Windows | Linux | 實繡 |
| --- | --- | --- | --- |
| 非連續 A／B／A 分組、白色色塊、無效輸入與連續調整已驗 | quiet.py 隔離桌面下 studio_inspector_check、studio_actions_check、studio_states_check、studio_ux_check、workspace_layers_check、workspace_check 通過。晨嶺對位差 0.046 mm，工作區 SVG／DST 逐位元組相同 | 未驗 | 未驗 |

獨立程序停用欄位同步、設計色顯示、白色塊邊框或描圖提示，新測試均失敗。沙盒內部分舊測試透過 output/inspector-265/run.py 將 TemporaryDirectory 換成 output 下獨立目錄。外部原生環境待總控重跑。

### #280 停用按鈕、警告與未確認欄位（138c44f）

Windows 隔離桌面實測：七種狀態按鈕對比達 4.5:1；白線色塊有框；兩件超標跳轉 1→3→1，略過共用段。六入口合成測試使用替代重算器追蹤實際送入值，合法 0.62 與非法 99 共 12/12 通過，換回舊關閉流程即失敗。另跑真實 Ink/Stitch，工作區 SVG／DST 與基準逐位元組相同，晨嶺對位差 0.046 mm。部分舊測試以 output 下的獨立目錄代替沙盒受限暫存目錄。總控外部重跑、Linux 及實繡未驗。

### 平包針可指定開始與結束（e917d0d → codex/satin-start）

沿用填針的 `commands` 格式與「定位與移動」視窗，平包針可選兩側任一節點。Ink/Stitch 3.3.0 本身支援，實測 11 種（平滑、方向線、中心底針、週期數、同點起訖）首末落針都在指定節點 0.12 mm 內。

| 合成 | Windows | Linux | 實繡 |
| --- | --- | --- | --- |
| 字母 i 接 l：固定頭尾 3 筆跳針 → 指定側邊 1 筆；自動本來就是 1 筆。尖葉接縫可落在左側或右側 | 37 份既有專案新舊匯出的 SVG、DST 逐位元組相同。quiet.py 下 satin_point_check 通過，六處改壞都會失敗。commands、route、studio_ux、sample、production、studio、rung、workspace、wilcom_handoff、studio_actions、studio_inspector 檢查通過 | 未驗 | 未驗 |

限制：只改後一件的開始，前一件不會跟著移，可能多跳一次；中段起針會多出 0.20 mm 的短針。bridge_check 在 Windows 預設編碼下失敗，改之前就如此。

### #307 平包針左右成對輸入（基準 e917d0d）
- 合成測資：折帶、波浪、葉片兩種點法得到相同 JSON、SVG 位元組。五種錯誤草稿均指出對次並擋下完成。
- Windows：隔離桌面新增檢查與六支回歸通過，故意改壞拆軌時測試失敗。命令與沙盒暫存設定見 02 README。
- Linux、實繡、總控外部重跑未驗。未改專案格式或產針，待總控驗收。
### #330 Windows（8a264bf）
隔離桌面 studio_inspector_check、satin_input_check 通過。合成驗證 03 幾何規則 12 案與模擬開關通過，本分支仍限 10 mm。總控合併後實際分割開關與存檔、Linux、實繡未驗。

### 太短的針會提醒（f8b2562 → codex/short-stitch）

短於 0.3 mm 的落針，平包針、平針等有一針就提醒；填針換行占該件超過 10% 才提醒；首尾固定針只計數。規則與統計見 [PRODUCTION.md](PRODUCTION.md)。

| 合成 | Windows | Linux | 實繡 |
| --- | --- | --- | --- |
| 界線、固定針、換色跳針、填針比例、同色分件 | 37 份既有專案新舊匯出的 SVG、DST、audit.json、threads.csv 逐位元組相同。quiet.py 下 short_stitch_check 通過，七處改壞都會失敗。actions、ux、route、pending、states、inspector、studio、production、workspace、layers、commands、thread、svg、satin 三支檢查通過 | 未驗 | 未驗 |

### 平包針介面六點（5a5a5b5 → codex/satin-ux）

1. 先點完整左側：途中不報錯、不畫色帶，節點只標順序，按完成才檢查。
2. 點法隨時可換，已點的點保留。成對點太寬時會提示可改點法。
3. 葉尖太窄時寫「尖端左右請隔開至少 0.4 mm，Ctrl+Z 退一點」，不動使用者的點。
4. 「定位與移動」可一起改前一件的結束，復原一次。
5. 節點叫「左 1」「右 1」，選到的在畫布標亮，視窗避開這些點。打樣包說明也改用同樣名稱。
6. 欄位統一叫「長針分割 mm（0 關閉）」。取消後復原、重做都帶回勾選。Wilcom 交接檔也改用「長針分割」。

| 合成 | Windows | Linux | 實繡 |
| --- | --- | --- | --- |
| satin_ux_check 六點通過，13 處改壞都失敗 | quiet.py 下另 25 支檢查通過（含 windows_cli_check）。37 份既有專案的 SVG、DST、audit.json、threads.csv 與 5a5a5b5 逐位元組相同。已看 100% 與最小視窗截圖 | 未驗 | 不改針路，未驗 |

satin_point_check 的下拉選項由「第一側 03」「第二側 05」改為「左 3」「右 5」，比對方式不變。其餘既有斷言未動。

### 畫中心線變平包針（e130da5 → codex/satin-center）

平包針第三種點法，寬度可事後一次改。用法、存檔欄位與限制見 [STUDIO.md](STUDIO.md)。

| 真的匯出後回讀 DST | 設定 | 平均 | 範圍 |
| --- | --- | --- | --- |
| 直線 | 4 mm | 4.00 | 4.00–4.00 |
| S 形 | 4 mm | 4.00 | 3.87–4.13 |
| 急彎（U 形） | 3 mm | 3.00 | 2.86–3.13 |

| 合成 | Windows | Linux | 實繡 |
| --- | --- | --- | --- |
| satin_center_check 通過，12 處改壞都失敗 | quiet.py 下另 30 支檢查通過（含 windows_cli_check）。37 份既有專案的存檔、SVG、DST、audit.json、threads.csv 與 e130da5 逐位元組相同；threads.txt 舊版連跑兩次本來就會不同，不列入 | 未驗 | 未驗 |

studio_geometry.simple 改成只比對範圍重疊的邊，4 萬個隨機圖形結果與原本一致。打樣包說明與 Wilcom 交接檔名稱已統一（另一個提交），只有 README.txt、objects.csv、CHECK.md 的文字變。

### 方向線操作與針的提醒（c90c391 → codex/satin-ux-2）

右欄改同一件時不再跳回頂端；點線就能選中和刪除；取代與清空的按鈕寫清楚；平包針超過 10 mm 也提醒；點提醒會在預覽圈出那一針；「定位與移動」改叫「起收針與移動」。用法見 [RUNGS.md](RUNGS.md)。

| 合成 | Windows | Linux | 實繡 |
| --- | --- | --- | --- |
| rung_ux_check 通過，15 處改壞都失敗。實測拉斜後最長 12.0 與 16.6 mm 會提醒，9.5 與剛好 10 mm 不提醒 | quiet.py 下另 31 支檢查通過（含 windows_cli_check）。37 份既有專案的存檔、SVG、DST、audit.json、threads.csv 與 c90c391 逐位元組相同 | 未驗 | 未驗 |

### 產生貼邊外框（fa5bf9a → codex/outline）

選一件就能描出外框，用法見 [STUDIO.md](STUDIO.md)。另修：刪掉方向線後連按 Delete 不會刪掉整件。

真的匯出後回讀 DST，針長 1.7 mm，平針與三次繡結果相同：

| 圖形 | 沿邊落針離輪廓最遠 | 頭尾差 | 線離轉角尖最遠 |
| --- | --- | --- | --- |
| 葉子 | 0.06 mm（葉尖收尾固定針 0.20） | 0.00 | 0.06 |
| S 形帶 | 0.06 mm（固定針 0.08） | 0.00 | 0.13 |
| 整圈 o（兩圈） | 0.07 mm | 0.00 | 0.09 |
| 含孔填針（兩圈） | 0.06 mm | 0.00 | 0.24 |

| 合成 | Windows | Linux | 實繡 |
| --- | --- | --- | --- |
| outline_check 通過，12 處改壞都失敗 | quiet.py 下另 32 支檢查通過（含 windows_cli_check）。37 份既有專案的存檔、SVG、DST、audit.json、threads.csv 與 fa5bf9a 逐位元組相同 | 未驗 | 未驗 |

### #445 多洞底層（9235397）
- 自製 2、3、7 洞與田字共 16 洞。Windows Ink/Stitch 實跑及獨立 DST 回讀，孔內落針、針步橫越皆零。七洞與田字修正 6、7 處，田字指令 1、2 是首針前定位，共涉孔 3 次。
- 37 份既有專案 JSON 序列化、SVG、DST 逐位元組相同。25 項回歸通過，故意忽略孔洞時新測試失敗。版本與介面交接見 02 README。
- 未驗總控外跑、介面、Linux、Wilcom 實機與實繡。

## #481 標註版（87a1b68 起）
Windows 隔離桌面通過圈選、箭頭、圖文、離線手動重送、專案隔離與 studio_actions_check。中控台副本驗證身分、去重與拒收假圖通過。Ink/Stitch 快取唯讀，studio_ux_check、workspace_check 待總控重跑。實際部署、使用者操作、Linux、實繡未驗。詳見 02 README。

### 長針預覽、疊在同色底上的提醒、加點刪點（9235397 → codex/edit-points）

用法與判斷方法見 [STUDIO.md](STUDIO.md) 和 [RUNGS.md](RUNGS.md)。

- 預覽：16.6 與 30 mm 的長針都畫成完整一針；同色兩件之間、剪線、換色仍斷線。
- 提醒：平包針疊在填針、輪廓、圓形底上，以及帶孔、半出界的底上，都說得出是第幾件太長；對不上時只說無法判斷。
- 加點刪點：隨機加刪 1153 次，每次都是合法物件，起收針座標不跑掉。直線上多一點，DST 逐位元組相同。曲線加點後形狀會動，實測中間約 0.2–0.7 mm。

| 合成 | Windows | Linux | 實繡 |
| --- | --- | --- | --- |
| long_preview、overlap、nodes 三支新檢查通過，29 處改壞都失敗 | quiet.py 下另 37 項檢查通過（含 windows_cli_check）。37 份既有專案的存檔、SVG、DST、預覽線段與提醒和 9235397 相同 | 未驗 | 未驗 |

外框驗收後修正：孔邊那圈從離外框起點最近的角起針（方洞四種起點換色後都能打包）；含孔又選同色會提示換色；看針路時按 Delete、復原後再按 Delete 都不會刪掉整件。加刪點可以指定第幾個洞，但多洞的介面還沒接。九處改壞都會失敗。

### 新版面：選單、四個大工具、選項列、新配色（第 2 批，claude/ui-restore）

- 顏色、字型、尺寸集中在 `theme.py`，選單在 `menus.py`，圖示在 `icons.py`，毫米尺規在 `ruler.py`。
- 選取只選物件；拖點、改方向線要用節點工具，畫完或按加點、加一條會自動切過去。平移後按鋼筆回來接著畫。
- 依定稿改了幾條舊檢查：灰字對比、使用中按鈕的樣子、步驟文字的位置、畫圖時物件清單留著、匯出選單改到檔案選單。

| 合成 | Windows | Linux | 實繡 |
| --- | --- | --- | --- |
| 新檢查 layout_check：100% 和 150%、預設和最小視窗，畫布不動、沒有被切掉；選單 37 項、快捷鍵逐個有效。16 處改壞都失敗 | quiet.py 下通過；37 份既有專案的存檔和 DST 與 7f5010d 相同。真實滑鼠未驗 | 未驗 | 未驗 |

### 鋼筆與換針法（第 3 批，claude/ui-restore）

- 鋼筆三種畫法：一般、平包針、逐針。一般畫法點回第一點變成色塊，否則是線。Enter、右鍵、點兩下都能完成；Backspace 退一點；Shift 不封閉。畫完停在鋼筆，右欄可立刻換針法。
- 線在平針、三次繡、鋸齒、平包針之間互換，點不變、一步復原，之後畫的線沿用。左右點的平包針和逐針不能換，會說原因。
- 新檢查 pen_tool_check；layout_check 加上選單刪除、平移後復原、按鈕改名。改壞的結果和未驗項目見提交後的回報。

### 右欄與物件清單（第 5 批，claude/ui-restore）

- 清單每列只寫色塊、編號、針法、名稱，名稱太長會縮短；顏色、針位和數值放在滑鼠提示。高度跟著件數，最少 4 列，最多右欄四成。有提醒的列底色變黃，色塊左邊有橘線。
- 右欄順序：設計色、間距與針長、底針、方向線、線材資料。線材資料平常收著，標題寫摘要。說明移到滑鼠提示。
- 新檢查 panel_check，在 96 和 144 dpi 各跑一次。

### 多個洞（第 4 批，claude/ui-restore）

- 「新增洞」加一個，不動原本的，最多 20 個。節點工具點洞的邊、洞裡或洞上的點都算選中，邊線變橘；右欄也能點「洞 1、洞 2…」，超過 6 個改下拉。
- 「刪除洞」和 Delete 只刪選中的洞；選中洞上的點時 Delete 只刪點。刪洞後再按 Delete 不會刪掉整件。
- 每個洞都能加點、刪點、拖點；產生外框會描到每個洞。
- 新檢查 hole_tool_check。

### 刪除只問一個函式（claude/ui-restore）

- `Studio.delete_target()` 決定現在會刪什麼、不能刪的原因；Delete 鍵、選單、按鈕、灰色狀態和提示都問它。看針路時一律不刪。
- 最後選的是點、線或洞，而它因任何原因不見了，Delete 就不刪整件；要重新點那件物件或清單才放行，點空白不算。刪整件時寫「已刪物件 N」。加點後，選中的洞跟著剛加的點。
- 新檢查 delete_check：預覽中／編輯中 × 選中什麼 × 六種刪法，各連按兩次。

### 輸入框的 Ctrl+Z 只管自己（claude/ui-restore）

- `textbox.py` 綁在輸入框的種類上，主畫面和小視窗的輸入框都適用，以後新增的也是。
- 標註視窗：游標在文字框時只退文字；畫完標註直接按 Ctrl+Z 會退標註。
- 新檢查 textbox_check：逐一試過全部輸入框；程式裡多了輸入框卻沒補檢查，也會失敗。

### #667 Studio 物件中介格式（beec667）
Windows 標準庫檢查 3/3 通過。合成九針法、37 份既有設計共 107 件，JSON 往返一致，四項反例均拒收。未驗 Linux、EMB 實際讀寫、Wilcom 與實繡。
