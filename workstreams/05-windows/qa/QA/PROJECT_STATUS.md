# 晨嶺｜Windows 驗收預檢 fb89594167686ef1451a978ae11f551355bb4180

將 QA 整個資料夾放在原版 Start-Studio.cmd 旁。ridge.png 是原創示意圖，開啟可編輯的 ridge.json。使用本機可寫路徑。僅驗證 Studio v2 JSON 至 DST，不含 EMB 或實機打樣。

## Windows PowerShell 在原版根目錄執行

依 WINDOWS.md 備妥 Python 3.12 含 Tk、官方 Ink/Stitch 3.3.0。若尚無 .studio，先執行前兩行。將 exe 範例路徑改成實際值。後續都用同一視窗。

    python -m venv .studio
    .\.studio\Scripts\python.exe -m pip install -r studio-requirements.txt
    $p = ".\.studio\Scripts\python.exe"
    $env:INKSTITCH_CLI = "$env:APPDATA\inkscape\extensions\inkstitch\bin\inkstitch.exe"
    if (!(Test-Path -LiteralPath $env:INKSTITCH_CLI -PathType Leaf)) { throw "Check CLI path" }
    .\Check-Needle.cmd
    & $p -B QA\accept.py
    if ($LASTEXITCODE) { throw "Acceptance failed" }
    .\Start-Studio.cmd

診斷應列專案 Python、Tk、Pillow 11.1.0、pyembroidery 1.5.1 和 CLI detected。診斷不執行 CLI。Start-Studio 轉交 Start-Needle.cmd Studio，按 .studio、python、py -3 順序探測 Python ≥3.10、Tk 和 Pillow。Check 模式只探測 Python，兩者可能選到不同環境。

自動驗收會建立 QA/ridge-隨機碼，替代檔案對話框，呼叫 Studio 開啟、改色、套用及另存，重建視窗重開，再用 studio_core.py 匯出到全新 export 子目錄。應見 PASS Studio 和 PASS DST。後者比對兩套解碼的全部落針座標、三個非空色段及 threads.txt 色序。DST 本身不帶 RGB。

## 實機待驗

1. 確認 cmd 正常顯示繁中視窗，開 QA/ridge.json。選首件橙日，將色碼改成 #CC425C，按套用，另存 QA/manual.json。關閉後同視窗重跑 .\Start-Studio.cmd，開 manual.json，確認紅日、青山、深藍水線三件及順序保留。
2. 重算預覽，核對方向、位置與色段。按匯出 DST，選 QA 為父目錄，記下新建 Studio-* 目錄。關閉 Studio，將下行路徑換成該目錄並執行，記錄輸出。另確認中文及空格路徑、縮放、對話框及寫入權限。

    & $p -B QA\accept.py "QA\Studio-實際時間戳"

既有批次入口也可獨立重現同一改色，輸出目錄必須尚不存在。

    & $p -B studio_core.py QA\ridge.json QA\batch --commands QA\edit.json --cli $env:INKSTITCH_CLI
    & $p -B QA\accept.py QA\batch

## 雲端紀錄

Linux Xvfb、官方 Linux CLI 3.3.0。cloud.txt 最後兩筆 PASS DST 分別為自動流程及 --commands。ridge-l8lnc2mq 為實測留樣。795 落針（202、533、60），threads.txt 表頭 800 為另一統計口徑。原版 studio_check.py 亦通過座標、順序、預覽與參數變化測試。未執行 Windows cmd、Windows CLI、實體機器。僅作軟體驗收，未核准生產。
