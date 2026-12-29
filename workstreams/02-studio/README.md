# 02 Studio 操作介面

## #482 排針（87a1b68）

以 `python -B wilcom_handoff_check.py` 驗證 wilcom_handoff.py 的 CSV 與 CHECK.md 每側收縮補償、無補償舊包逐位元組一致及 v3 多洞拒絕補償。Wilcom 欄位對應未驗。

## #444 排針（9235397）

studio_core、studio_geometry 參數表與 pull_check.py 檢查每側補償、舊檔及寬度界線。satin_rungs_check 改量各方向線附近。

平包針與榻榻米填針的「每側收縮補償設定 mm」使用 Ink/Stitch 3.3.0 的 pull_compensation_mm，0 省略。平包針雙軌及指定方向線寬度加兩倍補償，超過 10 mm 需分割，超過 20 mm 拒絕。填針設定不保證等量外移，含孔拒絕非零值。未改輪廓。以下是測資，實際布料需試繡。

以同頁 quiet.py 命令改跑 pull_check.py 及 pull_check.py --gui。離線用 python -B pull_check.py output/先前的輸出目錄。設定 0、0.2、0.5 mm，直帶上下界距中心 2、2.2、2.5 mm，葉片 4、4.2、4.5 mm，方填針左右 10、10.4、10.7 mm。6 mm 方孔內落針 0、28、32。expand_mm 為整體擴張，0.5 也侵孔 33 針。短針對照 short_stitch_distance_mm 固定 0.5，short_stitch_inset 0→30，兩份各 236 針，108 點改變，直段也受影響。未接介面。

## #345 排針｜平包針方向線（f8b2562）

選平包針後按「加一條」，拖藍色方塊調兩端，依編號「刪除此條」。可保留 0–20 條。「用每一對當方向線」取代原線，開口首尾向內移一段的 5% 以穿過雙軌，閉環首尾重合只算一次。閉環須雙軌同向、內外相套，兩側最後一點各自重回起點。自動新增只試 63 個位置，失敗可先移動既有線。

在工作樹根目錄以 `python -B ../../control/quiet.py ../05-windows/.studio/Scripts/python.exe -B -X utf8 satin_rungs_check.py` 產生 DST，另加 `--gui` 測操作和舊檔另存。輸出為針數、連續兩步均達 2 mm 時隔一針的同側距離最小與最大值（mm）。每條調斜方向線取中點最近的五個長度至少 2 mm 的針步，前後同位置各五針，計算 25 組模 180° 的角差中位數再取絕對值。0 無線、1 內部對點、2 刻意調斜。調斜不保證鄰距更均勻。

studio_geometry.py、studio.py、satin_input.py 與 satin_rungs_check.py。沿用原 SVG 子路徑。先確認後端對不同條數及閉環的處理，回讀 S、直角、o 的針向及同側鄰距。以 quiet.py 執行 satin_rungs_check.py，檢查舊檔與新增、刪除、拖動及拒絕錯誤。

## #325 排針｜平包針舊檔相容（接續 #293，e917d0d）

studio_core.py 驗證後省略三個未啟用選項，畫面仍用完整預設。以 satin_storage_check.py 驗新建、關閉、存檔重開、套用舊預設及復原重做，另跑未修改的 studio_check.py。兩者均由 quiet.py 啟動。

## #293 平包針參數探測（排針，e917d0d）

Windows 在本工作樹用 `python -B ../../control/quiet.py ../05-windows/.studio/Scripts/python.exe -B satin_params_check.py`。加 `--replay output/satin-批次編號` 僅回讀，無法代替重新產針。測試用 30 × 15 mm 雙直軌，間距 0.4 mm。寬度 0.4–10 mm，超過 10 至 20 mm 須開啟分割。畫圖可勾「長針分割 7 mm」，完成後可調整。未分割 15 mm 僅作後端對照。雙底針案例扣除起收針與連接後，453 步面針為 5.000–5.004 mm。

