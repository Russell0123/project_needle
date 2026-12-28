# SVG 與針路驗證｜D

任務檔案：`svg_import.py`、`route_audit.py`、`sample_pack.py`，少量 `studio.py` 通知共用；勿同時改動物件資料契約。單孔 SVG 匯入限明示 evenodd、兩封閉絕對 M/L/H/V 子路徑、內孔嚴格包含；曲線孔、多孔、交叉仍拒絕。Run: `python svg_limits_check.py`、`python route_check.py`、`python sample_check.py`。

已知代表樣本：三色 1,327 針，匯入孔與手工孔的 DST 相同。底色精確孔邊有 3 筆縫線切角和 1 筆跳針；孔內縮 0.5 mm 區域無底色落針／縫線。試繡包擋不合格檔，稽核分開報座標與指令。這不是自動重跑路由，也不是精確孔邊已乾淨。疊色與跳針的審核需能區分故意覆蓋、剪線／浮線、不知原因的越界。
