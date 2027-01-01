# Project Needle dev.10 ｜ Windows 快速上手

[新版工作區與前後對照](WORKSPACE.md) ｜ 選取、縮放、平移及直接匯出。

[SVG 向量匯入](SVG.md) ｜ 按「匯入 SVG」選 sail.svg。

[參數預設與列印工作單](PRODUCTION.md) ｜ 開啟 example/production/A.json。

完整解壓縮到本機可寫入的資料夾。依目前盤點，已有 Python 3.12.10、Tk、Pillow，可先試開介面。無須安裝 py 啟動器。Windows 實機尚未啟動驗證。

|要做的事|雙擊入口|需要|
|---|---|---|
|布章 Studio，開檔、編輯、另存|Start-Studio.cmd|Python、Tk、Pillow|
|Studio 重算針路、預覽、輸出 DST 或打樣包|同上|再加 pyembroidery 和官方 Ink/Stitch CLI|
|舊版三色 PN-03 範例，含內建預覽與匯出|Start-Needle.cmd|Python、Tk|

Studio 可先開 sample-badge.json。若只想檢查，雙擊 **Check-Needle.cmd**，或在解壓後的根目錄用 PowerShell 執行以下唯讀命令。

```powershell
python -B check_windows.py
```

診斷列出直譯器、套件、CLI 路徑及可能的外掛位置，不安裝、不修改系統、不執行 CLI。imports OK 只代表可匯入，detected 仍需實際重算。沒有 pyembroidery 或 CLI 時出現 incomplete 屬預期。Start-Needle 優先用 python，失敗才試 py -3。Studio 先試專案 .studio，其次 python、py -3。Check-Needle 優先檢查專案 Python，若環境缺套件，另用上方命令比較系統 Python。

## 完整重算設定（另行安裝）

1. 確認 Python 含 Tcl/Tk。以下命令建立獨立專案環境，僅在其中安裝 studio-requirements.txt 的 Pillow 11.1.0 與 pyembroidery 1.5.1。無須啟用環境或修改 PowerShell 執行原則。

```powershell
python -m venv .studio
.\.studio\Scripts\python.exe -m pip install -r studio-requirements.txt
```

2. Windows x64 依 [官方 Windows 安裝指南](https://inkstitch.org/docs/install-windows/) 安裝 [Inkscape](https://inkscape.org/release/)，先開啟一次建立擴充目錄再關閉。到 [Ink/Stitch 3.3.0 官方發布頁](https://github.com/inkstitch/inkstitch/releases/tag/v3.3.0) 下載 inkstitch-v3.3.0-windows-64bit.exe，依提示裝入 Inkscape 擴充目錄。若採同版 Windows ZIP，將整套解壓至使用者擴充目錄，保留相依檔案。兩種方式擇一。日常編輯用 Studio。
3. 找到安裝後的 inkstitch.exe。若沒有結果，在 Inkscape「偏好設定 → 系統 → 使用者擴充套件」查看實際目錄。把下面範例路徑換成查得的完整路徑，請勿指向安裝程式。

```powershell
Get-ChildItem "$env:APPDATA\inkscape\extensions" -Recurse -Filter inkstitch.exe -File | Select-Object -ExpandProperty FullName
$env:INKSTITCH_CLI = "$env:APPDATA\inkscape\extensions\inkstitch\bin\inkstitch.exe"
Test-Path -LiteralPath $env:INKSTITCH_CLI -PathType Leaf
.\.studio\Scripts\python.exe -B check_windows.py
.\Start-Studio.cmd
```

Test-Path 應為 True。變數只在當前 PowerShell 及其子程序有效，每次新開終端需重設，直接在檔案總管雙擊不會沿用。若 inkstitch 已在 PATH 可省略變數。開啟 sample-badge.json，按「重算預覽」，再選「打樣包」核對 ZIP 內六個檔案。若失敗請保留終端輸出與診斷結果。

影音 requirements.txt、Chrome 外掛及 Wilcom 均不需要，Wilcom 保持停用。[Studio 操作](STUDIO.md) · [舊版操作](DESKTOP.md) · [雲端測試](reports/windows-launch.log)

### Studio 自動尋找 Ink/Stitch

一般直接雙擊 Start-Studio.cmd 即可。重算時依序查找 INKSTITCH_CLI、PATH、`%APPDATA%\inkscape\extensions\inkstitch\bin`，最後從專案逐層往上找 `tools\inkscape-profile\extensions\inkstitch\bin\inkstitch.exe`。最後一種會在本程序補上缺少的 INKSCAPE_PROFILE_DIR。只使用可信任的專案和工具目錄。上方 PowerShell 設定僅供手動指定位置。Check-Needle 未涵蓋全部自動搜尋位置，請以實際重算結果為準。

## 打包成執行檔

雙擊 `Build-Exe.cmd`，產出 `dist\NeedleStudio\NeedleStudio.exe`。第一次會建 `.build` 並從 PyPI 下載 PyInstaller 與 Studio 套件。exe 要和 `_internal` 放在一起。重算仍需另裝 Inkscape 與 Ink/Stitch，找法同上。發布版見 GitHub Releases。
