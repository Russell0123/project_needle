# SVG 與針路驗證｜D

任務檔案：`svg_import.py`、`route_audit.py`、`sample_pack.py`，少量 `studio.py` 通知共用；勿同時改動物件資料契約。單孔 SVG 匯入限明示 evenodd、兩封閉絕對 M/L/H/V 子路徑、內孔嚴格包含；曲線孔、多孔、交叉仍拒絕。Run: `python svg_limits_check.py`、`python route_check.py`、`python sample_check.py`。

每孔保留原始命中與座標，categories 依指令去重。依匯出順序核對色段，主人單獨成段侵孔（owner）或含主人的混合段侵孔（unknown）均擋。其他段為 overlay，只記錄，不以 RGB 或位置猜物件。三色例原始底色切角 3 筆仍擋，銅色 187 筆另列。

跨孔跳針（jump）逐筆標記。每色首針前為 initial，假設換色斷線，實機未驗。落針後僅在單物件色段且設計要求物件後剪線、最後落針後緊接三跳短折返（v、−2v、v，最大軸 0.2 mm）並於涉孔跳針前完成，才記 trim_requested。混合段缺物件邊界、只有折返或只有要求均記 unresolved 並擋。剪線意圖不保證實機剪斷。
