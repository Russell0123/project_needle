# 02 Studio 操作介面

**接受標準**：一張代表圖可匯入、選物件、改輪廓／針法、預覽、復原及另存重開。Linux 介面通過不等於 Windows 驗收。

- 負責 `workspace_ui.py` 及介面測試；跨 `studio.py` 的變更先跟 03 對齊。開發看 [Studio 指南](../../STUDIO.md)／[圖層說明](../../docs/studio-layers/README.md)。
- 基準 fb89594 的 Linux 真 Tk：單孔 SVG、跨群組選物件、拖孔洞與外框、復原都已實測。圖層鎖定、復雜群組處理不是本輪完成。
- 在根目錄跑 `python -m unittest workspace_layers_check -v`；真 GUI 測試另見本線證據檔。
- **下一步**：在 Windows 跑 05 的晨嶺範例；遇到確實阻礙物件編輯的缺口再改。

- [真 Tk 驗收與畫面](evidence/ui-fb89594/README.md)
