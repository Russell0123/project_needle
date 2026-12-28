# Project Needle Studio v0.6.0-dev.10 · 開發預覽

[新版工作區與前後對照](../WORKSPACE.md) ｜ 選取、縮放、平移及直接匯出。

[SVG 向量匯入](../SVG.md) ｜ 按「匯入 SVG」選 sail.svg。

[參數預設與列印工作單](../PRODUCTION.md) ｜ 開啟 example/production/A.json。

[Windows 啟動與唯讀診斷](../WINDOWS.md) ｜ 開布章請用 Start-Studio.cmd。Start-Needle.cmd 保留舊版三色編輯器。

[定位、反轉走線與跳針清單](../COMMANDS.md) ｜ 開啟 example/commands/after/project.json。

[輪廓、圓形與 Ripple](../ADVANCED.md) ｜ 開啟 advanced-demo.json，選右欄針法後重算預覽。

[方向線、自動間距與通用針路檢查](../RUNGS.md) ｜ 開啟 example/rungs/auto/project.json。

[六色布章、線色與鎖針](../THREADS.md) ｜ 開啟 thread-badge.json，線號及針位為測試值。

[第一件布章與打樣包](../SAMPLE.md) ｜ 請使用 sample-badge.json。舊版 badge.json 僅作孔角回歸測試。

新製版介面請看 [Studio 啟動與操作](../STUDIO.md)、[覆蓋表](../COVERAGE.md) 與 [布章驗證](../reports/badge.log)。下方為保留的 v0.5.0 工具。

# Project Needle v0.5.0 · 整合測試版

[Windows 快速上手](../WINDOWS.md) ｜ [繁中桌面編輯器](../DESKTOP.md) ｜ [整合測試](../reports/v0.5.0.log)

解壓後以 Python 3.12 執行 desktop.py。Git bundle 預設分支 release-v0.5.0，共編請由 v0.5.0 另開分支。

## 選用的 Ink/Stitch CLI 與 PN-03 測試

PN-03 在 DST 格點取整後重查針長。測試證據見 reports/quantization.log。此限制只針對 PN-03，Ink/Stitch 仍採官方演算法。尚未實機試繡、未測 Windows、未實作或驗證 EMB。

```sh
python pn03/test_quantization.py -v
python -m pip install pyembroidery==1.5.1
python pn03/check_short.py
python pn03/check.py
```

```sh
python ink/check.py
python ink/export.py pn03/demo.json output/svg-only
```

