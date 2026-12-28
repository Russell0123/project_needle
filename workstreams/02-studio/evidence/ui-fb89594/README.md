# Studio 整合版 fb89594 操作驗收

來源 Needle-Studio-EMB-first.zip。ZIP 註解提交 fb89594167686ef1451a978ae11f551355bb4180。ZIP SHA-256 為 436e2b837348f3d0298fef4bffe0724b9f21d1ef788ecaaf151f1994f0ea0e00。視窗標題沿用 dev.10。未修改整合版任何檔案。

Linux Python 3.13.5、Tk 8.6.16、Pillow、ImageMagick import、Xvfb 1280 × 1000。實際建立 Studio 視窗，以 Tk 控件 invoke、ComboboxSelected 及畫布滑鼠事件操作。只代入檔案路徑與確認回覆。未驗原生檔案對話框、Windows、針路、格式輸出或機台。

將證據 ZIP 解壓，把 ui_fb89594.py 放到整合版含 studio.py 的目錄。在該目錄的 Linux 圖形桌面執行以下命令。測試會在腳本所在目錄重建同名 SVG 和四張截圖。

```sh
/usr/bin/python3 -B ui_fb89594.py
```

無桌面時用可用的 Xvfb 顯示編號。若未在 PATH，改用 Xvfb 實際路徑。

```sh
Xvfb :98 -screen 0 1280x1000x24 -nolisten tcp &
pid=$!
sleep 1
DISPLAY=:98 /usr/bin/python3 -B ui_fb89594.py
kill "$pid"
```

1. 匯入自製 badge-ui.svg，兩個來源群組名稱、三物件。切換「裝飾」再回「布章」，選第二成員，應定位全圖 03 frame。見 01-selected.png。
2. 孔洞首點 (16,19) 拖至 (20,22) mm，見 02-inner.png，復原。
3. 外框首點 (7,12) 拖至 (10,14) mm，見 03-outer.png，復原見 04-undo.png。
4. 兩次均核對完整專案、成員索引與把手座標。再復原一次，移除整批匯入，成員選單停用。詳見 run.log。
