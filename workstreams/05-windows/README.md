# 05 Windows 真圖驗收

**接受標準**：可從 Windows 啟動 Studio，開代表圖、改物件、另存、關閉重開、用本機 Ink/Stitch 重算與輸出 DST；產出用獨立讀取器核對。

- 規格：[Windows 啟動指南](../../WINDOWS.md)。先 `python -B check_windows.py`，再 `Start-Studio.cmd`。依賴先檢查，與 Wilcom 試用分開。
- 原創「晨嶺」代表圖在雲端已通過開檔、改色、重開、官方 CLI 匯出及回讀；795 落針、三色段。Windows 版實際啟動、對話框、高 DPI 與權限尚未驗。
- **下一步**：用驗收包的指令跑一次 Windows，保存命令與結果；過了才請使用者驗操作與外觀。實繡另需通過 03 的針路與打樣檢查。

- [PowerShell 驗收與結果](qa/QA/PROJECT_STATUS.md)

## #22、#34 Windows DPI（基準 95349e1）

05 負責 studio.py 啟動、workspace_ui.py 尺寸與 windows_dpi_check.py。根目錄以 .studio 的 Python 執行
`-B windows_dpi_check.py` 比對模擬 100%／150% 的拖點及 SVG，另加
`--dst` 用 INKSTITCH_CLI 比對 DST。沙盒外執行 `-B windows_dpi_check.py --gui`，
在目前螢幕檢查預設與最小視窗，兩次裁切清單均須空白。
回歸執行 `-m unittest workspace_layers_check` 和 `svg_limits_check.py`。

## #89 雙擊後匯出（基準 78cd2a4）

05 負責 studio_core.py 的 Windows CLI 探測及 windows_cli_check.py。
根目錄執行 `.\.studio\Scripts\python.exe -B -m unittest windows_cli_check -v`，
驗證搜尋順序、中文空白路徑及缺檔提示。沙盒外雙擊 Start-Studio.cmd，
開啟 workstreams/05-windows/qa/QA/ridge.json，匯出 DST 後確認 795 落針、三色段。

## #210 F3、F4（8acecab）

05 負責 studio.py、workspace_ui.py、選單呼叫測試與 studio_states_check.py。
根目錄用 .studio Python 跑 `-B studio_states_check.py` 驗五種狀態、選單和預覽點選，
再跑 `-B studio_ux_check.py`、`-B windows_dpi_check.py --gui --dst` 及原匯出回歸。
