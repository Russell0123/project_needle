# 02 Studio 操作介面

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
