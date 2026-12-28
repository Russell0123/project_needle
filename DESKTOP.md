# Project Needle 桌面版

解壓縮整個 ZIP。Windows 安裝含 Tcl/Tk 的 Python 3.12 後雙擊 Start-Needle.cmd，也可在根目錄執行 `python desktop.py`。只用標準庫，無需 Inkscape、網路或 requirements.txt。Linux 建議系統 python3、python3-tk、fonts-noto-cjk。雲端預設便攜 Python 的 Tk 9 找不到中文字型，請改用 /usr/bin/python3。

1. 啟動即開啟 pn03/demo.json。點橙色方塊或清單 sun，選線色或輸入 #DB526A，將行距設成 1、X 設成 28，按套用。X、Y 是外框左上位置，向右、向下增加。整個設計須在 50 × 50 mm 內，滿幅 frame 無法再平移。
2. 按針跡預覽看各物件的線和落針點，合計應為 203。復原回到 258。可返回設計，選 ridge 把走針針距改成 1.5。走針不適用行距。切換物件、預覽、另存或匯出時會套用輸入，復原優先撤銷未套用的輸入。
3. 另存新 JSON，以開啟重讀。匯出到選定目錄下的 Needle 時間戳子目錄。design.json 供續編，design.svg 是幾何圖，design.dst 搭配 threads.csv 查看線色順序。預覽是 PN03 計畫，未模擬跳針、布料或實機效果。已整合 v0.4.1 的 DST 量化修正，生產前須另行驗證。

參考 [Ink/Stitch 操作流程](https://inkstitch.org/docs/basic-usage/) 與 [物件參數](https://inkstitch.org/docs/params/) 的選取、適用設定及模擬概念。採用單畫布與固定屬性欄。desktop.py 只透過 plan、export 呼叫 PN03。未來 EMB 轉接器可在載入與輸出邊界轉換 v1 mm 模型，尚無 EMB、底圖或控制點編輯。

## 重跑

有桌面時執行 `python desktop_check.py`，Linux 無桌面可用 `xvfb-run -a /usr/bin/python3 desktop_check.py`。加 --capture 會以 ImageMagick import 更新 desktop.png。使用真實 Tk 控件，替代原生檔案與選色對話框的回傳值。比較四個匯出檔與直接呼叫後端的位元組。另見 README 的 ink/check.py 和 pn03/check.py。

![雲端實測](desktop.png)