[下載官方 3.3.0](https://github.com/inkstitch/inkstitch/releases/tag/v3.3.0)，Linux x86_64 將 inkstitch-3.3.0-linux-x86_64.tar.xz 解到專案外，修改下方 CLI 路徑。每次匯出使用新目錄。限可信任的本機設計。

```sh
CLI=/path/to/inkstitch/bin/inkstitch
python ink/check.py "$CLI"
python ink/export.py pn03/demo.json output/first --cli "$CLI"
python pn03/needle.py pn03/demo.json output/change --edit sun pitch 1
python ink/export.py output/change/design.json output/second --cli "$CLI"
python ink/export.py output/first/design.svg output/from-svg --cli "$CLI"
```

最後一行可在編輯並儲存 SVG 後執行。SVG 修改不會同步回 JSON。見 [後端、授權、計數定義](../docs/architecture.md#inkstitch) 與 reports/ink.log。下方保留 PN-03 原命令。

# Project Needle v0.3.0 · PN-03 手動製版

ZIP 解壓，在根目錄用 Python 3.12 執行。製版只用標準庫。可直接開 example/pn03/before/design.svg 預覽山景。

```sh
python pn03/needle.py pn03/demo.json output/a
python pn03/needle.py output/a/design.json output/b --edit sun pitch 1
```

比較兩份 threads.csv 與 design.dst。行距改變只影響填針，向量輪廓相同。每次請用新的輸出目錄，同名檔會覆寫。--edit 依 ID 改一欄，值採 JSON。也可複製 design.json 手改 points、box、color、step 或物件順序，再執行第一行換成新路徑。SVG 可在向量編輯器選取各物件，未提供 SVG 回匯，重算以 JSON 為準。

獨立驗證另裝免費讀檔器，於虛擬環境執行以下命令。

```sh
python -m pip install pyembroidery==1.5.1
python pn03/check.py
```

共編請各自 git clone Project-Needle-v0.3.0.bundle needle，再於 needle 執行 git switch -c myname/next v0.3.0。見 [架構與限制](../docs/architecture.md#pn-03) 和 PROJECT_STATUS.md。未經實機試繡，不可視為量產版。

## 以下保留 v0.2.0 操作紀錄

# Project Needle · NeedleLearn 0.2.0

先開 [來源索引](../knowledge/index/index.md)、[覆蓋表](../knowledge/index/coverage.csv) 及[核對紀錄與命令](../knowledge/verification.md)。外掛仍為 0.1.0，支援範圍未改。

## 多來源匯入

完成下方環境安裝後執行 `python sources.py samples/sources.json output/mixed`。照 samples/sources.json 在 private/ 建立自己的 JSON 陣列，每筆用唯一正整數 id、title、source（純連結）、access（證據狀態）、seconds（目錄秒數）。可組合 subtitle（SRT/VTT）、guide（純文字或 Markdown）、card（人工 Markdown）及下方本機影音欄位。檔案路徑相對於清單。只輸入有使用權的可信本機檔。

字幕讀取 UTF-8，支援 BOM、基本文字 cue、VTT 識別行和設定。輸出 JSON 的 start_ms 和 end_ms 是原字幕毫秒，並未套用音檔 offset。保留多行文字，不渲染樣式或套用串流時間映射。整份字幕解析失敗會記入 issues。文字指南不推算時間。每筆音畫另呼叫原 CLI，進度以集為單位。更換素材請用新輸出資料夾。輸出可能含私人內容與本機路徑，勿提交。


PN-00／01 本機原型。先開 example/result/001/lesson.md 點畫面，再看 coverage.csv。這是原創測試圖和單次合成提示音，沒有課程內容。實際驗收邊界見 PROJECT_STATUS.md。

## 還原與執行

ZIP 解壓即可使用。保留歷史請改從 bundle 開始，本版分支 codex/pn01-sources，main 與 pn01 保留舊基準。

```sh
git clone Project-Needle-v0.2.0.bundle needle
cd needle
git switch -c myname/pn01-check
```

Linux、Python 3.12、FFmpeg 與 FFprobe 7 在 PATH。重跑瀏覽器測試另需 chromium。已包含夾具，若要重生可用 bash samples/build.sh（需 drawtext、libvpx、libopus、字型）。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python needlelearn.py samples/batch.json output/demo --stop-after 1
python needlelearn.py samples/batch.json output/demo
python needlelearn.py example/capture output/replay
python tests/check.py example/capture
```

輸入 JSON 為陣列，路徑相對於 JSON。使用可信本機檔，id 是正整數，source 可填來源。video 可單用或加 audio 覆蓋。shots 以秒數字串對應圖片，配 audio。offset 正值代表音訊較晚開始。見 samples/batch.json。另加 --expected 50 可列出缺集。中斷重跑沿用原輸出目錄，變更內容或參數請換新目錄。完成記號以集為單位，勿手改已完成的輸出再續跑。第 5 筆刻意將 HTML 當損壞影片。

## 外掛與自測

1. 在專案根目錄執行下列本機伺服器。只提供 samples。
   ```sh
   python -m http.server 8765 --bind 127.0.0.1 -d samples
   ```
2. 在允許開發外掛的 Chrome 於 chrome://extensions 載入未封裝的 extension 目錄，按工具列 NeedleLearn。若政策禁止請停止，勿改政策。按「讀取目錄」，核對兩集，先將終點設 1。勾選授權後按開始。預設錄本機 video 元素。另選分頁分享時，系統選擇器只選剛開的 NeedleFixture 並勾分頁音訊，勿分享其他分頁。若播放受阻，立即在影片控制列手動播放。完成後另用空白下載資料夾測 1 至 2。保留面板開啟，檢查兩份下載，拒絕、改名或中斷都可能缺件。停止後重新讀取。
3. 將 PN-1.webm、PN-2.webm 一起放入 private/run/。執行 `python needlelearn.py private/run output/run --expected 2`。原始錄影及報告留本機。分頁模式會含播放器周邊，起訖可能有等待，需人工核對時間。
4. 自動化替代測試在伺服器運行時另開終端，啟用環境，執行 `python tests/browser.py` 再 `python tests/check.py output/browser`。只在隔離的測試程序模擬可自動播放的環境。測試使用同源 iframe 模擬 Chrome API，未驗證原生權限與分頁分享。
5. Bilibili 僅供一般播放。貼 https://www.bilibili.com/video/BV1LU4y1q74d/ ，兩個核取方塊保持空白，先核對可見清單與集號範圍。僅解析同影片明列 ?p= 的可見連結，動態、無 p、虛擬清單可能缺漏。不得據此認定全集。登入、播放限制、頁面自行切集或無法讀取時停止核對。無媒體下載或站上錄製功能。
