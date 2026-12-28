# 03 Ink/Stitch、針路與 DST

**接受標準**：用官方 CLI 產針；獨立回讀 DST 的色序、尺寸、普通針步、跳針與孔洞，已知問題要擋試繡包。

- 負責 `ink/`、`route_audit.py`、`sample_pack.py`、`studio_geometry.py` 及相關測試。以 `python -m unittest integration_hole_check -v` 跑不需 CLI 的小測；設定 `INKSTITCH_CLI` 後跑 `python route_check.py`、`python sample_check.py`。
- [接線](../../docs/inkstitch-adapter/README.md)／[孔洞預檢](../../docs/preflight/README.md)。診斷分支 5962d76 把深藍底色切角 3→0，另兩色逐筆不變；仍有跨孔跳針與疊繡在孔內落針，原安全檢查保留。本線診斷不是整合版正式引擎的修正。
- **下一步**：先按圖層決定孔洞是否允許別色疊繡，再驗跨孔跳針、剪線與實際針路；未通過不送打樣。

- [孔邊路由診斷](diagnostic/HOLE_ROUTE.md)｜[候選補丁，未併入引擎](Hole-route.patch)