Ink/Stitch 3.3.0 的 center_walk_underlay、contour_underlay、zigzag_underlay 是布林值。沿邊及鋸齒底針預設關。分割針長 0 關閉，Studio 可填 0.5–10 mm，寫入 max_stitch_length_mm，啟用鋸齒底針時同步寫 zigzag_underlay_max_stitch_length_mm。關閉時省略新增屬性。這是後端分割目標，不能推定所有針法及接線均受限。沒有照搬影片的最小針長 0.40 mm。

Windows DST 回讀（落針筆數含鎖針，忽略跳針）。原始 160 針，中心 186、沿邊 194、鋸齒 212，最長均 7.503 mm。面針設 7 mm 得 462 針、5.004 mm。加沿邊及鋸齒，僅設面針為 548 針、7.333 mm，底針同步分割後為 628 針、5.004 mm。首次接觸上下軌之前共 170 針（含連接），沿邊、鋸齒各距長邊 0.4、0.2 mm，端部可碰邊，無越界。實繡露底與縮率未驗。

**接受標準**：一張代表圖可匯入、選物件、改輪廓／針法、預覽、復原及另存重開。Linux 介面通過不等於 Windows 驗收。

- 負責 `workspace_ui.py` 及介面測試；跨 `studio.py` 的變更先跟 03 對齊。開發看 [Studio 指南](../../STUDIO.md)／[圖層說明](../../docs/studio-layers/README.md)。
- 基準 fb89594 的 Linux 真 Tk：單孔 SVG、跨群組選物件、拖孔洞與外框、復原都已實測。圖層鎖定、復雜群組處理不是本輪完成。
- 在根目錄跑 `python -m unittest workspace_layers_check -v`；真 GUI 測試另見本線證據檔。
- **下一步**：在 Windows 跑 05 的晨嶺範例；遇到確實阻礙物件編輯的缺口再改。

- [真 Tk 驗收與畫面](evidence/ui-fb89594/README.md)

## #307 平包針成對輸入（e917d0d）

02 Windows 負責 satin_input.py、studio.py、workspace_ui.py 和輸入測試，沿用現有雙軌文件與產針。
根目錄執行 `python ../../control/quiet.py .\.studio\Scripts\python.exe -B satin_input_check.py`。
以四對折帶、波浪、葉片比對兩種點法的 JSON 與 SVG 位元組，檢查草稿、錯誤對號、輸入偏好及完成條件。所有視窗回歸沿用 quiet.py 隔離。
Windows 隔離桌面實測 satin_input_check.py 通過。獨立程序強制把成對點按分側順序拆軌，連線座標斷言第 55 行如預期失敗。另跑 studio_actions_check、studio_states_check、studio_inspector_check、studio_pending_check、workspace_check、studio_check 均 exit 0。沙盒回歸以 output/inspector-265/run.py 代管暫存目錄、設定與快取，命令為 `python ../../control/quiet.py .\.studio\Scripts\python.exe -B -X utf8 output/inspector-265/run.py <檢查.py>`，TMP、APPDATA、LOCALAPPDATA、HOME、USERPROFILE、TEMP、XDG_CONFIG_HOME、XDG_CACHE_HOME 均指向該 run.py 所在的絕對目錄。待總控外部重跑，Linux、實繡未驗。
### #330（8a264bf）Windows 負責 studio_inspector_check.py 假時鐘及 satin_input.py 共用幾何驗證。沿用上述 quiet.py 分別跑 studio_inspector_check.py、satin_input_check.py，驗一秒內外復原步數及分割寬度。
Windows 隔離實測兩支 exit 0，0.99 秒一步、1.01 秒兩步。草稿逐對呼叫 studio_geometry.check_geometry。本機 output/test330.py 唯讀載入 03 版並模擬勾選，0.38、0.4、10、15、20、20.1 mm 各測開關均通過。整合後重跑 satin_input_check.py 應另見 PASS integrated wide draft。
### #445 Windows 多洞底層（9235397）負責幾何、格式、匯入、產針、稽核、交接。用 quiet.py 跑 multi_hole_check.py，逐洞回讀及比對舊檔。

