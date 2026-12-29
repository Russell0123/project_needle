# Project Needle Studio 0.6.0-dev.10 ｜ 製版開發預覽

[新版工作區與前後對照](WORKSPACE.md) ｜ 選取、縮放、平移及直接匯出。

[SVG 向量匯入](SVG.md) ｜ 按「匯入 SVG」選 sail.svg。

[參數預設與列印工作單](PRODUCTION.md) ｜ 開啟 example/production/A.json。

[定位、反轉走線與跳針清單](COMMANDS.md) ｜ 開啟 example/commands/after/project.json。

[輪廓、圓形與 Ripple](ADVANCED.md) ｜ 開啟 advanced-demo.json，選右欄針法後重算預覽。

[方向線、自動間距與通用針路檢查](RUNGS.md) ｜ 開啟 example/rungs/auto/project.json。

[六色布章、線色與鎖針](THREADS.md) ｜ 開啟 thread-badge.json，線號及針位為測試值。

[第一件布章與打樣包](SAMPLE.md) ｜ 請使用 sample-badge.json。舊版 badge.json 僅作孔角回歸測試。

本批先打通手動描圖到 DST。[功能對照表](COVERAGE.md) ｜ [JSON](coverage.json) ｜ [布章驗證](reports/badge.log) ｜ [前版實測](reports/studio.log)

## 啟動

Windows 請看 [啟動與唯讀診斷](WINDOWS.md)。只開 Studio 需 Python 3.12 或 3.13、Tk 和 Pillow。重算預覽與匯出另需 pyembroidery 及官方 Ink/Stitch 3.3.0 CLI。沒有內附官方二進位檔。只開本機可信檔案。

Linux 需 python3-tk、繁中字型、圖形工作階段與官方 CLI 所需系統庫。

```sh
python3 -m venv .studio
. .studio/bin/activate
python -m pip install -r studio-requirements.txt
export INKSTITCH_CLI=/path/to/inkstitch/bin/inkstitch
python studio.py
```

## 從空白畫布製版

1. 按「底圖」選 PNG、JPEG 或 BMP，圖像等比置中於 50 × 50 mm 畫布。底圖只作淡色參考，專案 JSON 記錄本機路徑，移機後需重選。匯出的 SVG 與 DST 不含底圖。也可直接開啟 studio_demo.json 試用四色範例。
2. 選「＋填針」沿外輪廓逐點按下，至少三點，按 Enter 自動封閉。不重複首點。選「＋平針」或「＋三次繡」畫折線。選「＋平包針」時預設左右交替點，沿色帶前進，每對先左再右。畫布會畫出配對連線與色帶，至少兩對、寬 0.4–10 mm、無交叉才能按 Enter 完成。第一點前可改選「先點完整左側，再點右側」，兩側同方向、點數相同，繪製中按目前點數暫分前後兩半。本機會記住點法。Ctrl+Z 撤回末點，Esc 取消後可按 Ctrl+Z 找回草稿。
3. 點清單或圖形選取，拖曳白點改形狀。上移、下移決定繡製順序。右欄可輸入 #RRGGBB、針距、填針最大針長、角度、行距與底針，或平包針間距與中心底針。行距越小越密。選色、完整色碼和勾選項目會立即更新。數字按 Enter 或離開欄位確認，紅字表示原值尚未變更。同一欄位一秒內的連續微調合併復原。看到「預覽已過期」後按 Ctrl+Enter 重算。「儲存」（Ctrl+S）寫入 Studio v2 JSON，第一次會問位置，之後直接存回；「另存」是 Ctrl+Shift+S。
4. 按「重算預覽」並等候官方 CLI。預覽讀取實際 DST，畫在與編輯時相同的位置，跳針處斷線（太長而被 DST 拆成幾筆的一針仍畫成一條線），色彩來自 threads.txt。若修改物件須重新計算。按「匯出 DST」選父目錄，在新資料夾取 design.dst、design.svg 與 threads.txt。另存的 JSON 才是可回編專案。

