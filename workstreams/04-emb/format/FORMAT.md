# #666 針跡對照與物件驗收

## 已驗證｜Windows 本機樣本

在專案根目錄執行。EMB_SAMPLES 指向唯讀樣本根目錄，亦可用第一個位置參數傳入。所有 CSV 只留本機 output/emb-reference，請勿提交。

```powershell
$d = 'workstreams/04-emb/format'
$py = '../05-windows/.studio/Scripts/python.exe'
& $py -B "$d/emb_reference.py"
& $py -B "$d/emb_reference_check.py"
python -B "$d/emb_conformance_check.py"
python -B "$d/emb_conformance.py" rectangle
python -B "$d/emb_conformance.py" rectangle output/readback.json
```

最後一行需未來讀取器提供 JSON。測試本身不依賴該檔。

| 設計 | 同名配對 | 尺寸與色段合格 | 另達逐針 99% | 推薦對照（100%） |
|---|---:|---:|---:|---|
| random1 |496|325|72|Wilcom DST/TBF，30 針|
| random2 |378|187|68|Wilcom DST/TBF，30 針|
| random3 |378|301|68|Wilcom DST/TBF，30 針|
| scene |351|301|54|Wilcom DST/TBF，125 針|
| spiralbox |378|303|44|spiralbox-ew.DST.dst / spiralbox-ew.pes，79 針|

- 已驗證上述五組共 PES 73、DST 25、TBF 10、EXP 35 份，以 pyembroidery 讀取。files.csv 的 design 取檔名第一個連字號之前的小寫字串，file 為相對路徑。同設計歸屬依命名推測。
- 已驗證工具計算規則，非 EMB 欄位。以普通落針外框左上為原點，X 向右、Y 向下，解碼座標除 10 得 mm。width、height 為落針跨度。stitches 含重複落針。blocks 只計有落針的色段，以 COLOR_CHANGE 或 NEEDLE_SET 分段。jumps 計解碼後 JUMP 指令，並非浮線數。未驗實際線色。
- pairs.csv 的 pair 對應 stitches.csv。dw、dh 是寬高絕對差，兩者均 ≤0.2 mm 且色段數一致列入 reliable.csv。逐針以一開始的序號對齊，dx、dy 是右減左，distance 是歐氏距離。status 明列缺針或色段差異。within_01 計同色段編號且距離 ≤0.1 mm 的針，total 取較長序列，missing 為針數差絕對值。match_pct 達 99% 且尺寸色段合格列入 matched.csv，含同格式配對。
- 已驗證反例：spiralbox-wilcom.DST 和 SPIRALBOX-WILCOM.TBF 同為 36.3×36.2 mm、16 段，但 80 對 79 針，按序吻合 0/80。不做自動位移配對。

## 自製驗收契約｜非 EMB 檔案規格

expected() 回傳四案。rectangle 為 30×20 mm Tatami；two_colors 為左右各 15×20 mm；hole 為同一大矩形中央留 10×8 mm；satin 為 30×4 mm 雙軌。各案間距 0.40 mm、無底針。尺寸、物件數、輪廓、軌道、洞、顏色與順序以輸出的 JSON 為準。compare(case, actual) 回傳差異路徑，空清單通過。CLI 差異退出碼 1。

推測針數 estimated_stitches 依 50 行、每行每段長度除 4 mm 向上取整，分別為 400、400、360；平包針 75 週期各兩針共 150。這是契約估值，不可將實際重算針數當成這個欄位。未驗鎖針、連接、實際 EMB 讀寫及 Wilcom 編輯性。已驗證逐欄破壞 77 個數值、15 個其他值，均拒絕。
