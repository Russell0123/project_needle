# EMB Contents｜15 份公開樣本的可重現觀察

結論：這批 Contents 不足以從已識別欄位還原設計。六組 random1 和 random3 配對的差異全部集中在同一個疑似時間欄。未取得物件、顏色、行距或針跡的可靠對應。不要用這批資料宣稱能寫 EMB。

## 範圍與重跑

在本目錄將 EMB_SAMPLES 設為樣本根目錄，或在每條指令末尾給樣本根目錄。後兩條使用已裝 pyembroidery 的 Python。清冊只存相對檔名及量測資料。DesignDocument 僅列大小與 SHA-256。

    python -B emb_inventory.py
    python -B emb_inventory_check.py
    python -B emb_contents.py
    python -B emb_contents_check.py

已驗證：random1、random3 各六份，另有 random2、scene、spiralbox 各一份無後綴。版本標記僅據檔名，不推定 Wilcom 版本。references 是設計名前綴相符的候選檔，數字只對照同名 -wilcom.DST 和 -wilcom.TBF。讀取器只涵蓋本組小型平面 CFB，沒有外部 DIFAT 支援。

## 區段與欄位

已驗證（全部 15 份，inventory 與 layout）：Contents 開頭 4 bytes 為小端解壓長度，後接一個 zlib 流，無尾隨資料。以下為解壓後零起算位移，右端不含。H[n] 是位移 4n 的小端 uint32。

|區段|已驗證的結構|語意限制|
|---|---|---|
|0–116|H[0] 為 0x193866de，H[1] 為 116，H[2] 等於總長。H[3]、H[4] 相等且對應 AUX_INFO[5:9]|推測為格式識別值，未核對版本名稱|
|116–119|固定 20 30 20（hex）|未知|
|119–H[19]|長 H[10]，17 或 18 bytes|未知|
|H[19]–H[11]|固定 531 bytes，首四位元組為後續長度 527，按下述樹規則恰好讀完。相對 +44 有 Melco 字串，+75 有 8 bytes|推測為環境設定與時間，不能據此認定機型|
|H[11]–H[20]|長 H[12]，首 byte 是 N，接 N 筆 9 bytes，每筆 +5 的 uint32 依次為 0 至 N−1，尾 30 bytes|推測是索引，未驗證為色表|
|H[20]–H[23]|15 bytes，全部相同|每三個一組的語意未驗證|
|H[23]–H[14]|前 4 bytes 之後是另一棵長度前綴樹，恰好到 H[14]|內容用途未知|
|H[14] 起及尾段|H[14] 等於 H[17]，以 H[15] 作候選段長，工具列出兩側能完整解析的樹起訖|分界用途及樹間空隙未知，不能視為物件記錄|

已驗證的解析規則（前兩棵樹）：每筆 12 bytes 表頭，前 6 bytes 當不透明鍵，+6 為 uint16 類型，+8 為 uint32 數量。類型 6 遞迴讀指定筆數，1、2、3、4、5 按每單位 4、4、8、1、2 bytes 前進。型別名稱未定。後段 trees 搜尋長度可閉合的候選樹，表中數量為 random1，不能排除巧合。未列欄位均未知。

|檔名標記|解壓長度|N|H[14]|候選尾段起點|兩段候選樹數|
|---|---:|---:|---:|---:|---|
|e2006|11578|66|1388|10812|0 / 4|
|e1|21112|66|1388|18836|7 / 5|
|e15|21513|66|1393|19223|7 / 5|
|e18|22141|73|1456|19763|7 / 5|
|e2|48309|73|1456|44919|7 / 7|
|無後綴|51019|73|1457|47504|7 / 6|

已驗證（逐 byte 比對）：每組 random1 與 random3 僅 5 bytes 不同，有後綴在 211–215，無後綴在 212–216（含末位）。無後綴五設計合計只有 11 個位置有差異。推測 H[19]+75 為 FILETIME，按此解讀五組時間都在 2019-07-13，random1 跨版本同為 22:22:59.993，random3 同為 22:43:49.611。未確定時間用途。

