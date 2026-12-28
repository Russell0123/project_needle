# 六色布章 ｜ Studio v0.6.0-dev.4

依 [啟動說明](STUDIO.md) 安裝，開啟 **thread-badge.json**，按「重算預覽」。可直接在右欄改線品牌、色號與上機針位，再按「套用」與「另存」。測試甲、測試乙和所有線號及針位均為虛構測試值，未經實體核對。原四色試繡專案仍為 sample-badge.json。

![六色編輯](threads-edit.png)

## 從舊版專案重做

1. 用「開啟」讀取 sample-badge.json。依原繡製順序設定四個物件，範例品牌為測試甲、代碼 T01 至 T04，指定針位依次為 3、1、4、2。品牌、色號和針位都可留空。
2. 按「＋Zigzag」，點 (13,12)、(37,12) mm，完成後設計色選 #0077AA，寬度 1.6 mm、同側峰距 2 mm，開啟起針與退針鎖針。指定測試乙、Z05、針位 6。畫布顯示中心路徑，實際交錯落針請看重算預覽。
3. 按「＋手動針點」，由右至左點 (34,44)、(31,43)、(28,44)、(25,43)、(22,44)、(19,43)、(16,44)，完成。指定 #67509A、測試乙、M06、針位 8。預設無鎖針，開啟「首尾鎖針」後重算。手動點不支援平滑。過短或過長針距可能被匯出器處理，須回讀。
4. 「匯出 DST」同時寫出官方 threads.txt 和工作用 threads.csv。「打樣包」也帶有相同 CSV。用試算表開啟時請將色號欄設為文字以保留前導零。重算後才匯出，打樣包可自動重算。

![六色預覽](threads-preview.png)

## 線表與格式

設計 RGB 決定 SVG 顏色。DST 只提供換色指令，顏色順序另取官方線表並與專案逐段比對。相鄰同 RGB 併入同一段，品牌、色號和針位取該段非空指定值，互相矛盾時停止產生線表。非相鄰同色可分別指定。欄位僅作上機備註，不會自動配置機器。不同色段可重用同一針位，上機前需人工確認換線、針數及現有線材。

沿用 Studio v2，舊物件沒有 thread 時欄位為空。add 和 set 命令支援可選的 thread，內含字串 brand、code、needle。set 只改列出的欄位，空字串清除。針位允許 1 至 999，這是表單範圍，不代表機台能力。舊版無法識別新增針法。線表匯出加入針位、實體對色及機台核對欄，原色段、RGB、點數、最長針步、品牌及色號仍為前六欄。

依 Ink/Stitch 3.3.0 [走線實作](https://github.com/inkstitch/inkstitch/blob/v3.3.0/lib/elements/stroke.py)與[鎖針設定](https://github.com/inkstitch/inkstitch/blob/v3.3.0/lib/elements/element.py) 接線。manual 使用 manual_stitch，lock 控制強制首尾鎖針。zigzag 使用 zigzag_stitch，width 對應 SVG 線寬，peak 對應 zigzag_spacing_mm，tie_in、tie_out 組合對應 ties 0 至 3。Zigzag 為普通鋸齒走線，未實作 Zigzag Satin。鎖針只驗這兩種新增針法的獨立色段，未驗所有共色銜接情況。

## 實測證據

Linux Tk + 官方 CLI 3.3.0。設好 INKSTITCH_CLI 後執行 python thread_check.py。無桌面可加 xvfb-run -a。加 --capture 另需 ImageMagick import，會更新畫面、專案、example/threads 與 output/Needle-Threads.zip。測試由 Tk 事件畫出兩條路徑、操作欄位及勾選框，檔案和資料夾選擇器以測試路徑替代。見 [重跑紀錄](reports/threads.log)。

|驗證|回讀結果|
|---|---|
|原四段|77、567、188、51 個落針點，座標逐點不變|
|手動針點|關閉鎖針時 7 點逐點符合，開啟後 15 點|
|Zigzag|不鎖 25 點、只鎖起點或終點各 29 點、首尾鎖 33 點，另測 2 mm 寬、3 mm 峰距為 17 點|
|只改上機資料|CSV 更新，DST 位元組不變|
|六色首尾鎖版本|44 × 44 mm，931 個普通針步，5 次換色，13 筆跳針，最長普通針步 3.162278 mm|
|中心孔|普通針步無落針或線段進入，僅起始第 1 筆跳針由孔中心向外移動，邊界除外|

[獨立解碼報告](example/threads/audit.json) 含每筆跳針向量，色序見 [線表](example/threads/threads.csv)。剪線及實體色澤皆未知。未驗 Windows、實繡或 EMB，未啟動 Wilcom。

重跑比較的 DST、CSV、SVG、專案與核對報告完全一致。官方 threads.txt 的 Thread Order 是繡製順序，兩次相同。Thread Used 只是用色清單，其排列會變。官方 TXT 摘要 942 與獨立計數 931 口徑不同，本文只計 DST 普通針步，另列跳針與換色。
