# 03 Ink/Stitch、針路與 DST

## #623 排針（0a5906e）

studio_core、studio_geometry、studio 接原生連接設定。hole_offset_check.py 驗證舊 SVG、尖角分類、狀態復原與六份菱形 DST。

Studio 在榻榻米填針新增有尖角的洞時，自動勾選「連接線繞開洞」，可手動關閉。輪廓轉向至少 60°（含內凹）算尖角。設定作用於整件，新增圓洞保留原設定。舊檔開啟不變；關閉或刪光洞時省略 around_holes。洞距小於 1.5 mm 時右欄提醒。

開啟只在 SVG 指定 underpath 和 underlay_underpath 為 false，底針退距維持預設 0。#581 實測退距 0.6 mm 曾令圓、三角洞空隙增加約 0.16 mm，故不採用。原生設定在部分圓洞反而侵入 0.2162 mm，故不自動開。30 案依尖角分類回讀，菱形最深 0.6655→0.1664 mm，圓形維持 0.1898 mm。這是量測門檻，打樣仍會擋侵孔及超長針。未實繡。

```powershell
python -B -X utf8 hole_offset_check.py --replay
python -B ../../control/quiet.py ../05-windows/.studio/Scripts/python.exe -B -X utf8 hole_offset_check.py --gui
python -B ../../control/quiet.py ../05-windows/.studio/Scripts/python.exe -B -X utf8 hole_offset_check.py --cli
```

--replay 使用 output/corners581 的六份菱形對照（明設退距 0）；--cli 從正式 SVG 重新產生六份獨立 DST，每 0.01 mm 取樣，深度加 0.005 mm 誤差不得超過 0.2 mm。

## #499 排針（14e5fe6）

hole_corners_check.py 量五種孔、兩種尺寸與三角度的原始 DST、尖角距離、重複落針與打樣結果。先比較底針和連接線，再決定是否需要調整 hole_detour.py。Studio 僅提示洞間距。

Windows 由總控在 quiet.py 下分別執行 hole_corners_check.py 0 至 3，每批九案。回放用 `python -B -X utf8 hole_corners_check.py --measure`。原檔位於 output/corners499，各案僅改 replay 副本。前後三數依序為最大侵孔深度（每 0.01 mm 取樣，誤差約 0.005 mm）、左右尖端至最近落針的較大距離、整件同座標最多落針次數（含鎖針）。最後兩欄是涉孔攔截筆數及打樣結果。原始 30 案全部超過 4 mm 上限，方、凹角經既有繞行侵孔歸零；圓與三角有孔內端點，菱形跨角的繞行會超過既有增長限制。間隔 0.5、1、1.5、2 mm 均可輸出 SVG，前兩者有提示。

## #211 診斷入口與計時（基準 b444e98）

排針負責 diagnostic/HOLE_ROUTE.md 與 hole_route_check.py。依文件從根目錄及異地回放、比對 CSV。三色自製針流重複十組，每組補 674 針並跳回原點，30 物件、10 孔、20,010 針、30 處切角。只計 repair() 五次，0.250–0.279 秒，中位 0.255 秒，60,842 bytes 均與基準相同，未改引擎。

## #132 排針｜短針（接續 #98 未提交版）

hole_detour.py、hole_detour_check.py、rung_check.py。用下方回放驗證五例改動針步至少 0.3 mm、其他物件位元組相同。原步不足 0.6 mm 時優先挪動同段鄰點，無法達標時記錄局部最佳最短針長。最不確定的是轉角附近的可用針距。

局部搜尋限原轉角各軸 ±0.3 mm、鄰點移動最多 0.4 mm，前後各可納入一筆同物件連續普通針步。禁止跨跳針、換色或已修區間。每處 audit.json 的 detours 記 replaced 原指令閉區間及 min_mm，未達 0.3 mm 時取候選中最短針長最大的解。夾在跳針間的反例為 0.282843 mm。五例皆達 0.3 mm，原本已有的其他短針保留。Windows 回放 25/25，分別停用主人與輪廓檢查均被測試抓到。