## 已知答案對照

已驗證：pyembroidery 只取 STITCH，按原順序、原座標比較歐氏距離。random1/2/3 各 30 對，scene 125 對，spiralbox 的 DST 80 點、TBF 79 點，僅略過 DST 首點 (0,0) 後 79 對完全吻合。合計 294 對，最大誤差 0 mm。random1 與 random3 的 DST 互比 0/30 落在 0.1 mm 內，最大差 104.627 mm。

已驗證的否定結果：以每個 byte 為候選起點，試連續小端有號 16／32 位 XY、單位 0.1 mm、Y 正反兩向，不平移。容差 0.1 mm 內最佳命中 random1/2/3 均 0/30，scene 1/125，spiralbox 3/80（去首點 2/79）。15 份皆無連續三針精確吻合。五組合成正例皆 100% 命中，破壞長度、樹、索引的反例均被攔截。

未驗：其餘編碼、色號、輪廓、物件順序與針法參數。上述是候選格式命中率，沒有解出 EMB 落針，無法報 EMB 實際誤差，未達 99%。建議下一步找有明確物件規格的合法舊版樣本，單獨改一個參數作對照。

---

## #666 針跡對照與物件驗收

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

---

## #667 Studio 物件中介格式 needle.objects/1

以下已驗證範圍限 Studio JSON。沒有推定任何 EMB 二進位欄位、偏移或版本。基準 beec667。

根目錄執行 `python -B workstreams/04-emb/format/emb_model_check.py`。
A 為自製九針法與空設計，B 為根目錄、example、workstreams 下 37 份既有設計共 107 件。
以 from_studio 轉出，經 JSON 寫入記憶體再讀回，逐件核對欄位，用 to_studio 轉回並比對完整 JSON 字串。兩端均呼叫 Studio validate，保留驗證前的原始預設值。

| 中介欄位 | 狀態及語意 |
|---|---|
| schema、units、studio、fields | 已驗證 A/B。固定格式識別、mm、專案其餘欄位（版本、底圖等）、原始鍵順序。 |
| objects、order | 已驗證 A/B。陣列按繡製順序，編號從 1 起，兩者不符拒收。 |
| geometry、stitch | 已驗證 A/B。region 為 fill、contour、circular、ripple 的封閉輪廓，rails 為 satin，stitches 為 manual，line 為 run、bean、zigzag。 |
| points_mm、holes_mm | 已驗證 A/B。保留設計座標和點序，雙軌前後各半。洞一律為圈陣列，A 有雙孔，B 有 19 件單孔。 |
| color、parameters | 已驗證 A/B。保留 RGB 原字串及 Studio 原參數鍵值。pitch、spacing、step、max、split_mm、pull_mm 用 mm，angle 用度，base、center、edge_base、zig_base 是底針開關。缺省不補造。 |
| 物件 studio | 已驗證 B。保留 smooth 32 件、thread 14、saved_params 9、rungs 4、svg_layer 與 svg_id 各 4、commands 3、cycles 1。 |
| 物件 fields、parameter_fields | 已驗證 A/B。還原物件和參數鍵順序。A 刪除 pitch、選填 pull_mm、color 或反轉物件順序均遭拒。 |

### 推測，待對照真正 EMB

- Studio 的 SVG 圖層、來源 ID、底圖路徑與 saved_params 編輯歷史可能沒有等價欄位。
- 曲線平滑、平包針方向線、中心線生成資料（本批無中心線樣本）、逐針和起收針索引可能需要重新表達。
- 波紋、三次繡、分割、繞洞、補償、底針和線材設定可能因版本而異。不可假設同名行距或補償具有相同單位與定義。
- 上述資訊先保留，未驗相容性前不得宣稱已能寫入 EMB 或在 Wilcom 回改。