## 自製布章與播放

開啟 badge.json 試用完成的布章，或從 badge-start.json 的折線與實心填針開始。保留 v2 格式，dev.1 專案可讀取及另存。新增欄位僅供 dev.2 以上使用，舊程式會忽略孔洞與曲線，請勿用舊版匯出新版專案。

- 選取三次繡或包針，按「曲線／折線」切換，拖動節點後重算。平滑採 Catmull–Rom 插值，輸出三次貝茲 SVG，每軌至少三點。包針的第一半為首軌，第二半為同向次軌，範例每軌五點。曲軌交錯與寬度用取樣檢查，不保證所有幾何都可繡製。
- 選取填針，按「畫孔洞」，在輪廓內逐點畫一個多邊形，按完成。可拖動內圈節點，重畫會取代原孔，亦可移除或復原。避免自交及碰邊。孔洞只影響該填針物件，不會剪裁其他物件。
- 「重算預覽」後可播放、暫停、續播、單步及回起點。黃點標記當前落針。畫面只表達 DST 落針次序，速度不代表機器工時。
- 共享命令新增 smooth(index, enabled)、hole(index, points)，空陣列移除孔洞。node 設 hole 為 true 可改內圈節點。

![布章編輯](badge-edit.png)
![播放暫停](badge-playing.png)
![行距改為 0.65 mm 後](badge-preview.png)

## 布章回歸

於專案根目錄設好 INKSTITCH_CLI 後執行 python badge_check.py。Linux 無桌面可用 xvfb-run -a python badge_check.py。加 --capture 會更新三張截圖及 example/badge 下的實測輸出，需 ImageMagick import。

|階段|轉角外框|填針|曲軌包針或直軌基準|三次繡|總落針點|
|---|---:|---:|---:|---:|---:|
|plain 無孔折線|77|787|188|51|1103|
|before 單孔曲線，行距 0.45 mm|77|786|188|51|1102|
|after 僅改行距至 0.65 mm|77|553|188|51|869|

各階段均附 project.json、design.svg、design.dst 和 threads.txt。plain 與 before 的兩條曲線雖然點數相同，逐點座標已改變。before 和 after 的外框、包針及三次繡座標完全相同。各段 SHA-256 見 reports/badge.log。色序取自線表並配合 DST 換色段檢查，DST 本身不記錄 RGB。

以對稱外框定位後，逐點檢查四個色段在設計座標 19 < X < 31、20 < Y < 30 mm 的矩形內部。無孔版有落針，兩個有孔版均為零。邊界點不列入，這項測試不證明跨孔線段或跳針已消除。此數據僅適用本例。**實際尺寸、跳針與剪線未驗證。Windows 未驗。未實繡。未支援 EMB。**

## 同一組命令供後續自動化使用

GUI 與批次均以 studio_core.execute 操作文件，以 render 呼叫既有 ink.export.export。FIELDS 定義針法、型別、範圍及官方屬性。命令為 JSON 陣列，索引自 0 起。reference(path)、add(kind, points, color, params 可省)、set(index, params 或 color)、node(index, node, point)、order(index, to)、delete(index)。批次指定全新輸出目錄，另產生 project.json，含本機底圖路徑，分享前應檢查。

```sh
python studio_core.py studio_demo.json output/new-run --commands studio_commands.json
python studio_check.py
python coverage_table.py
```

無桌面 Linux 可用 xvfb-run -a python studio_check.py，附加 --capture 需 ImageMagick import。測試替代檔案對話框，以 Tk 事件繪圖、拖曳節點、變更欄位和按鈕操作。以獨立 DST 位元解碼核對 pyembroidery 顯示的各色座標，另改動單一參數比對針路。未驗原生選色器。表內各項只對應列名限定的操作，完整工具組不因局部功能而計入。

