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
