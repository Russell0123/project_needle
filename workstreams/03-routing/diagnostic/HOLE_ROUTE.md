# 精確孔邊繞行試驗 · fb89594

![轉角前後](reports/hole-route.svg)

以 Library 的 Studio-evenodd-hole-evidence.md 內原創 SVG 與 Studio-hole-preflight-results.txt 為基準。匯入後將第三色起點改到 (7,8)。保留 Ink/Stitch 3.3.0、原物件、原打樣拒出條件。僅在暫存區對 DST 作診斷後處理。沒有改 UI、剪線、正式匯出或機器原點。

## 重跑

在專案根目錄開啟 PowerShell，使用已裝好 studio-requirements.txt 的 Python 3.12。先用自製 CSV 的 before 列離線重建原始針流，驗證此處的歷史診斷算法（非現行短針引擎）。

```powershell
$py = if (Test-Path .\.studio\Scripts\python.exe) { (Resolve-Path .\.studio\Scripts\python.exe).Path } elseif (Test-Path ..\05-windows\.studio\Scripts\python.exe) { (Resolve-Path ..\05-windows\.studio\Scripts\python.exe).Path } else { 'python' }
$scriptPath = (Resolve-Path .\workstreams\03-routing\diagnostic\hole_route_check.py).Path
& $py -B $scriptPath --offline
if ($LASTEXITCODE) { throw '離線回放失敗' }
& $py -B -m unittest integration_hole_check -v
```

看到 PASS CSV 表示 output/routes.csv 逐列符合基準，僅忽略 CRLF 與 LF 差異。若要用 Ink/Stitch 3.3.0 重新產針，在同一 PowerShell 接著執行。已設 INKSTITCH_CLI 時沿用，否則使用本機工作樹上層的 tools。

```powershell
if (!$env:INKSTITCH_CLI) { $env:INKSTITCH_CLI = (Resolve-Path ..\..\tools\inkscape-profile\extensions\inkstitch\bin\inkstitch.exe -ErrorAction Stop).Path }
& $py -B $scriptPath
if ($LASTEXITCODE) { throw 'CLI 重算失敗' }
```

CSV 含每段落針與跳針，指令從 1 起含換色編號。50 mm 畫布左上原點，Y 向下。原孔嚴格內部 12 < X < 30、10 < Y < 26 mm。邊線可接觸，未縮孔。以 pyembroidery 1.5.1 取消跳針合併，逐筆比對原始位元解碼，另以有理數切分矩形獨立核對每筆相交。

|原指令|新指令|起點 → 新增孔角 → 原終點 mm|
|---|---|---|
|153|153、154|(29.7,10) → (30,10) → (30,10.3)|
|227|228、229|(12.1,26) → (12,26) → (10.3,24.4)|
|773|775、776|(30,10.3) → (30,10) → (29.8,10)|

|色段|落針前 → 後|孔內落點|穿入普通針步|涉孔跳針|
|---|---|---|---|---|
|深藍|1119 → 1122|0|3 → 0|1|
|銅|187 → 187|187|186|1|
|米|21 → 21|0|0|1|

## 失敗界線

以下為 fb89594 當時的結果。現行預檢以孔洞主人為準，原版仍拒出，診斷繞行後銅色列覆蓋、三跳列起始定位，暫存打樣包可產生。實繡未驗。

只試獨立首色填針、單一軸向矩形孔、0.1 mm 格點。保持原端點，僅在唯一可行角補一針。每段不超原 max 3 mm，每次繞行增長上限 extra_mm=0.2，最多 max_edits=3。新增段最短 0.1 mm，同一右上角重複落針，可能堆線。若端點在孔內、超長、無唯一解或超預算即停止。實測改為 0.1 mm 增量上限在 153 拒絕，最多 2 處在 773 拒絕。

深藍 #1 (25,25) → (14.5,29.5) 從孔內起跳，原點不變不可能完全不涉孔。銅 #1123 → #1126 及米 #1312 → #1315 也涉孔。全部跳針原樣保留，無法據此判定剪線。銅色為原圖疊色，仍按全域留空規則攔下。原版在 #153、繞行後在 #1128 拒出。兩次均無打樣包。交付僅為診斷資料，未實繡。