#### #445 格式及介面交接
零洞不寫欄位，單洞仍用 hole。只要有物件含 2–20 洞，該物件用 holes 陣列，整份專案用 v3，舊版 validate 會拒開，避免漏掉洞。移除最後一組多洞後回 v2。SVG 支援 evenodd 實色封閉折線，取面積最大的圈為外框，拒絕分離外框、相交及巢狀。孔間至少一格 DST（0.1 mm），這是幾何門檻，實繡未驗。fill_ratio 是扣除所有孔的淨面積除以外框面積。
- studio.py:499–508 新增、取代、刪除請用 studio_geometry.holes(obj) 讀取，複製後改指定孔，再呼叫 execute(doc, "holes", index=i, holes=rings)，勿直接改原陣列。舊單孔命令拒絕覆寫多孔。
- studio.py:1120、1250–1273 逐洞畫空白、命中與拖曳，記錄孔索引與孔內節點索引。多洞變更整組送回上述命令，避免使用舊 node 路徑。
- workspace_ui.py:286、352 更新提示、選孔和移除可用性。outline_panel.py:64–65 用 holes(obj) 決定是否可連孔描邊。
- studio.py:697 依 object 和 hole_index（均從 1 起算）列檢查與定位。讀檔、匯入、預覽、復原及另存重開需整合複驗。
Windows 重跑 `python ../../control/quiet.py .\.studio\Scripts\python.exe -B -X utf8 multi_hole_check.py`。本機沿用 #307 暫存包裝器，依序跑 output/legacy445.py old（9235397 根目錄模組副本）、output/legacy445.py、multi_hole_check.py、output/reg445.py，全部 exit 0。追加獨立矩形線段核對後用 --replay output/multi-3388470b608a4590aee941e35bea3bf7 通過。

## #481 標註版｜codex/annotate，基準 87a1b68
GPT 負責 review_feedback.py、Studio 入口、Start-Review.cmd、annotate/console.patch、annotate_check.py。驗收以 quiet.py 跑 annotate_check.py，確認只擷取本視窗、設計不變、離線保留與手動重送，再跑 studio_ux_check、studio_actions_check、workspace_check。只接測試伺服器。

### #481 交付與驗收
總控先在 control 審查並用 git apply --check 檢查 annotate/console.patch，再套用並重啟。中控台 Python 須已有 Pillow。圖片只留 room/images/，補丁已排除 Git，文字、版本、選取摘要與圖名仍按原訊息規則同步。標註只供溝通，沿用中控台本機使用者身分，不是授權依據。
把驗收過的完整程式副本放在 work/review，備妥該目錄獨立 .studio（含 Pillow、pyembroidery），保留 private，更新時不要覆蓋它。從 work/review 或同層工作樹雙擊 Start-Review.cmd，指向固定副本，使用 pythonw。按標註或 F8，確認圖中沒有私人資料再送出。中控台未開時保留 private/annotations，重開標註後按重送最早一筆。專案放 private/projects，暫存放 private/temp。
Windows 在 work/gpt 以 python ../../control/quiet.py ../05-windows/.studio/Scripts/python.exe -B -X utf8 annotate_check.py 驗證。相同方式跑 studio_actions_check.py、studio_ux_check.py、workspace_check.py。套用補丁前執行 python -B annotate_console_check.py，只在 output 建副本與隨機本機測試埠。
本輪用 output/wrap.py 替代受限暫存目錄。標註、離線、存檔隔離、控制台副本、actions 通過，故意漏畫標註觸發像素斷言。ux 和 workspace 受 Ink/Stitch 快取唯讀阻擋，待外部複驗。實際部署、瀏覽器呈現及使用者操作未驗。
