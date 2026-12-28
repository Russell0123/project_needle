# Studio 圖層成員檢視

- 右欄以單一物件清單顯示色塊、針法及名稱。懸停可看完整來源、線色、針位與參數。只有來源含圖層時才按層分組，標題顯示件數，點標題選第一件。手繪物件與同名 SVG 圖層分開。
- 點任一成員選取全域序號對應的物件。分組只改顯示，不更動設計及繡製順序。若 A／B／A 三件分屬兩層，A 內序號仍是 01、03。欄位驗證失敗會保留原選取。
- 繪製時右欄只顯示目前步驟與完成、取消按鈕。取消後 Ctrl+Z 可還原草稿。
- 從專案根目錄以 `python ../../control/quiet.py .\.studio\Scripts\python.exe -B studio_inspector_check.py` 驗證，並以相同隔離入口執行 workspace_layers_check.py、workspace_check.py 及 svg_check.py。
- 本次不含圖層合併、轉移、鎖定及批次編輯。
