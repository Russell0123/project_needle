# Ink/Stitch 接線｜B

保留 Studio 物件、尺寸、針法與 SVG，重用 Ink/Stitch 3.3.0 排針。現有工作入口：`studio_core.py`、`studio_geometry.py`、`ink/export.py`；`INKSTITCH_CLI` 指官方可執行檔。執行 `python studio_dst_check.py`、`python route_check.py`，用不同方式回讀 DST，改一物件不影響其他色段。依 `STUDIO.md`、`WINDOWS.md` 裝測試依賴；Windows 尚未驗。對照 [Ink/Stitch 支援格式](https://inkstitch.org/docs/file-formats/)，沒有 EMB 輸出。不要為了補 Wilcom 格式重新實作已有針法。若 A 負對照確認下游只能看到針點，應改由 SVG／物件中介輸出，不從 DST 逆推全部製版設定。
