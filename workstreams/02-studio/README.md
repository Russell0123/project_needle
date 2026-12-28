# 02 Studio 操作介面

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
