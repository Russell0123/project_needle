# PN-01｜Windows Chrome 原生驗收與雲端複測紀錄

2026-12-27 UTC · Project Needle v0.1.0 · a44c543

## 已查明的限制

Debian 13，Chromium 156.0.8078.79。/etc/chromium/policies/managed/extensions.json 設有 ExtensionInstallBlocklist ["*"]，未見 NeedleLearn 例外。reports/native-block.log 的原始錯誤為「Loading of unpacked extensions is disabled by the administrator.」。這說明原生載入遭政策拒絕，外掛本身能否運作仍待測。未找到其他允許安裝的測試瀏覽器。未改政策或安全設定。

本次在專案根目錄用 python -u tests/check.py example/capture 重跑，4 組通過、0 失敗。僅複測先前同源替身取得的兩份錄影及合成輸入。原生接播、分頁錄音與瀏覽器斷點續播皆未測。CLI 續跑按集驗證，與瀏覽器進度分開。

```text
/tmp/tmpgcll17fo/browser/001 cue 1.3065625 dialog 1.5 field 2.7
/tmp/tmpgcll17fo/browser/002 cue 1.3065625 dialog 1.4 field 2.6
PASS two recordings
/tmp/tmpgcll17fo/clean/001 cue 1.3000625 dialog 1.3 field 2.5
PASS three inputs + offset
PASS missing track + malformed + absent
PASS restart exact files and unique SQL keys
```

## Windows 短流程

1. 解壓 Project-Needle-v0.1.0.zip，進入包含 README.md 的 needle 目錄。準備 Python 3.12、PATH 內的 FFmpeg／FFprobe 7。PowerShell 第一個視窗執行下列命令，保留最後一行運行。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ffmpeg -version
ffprobe -version
.\.venv\Scripts\python.exe -m http.server 8765 --bind 127.0.0.1 -d samples
```

2. 只使用允許載入未封裝外掛的測試設定檔。在 chrome://extensions 載入 extension 資料夾，若功能受管制就停止，記錄 chrome://policy 的相關政策。按 NeedleLearn 工具列圖示，讀取預設 http://127.0.0.1:8765/ 目錄。確認兩集，每集約 4 秒。
3. **先測續播**。使用新安裝且無先前進度的設定檔，兩格不勾，範圍 1–2。開始後在第 1 集約 2 秒按停止，記下時間。關閉並重開面板、讀取目錄、開始，確認由相近的非零秒數繼續並自動進第 2 集。若 Chrome 要求點播放，記為需人工介入。關閉舊測試分頁。
4. **再測分頁錄音**。重新讀取目錄，只留一個 NeedleFixture。勾授權及 Chrome 分頁分享，範圍 1–2，按開始，選該分頁並分享分頁音訊。不要選桌面。等兩集結束後停止分享。錄製會從集首重來，不拼接殘檔。若切集後分享中止或下載被拒，保留面板錯誤，列為失敗。
5. 把本次 PN-1.webm、PN-2.webm 放入全新 private/run/。第二個 PowerShell 視窗在同一專案根目錄執行以下命令。若重測請換新輸出目錄。

```powershell
.\.venv\Scripts\python.exe needlelearn.py private/run output/windows --expected 2
Get-Content output/windows/coverage.csv
.\.venv\Scripts\python.exe needlelearn.py samples/batch.json output/restart --stop-after 1
.\.venv\Scripts\python.exe needlelearn.py samples/batch.json output/restart
.\.venv\Scripts\python.exe tests/check.py example/capture
```

## 待填檢查單

- [ ] Windows／Chrome 版本、日期、外掛版本、載入結果與錯誤原文。
- [ ] 停止秒數 ___，續播秒數 ___，第 2 集自動啟動，人工操作次數 ___。
- [ ] 兩份獨立下載，畫面依序為 Needle 01、02，非黑畫面。各自播放 output/windows/001 與 002 內的 audio.wav，應各有一次短提示音。
- [ ] 點閱兩份 lesson.md 的時間連結。每集應看到橘色 SAVE 短框、0.4 到 0.8 mm。提示音與框出現應接近，記下實測差值。原片在 1.30 秒出聲及顯框、2.50 秒換值。整頁錄製可能含等待與周邊，不套用元素錄影固定像素斷言。
- [ ] coverage.csv 有兩列非空音畫區間。CLI 第二次執行 restart 顯示 001 resume。最後的 tests/check.py 只對隨附範例做回歸，不能替代本機分頁驗收。
- [ ] 保存錯誤與時間記錄，私人媒體留本機。完成後在伺服器視窗按 Ctrl+C。
