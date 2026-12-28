# 資料流程與可信度

worker 開面板 → 正常瀏覽分頁 → DOM 目錄去重、排序、範圍選取 → 每 300 ms 讀播放器時間，按網址寫 chrome.storage.local，錯誤留 error。一般播放續前次時間並略過 ended，重新錄製則整集重來。只要播放器或網址異常就中止，播放完畢不表示下載成功。無背景保活。重新讀取同網址可恢復進度，已看完須清除外掛本機狀態才能一般重播。

授權的本機 video.captureStream 或選擇器 getDisplayMedia → MediaRecorder → 每集 WebM → 本機 CLI。後者要求 loopback 來源、Capture Handle、分頁及音軌，未能辨認同時開啟的兩個同名測試頁。請只開一個。錄影整集暫存記憶體，未針對長片最佳化。測試替身只在 tests/ 注入，不隨外掛載入。

FFprobe 記軌與來源起點，FFmpeg 轉單聲道 16 kHz WAV，10 Hz 解碼成 640×360，NumPy 比較綠色通道 20×20 區塊。至少 12 像素差值超過 36 留前後幀，另每 2 秒保留一張。Pillow 存 PNG。與 OpenCV 方案相同目的，未測純色差、極短事件及長片成本。時間為相對取樣格，非逐幀原始 PTS。audio_t = t − offset，負值代表音軌尚未開始。報表端點為估計，未檢查中途丟幀或靜音，gaps 空白不等於無缺漏。尚無模型執行器，SRT 留空，JSON 明標 skipped，Markdown 的推論與實證分欄留待人工查證。

以輸入描述與檔案雜湊判斷同一集，先完成暫存目錄再改名。重跑重建全冊 CSV 和 SQLite frames，主鍵為集號與秒數。中斷時全冊可能只有前幾集，須再跑完核對。每次使用獨立輸出，不與其他工作同時寫入。

## PN-03

原創合成山景。v1 JSON 是設計原稿，左上為零點、向右下為正，固定 50 × 50 mm。objects 陣列決定順序，每個唯一 id 對應一色段，即使相鄰同色也換段。色碼為 RGB 示意，DST 只記換色，配線依 CSV。SVG 的 rect 和 polyline 各自保留 id，邊界描線可能部分裁切。

STYLES 將 run 折線點列或 fill 矩形 [左,上,右,下] 轉為路徑與 SVG 節點。水平往返填針沿邊連接，pitch 0.1–5 mm，底部不足一行的餘量留白。拒絕 holes 和額外欄位，不支援任意多邊形填充。step 0.2–5 mm 為針步上限；量化後重新檢查，超限的分段再用格點細分。plan 全量重算各物件，中心化到 0.1 mm，dst 將段首跳針分割、第一點原地落針、反轉 Y、三進位編碼。ST 含跳針與換色，不含結束碼。改動相鄰端點可能改變段間跳針。

新增針法可登錄 STYLES。未來 AI 可提議 v1 資料經人工確認再走 plan。EMB 需另接合法物件讀寫器，應在量化前取原稿。本版沒有 AI、EMB、鎖針、剪線、底針、拉補償或機型檢查。限可信小型輸入。

## Ink/Stitch

測試環境為 Debian 13、Python 3.12.14、官方 Linux x86_64 v3.3.0。下載封裝 SHA256 162bc16bfb80f18e2343050ab03ddb1c3b39c654fbc868a4a742a28d42ff1c79，已核對 GitHub release digest。外部程式未隨附。官方[輸出模組](https://github.com/inkstitch/inkstitch/blob/v3.3.0/lib/extensions/output.py)標明 GPL-3.0-or-later，參見[授權全文](https://github.com/inkstitch/inkstitch/blob/v3.3.0/LICENSE)。僅透過子程序及檔案互通，未移植針法。若再散布後端須另檢視授權義務。

依[官方 CLI 範例](https://inkstitch.org/docs/command-line/)呼叫 inkstitch --extension=zip --format-dst=True --format-threadlist=True design.svg，從 stdout ZIP 同次取 DST 和線表。每次使用臨時 HOME 與 XDG_CONFIG_HOME，不沿用個人設定。參考 [SVG 版本](https://github.com/inkstitch/inkstitch/blob/v3.3.0/lib/update.py)、[線條](https://github.com/inkstitch/inkstitch/blob/v3.3.0/lib/elements/stroke.py)、[填針](https://github.com/inkstitch/inkstitch/blob/v3.3.0/lib/elements/fill_stitch.py)。保留 ID、順序與毫米 viewBox。虛線指定平針，矩形採 tatami_fill，step 對應平針長或填針最大長，pitch 對應行距。其餘使用官方預設，不強求相同針路。

ink/check.py 用標準庫獨立解析本夾具的 DST 位移、跳針、換色與終止碼，按三個幾何外框辨識段序。RGB 取自配套 Thread Order 或 CSV，DST 本身無 RGB。比較落針記錄，排除跳針、換色與終止。官方線表 Stitches 為 361、278，DST 標頭 ST 為 368、285，均不作落針計數。測試不依賴線表末尾 Thread Used 的排列。傳 CLI 路徑時會重跑兩個後端並逐針對照保存的結果。未傳時只檢查既有檔案。
