# 03 Ink/Stitch、針路與 DST

## #21 排針｜跨孔跳針唯讀報告

基準 23ad6ce。負責 hole_jump_audit.py、hole_jump_audit_check.py。以現有 DST 解碼及開放內部相交判定比較兩案，不介入打包。最不確定的是機器是否剪線。

用法 `python -B hole_jump_audit.py design.dst "[[-13,-15],[5,-15],[5,1],[-13,1]]" --allow 2`。座標以 DST 起點為原點、mm、Y 向下，Studio 範例每軸減 25 mm。指定色依外部線表換成色段序號，從 1 起算。普通針步以指令去重，跳針另列。

緊鄰三個零跳或短折返 v、−2v、v（最大軸 0.2 mm）只作剪線候選。無候選不代表未剪。孔內共線重疊只代表幾何覆蓋。Windows 自製 CSV 回放兩案違規數分別 190→187、3→0，三跳均無候選、無共線覆蓋，色段起針錨點未知。實機未驗，仍拒出。

在根目錄執行 `python -B -m unittest integration_hole_check hole_route_regression_check hole_jump_audit_check -v`，驗證剪線候選、浮線、覆蓋、邊界、兩案計數與原有拒出。

**接受標準**：用官方 CLI 產針；獨立回讀 DST 的色序、尺寸、普通針步、跳針與孔洞，已知問題要擋試繡包。

- 負責 `ink/`、`route_audit.py`、`sample_pack.py`、`studio_geometry.py` 及相關測試。以 `python -m unittest integration_hole_check -v` 跑不需 CLI 的小測；設定 `INKSTITCH_CLI` 後跑 `python route_check.py`、`python sample_check.py`。
- [接線](../../docs/inkstitch-adapter/README.md)／[孔洞預檢](../../docs/preflight/README.md)。診斷分支 5962d76 把深藍底色切角 3→0，另兩色逐筆不變；仍有跨孔跳針與疊繡在孔內落針，原安全檢查保留。本線診斷不是整合版正式引擎的修正。
- **下一步**：先按圖層決定孔洞是否允許別色疊繡，再驗跨孔跳針、剪線與實際針路；未通過不送打樣。

- [孔邊路由診斷](diagnostic/HOLE_ROUTE.md)｜[候選補丁，未併入引擎](Hole-route.patch)