## 邊界

固定畫布，未做任意貝茲把手、曲線填針外框、多孔、完整自交診斷、變形底圖、完整模擬、字型、進階填針、繡框或實繡驗證。密集或重疊設計仍需人工檢查。Studio 不套用 PN-03 的量化規則。v1 JSON 請繼續用 desktop.py 或 Start-Needle.cmd。尚未達成大部分官方功能，未測 Windows、真 Bilibili、EMB 或 AI。未啟用 Wilcom。

## 畫中心線變平包針

1. 選「＋平包針」→「畫中心線，設定寬度」，填寬度（0.5–20 mm，超過 10 mm 要勾長針分割）。
2. 沿中間點線，至少兩點，色帶會跟著長出來。三點以上可選「平滑曲線」。Enter 完成。
3. 完成後就是一般平包針。右欄「整條寬度 mm」改一個數字，整條一起變，方向線等比例伸縮，起針收針留在同一個節點。
4. 拖動任何一個白點，就變回一般平包針，不能再一次改寬度，左下角會說。Ctrl+Z 可回來。

彎太急或兩段靠太近時會標紅，說出第幾段、寬度要降到多少，不會自己改形狀。交叉繞圈、頭尾相接的封閉外框、太尖的折線轉角這一版不能做，會說原因。

存檔：物件多一欄 `centerline`，內容是 `{"points": 中心線, "width": 寬度, "left": 0.5}`；`points` 仍是算好的左右兩側，產針只看它。`left` 是左側佔幾成，這一版只收 0.5，留給不等分。兩側和中心線對不上時（例如用舊版 Studio 拖過點），開檔會說明並當一般平包針。批次指令 `add` 可給 `centerline` 和 `smooth`，`set` 可給 `width`。

## 加點、刪點

- 加點：選物件，按左欄「加點」，在邊線上點一下就多一點，按著可直接拖。Esc 或再按一次結束。
- 刪點：點一個白點（變橘色），按 Delete 或「刪點」。只點一下不會移動它。
- 平包針左右一對一起加、一起刪。方向線和起針、收針會跟著走；刪掉的點若是起針或收針，就回到自動並告訴你。
- 最少要留：平針、三次繡 2 點，填針外圈和孔洞各 3 點，平包針 2 對（頭尾相接的 3 對）。
- 曲線加點後會微調形狀，畫面會說最多移動幾 mm；離舊點太近不能加。
- 中心線畫的平包針加刪後變回一般平包針，不能再一次改寬度。Ctrl+Z 都可回來。

批次指令：`insert` 給 `index`、`pos`（2.5 是第 3 段的中間），`remove` 給 `index`、`node`；改孔洞時加 `hole: true`。

## 產生貼邊外框

1. 選一件平包針或填針，按左欄「產生外框」。
2. 選平針或三次繡、針長（0.2–8 mm，預設 1.7）、顏色或「和原件同色」。填針有孔洞時，可選要不要連孔邊一起描。
3. 新外框排在原件後面。Ctrl+Z 一次復原。它是獨立物件，之後改原件不會跟著變。

平包針依序走左側、尾端、右側反向、頭端；圓環形會產生內外兩圈，手點的圓頭尾差 0.5 mm 以內就算接上。線貼著原件邊緣，只做偏移 0。往外偏移和寬的平包針外框這一版沒有。

有孔洞的填針，外框建議換色，視窗也會提示。和原件同色時（不管有沒有連孔邊）：

- 填針在洞角不再繞開，線會壓進洞 0.10–0.18 mm，一般匯出也一樣。
- 「填針太長」的提醒會消失。
- 打樣包可能說「孔內針步來源不明」而停下。

孔邊那圈從離外框起點最近的角起針，兩圈之間的跳針才不會橫越洞。

批次指令：`outline`，給 `index`、`kind`（run／bean）、`step`、`color`、`hole`。
