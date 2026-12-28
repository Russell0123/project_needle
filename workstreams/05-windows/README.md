# 05 Windows 真圖驗收

**接受標準**：可從 Windows 啟動 Studio，開代表圖、改物件、另存、關閉重開、用本機 Ink/Stitch 重算與輸出 DST；產出用獨立讀取器核對。

- 規格：[Windows 啟動指南](../../WINDOWS.md)。先 `python -B check_windows.py`，再 `Start-Studio.cmd`。依賴先檢查，與 Wilcom 試用分開。
- 原創「晨嶺」代表圖在雲端已通過開檔、改色、重開、官方 CLI 匯出及回讀；795 落針、三色段。Windows 版實際啟動、對話框、高 DPI 與權限尚未驗。
- **下一步**：用驗收包的指令跑一次 Windows，保存命令與結果；過了才請使用者驗操作與外觀。實繡另需通過 03 的針路與打樣檢查。

- [PowerShell 驗收與結果](qa/QA/PROJECT_STATUS.md)