## #98 排針｜主人切角修正（基準 f66d8f1）

負責 studio_core.render、hole_detour.py、hole_detour_check.py 及診斷入口。保留原 SVG 和 Ink/Stitch 排針，只在量化後嘗試短繞行。最不確定的是非格點孔角是否存在合格轉點。根目錄執行 `python -B -m unittest hole_detour_check integration_hole_check hole_route_regression_check hole_jump_audit_check -v`，要求三色、多孔、菱形、非首色、無孔及拒出反例通過。

使用含 pyembroidery 的 Studio Python 才能跑完整 render 回放。每個主人切角試孔頂點周圍 0.1 mm 格點，只加一針，增長最多 0.2 mm，限制在既有落針範圍與外輪廓內。多孔按每物件一孔處理。端點在孔內、沒有 max、混合來源、未解決跳針或無可行點時整檔保留原路徑，audit.json 的 detour_error 記原因。成功時 detours 記原指令、物件與轉點（相對原點，0.1 mm），重新回讀後才打包。短針、重複落針仍須實繡。

## #41、#47 物件局部孔洞（基準 86df717）

排針負責 route_audit、sample_pack 與離線回歸。沿用色段順序與 DST 解碼，驗證其他物件可覆蓋、主人及混合來源仍擋。剪線時序最不確定。重跑下列三組 unittest，另回讀既有合格範例。

主人或含主人混合段侵孔仍擋，其他段覆蓋列報。每色首次落針前為定位，換色剪線是假設，實機未驗。後續跨孔須核對[剪線時序](../../docs/preflight/README.md)。原始切角仍拒出，繞行後離線測試包可產生。

## #21 排針｜跨孔跳針唯讀報告（歷史基準）

基準 23ad6ce。負責 hole_jump_audit.py、hole_jump_audit_check.py。以現有 DST 解碼及開放內部相交判定比較兩案，不介入打包。最不確定的是機器是否剪線。

用法 `python -B hole_jump_audit.py design.dst "[[-13,-15],[5,-15],[5,1],[-13,1]]" --allow 2`。座標以 DST 起點為原點、mm、Y 向下，Studio 範例每軸減 25 mm。指定色依外部線表換成色段序號，從 1 起算。普通針步以指令去重，跳針另列。

緊鄰三個零跳或短折返 v、−2v、v（最大軸 0.2 mm）只作剪線候選。無候選不代表未剪。孔內共線重疊只代表幾何覆蓋。Windows 自製 CSV 回放兩案違規數分別 190→187、3→0，三跳均無候選、無共線覆蓋，色段起針錨點未知。實機未驗，仍拒出。

在根目錄執行 `python -B -m unittest integration_hole_check hole_route_regression_check hole_jump_audit_check -v`，驗證剪線候選、浮線、覆蓋、邊界、兩案計數與原有拒出。

**接受標準**：用官方 CLI 產針；獨立回讀 DST 的色序、尺寸、普通針步、跳針與孔洞，已知問題要擋試繡包。

- 負責 `ink/`、`route_audit.py`、`sample_pack.py`、`studio_geometry.py` 及相關測試。以 `python -m unittest integration_hole_check -v` 跑不需 CLI 的小測；設定 `INKSTITCH_CLI` 後跑 `python route_check.py`、`python sample_check.py`。
- [接線](../../docs/inkstitch-adapter/README.md)／[孔洞預檢](../../docs/preflight/README.md)。診斷分支 5962d76 把深藍底色切角 3→0，另兩色逐筆不變；仍有跨孔跳針與疊繡在孔內落針，原安全檢查保留。本線診斷不是整合版正式引擎的修正。
- **下一步**：在沙盒外重跑 CLI、commands_check.py 與 rung_check.py，實機驗剪線、堆線與浮線。

- [孔邊路由診斷](diagnostic/HOLE_ROUTE.md)｜[候選補丁，未併入引擎](Hole-route.patch)
