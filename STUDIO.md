# Project Needle Studio ｜ 製版操作（ee5b231）


[新版工作區與前後對照](WORKSPACE.md) ｜ 選取、縮放、平移及直接匯出。

[SVG 向量匯入](SVG.md) ｜ 選「檔案 → 匯入 SVG…」選 sail.svg。

[參數預設與列印工作單](PRODUCTION.md) ｜ 開啟 example/production/A.json。

[定位、反轉走線與跳針清單](COMMANDS.md) ｜ 開啟 example/commands/after/project.json。

[輪廓、圓形與 Ripple](ADVANCED.md) ｜ 開啟 advanced-demo.json，選右欄針法後重算預覽。

[方向線、自動間距與通用針路檢查](RUNGS.md) ｜ 開啟 example/rungs/auto/project.json。

[六色布章、線色與鎖針](THREADS.md) ｜ 開啟 thread-badge.json，線號及針位為測試值。

[第一件布章與打樣包](SAMPLE.md) ｜ 請使用 sample-badge.json。舊版 badge.json 僅作孔角回歸測試。

本批先打通手動描圖到 DST。[功能對照表](COVERAGE.md) ｜ [對照表來源 JSON](coverage.json) ｜ [布章驗證](reports/badge.log) ｜ [前版實測](reports/studio.log)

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

1. 「檔案 → 匯入底圖…」可載入 PNG、JPEG 或 BMP。底圖在 50 × 50 mm 畫布置中，只用來描圖。專案記錄本機路徑，移機後需重選。按「檢視 → 顯示參考底圖」切換顯示。也可用 Ctrl+O 開啟 `studio_demo.json`。
2. 左側按「鋼筆」，在上方選「一般」。逐點畫線，Enter、右鍵或雙擊完成。畫色塊時至少點三點，再點回第一點就封閉成色塊，Shift 暫停吸附。第一次線用平針、面用填針。選「逐針」時每點一針，完成後不能換針法。
3. 色帶選「鋼筆 → 平包針」。選「左右成對點」時沿帶前進，先左再右，至少兩對。選「先點完整左側，再點右側」時兩邊同方向、同點數。也可選下文的中心線畫法。畫布有焦點時 Backspace 或 Ctrl+Z 退一點，Esc 取消，Ctrl+Z 可找回草稿。
4. 按「選取」點物件，在右欄改針法。平針、三次繡、鋸齒可互換，合適的開放線也可換成中心線平包針。左右配對畫的平包針不能直接轉線。面可換填針、輪廓、圓形或波紋，波紋不支援洞。用「物件 → 上移／下移」調整繡製順序。
5. 右欄選色、完整色碼與勾選即時生效，數字按 Enter 或離開欄位確認，紅字表示保留原值。行距越小越密。Ctrl+S 儲存可編輯的 JSON，首次選位置，之後存回原檔。Ctrl+Shift+S 另存新檔。先完成草稿再存。
6. Ctrl+Enter 重算預覽，再按一次返回編輯。長針被 DST 拆段時仍畫完整，真正的跳針留空。同色疊底時查看針長提醒，無法歸屬不能當作合格。按「針路 → 針路檢查」核對。Ctrl+E 可直接匯出，必要時自動重算，選父目錄後在新資料夾取 `design.dst`、`design.svg` 與 `threads.txt`。

## 自製布章與播放

開啟 `sample-badge.json`。零洞或每件最多一洞存 v2，任一件有多洞存 v3，舊版不能開 v3。

- 雙擊物件進入「節點」，拖白點改形。適用的線條可選「路徑 → 改成曲線」，再按「改成折線」切回。
- 選填針物件，按「路徑 → 新增洞」，在外圈內逐點畫至少三點，完成後再加下一個，最多 20 個。洞不可相交、互含或碰外圈。右欄選洞號再按「路徑 → 刪除洞」。洞只限制所屬物件。含洞填針的收縮補償須為零。
- 榻榻米填針新增洞時，輪廓任一處轉向達 60° 就自動勾選「連接線繞開洞」，可在右欄關閉。督導量測 76 種洞形，最深侵入從 0.87 降到 0.23 mm，仍有 4 種細長菱形達 0.21–0.23 mm。這是針路量測，實繡未驗。
- 預覽時用底部「播放／暫停」「單步」「回起點」。黃點標記當前落針，播放速度不代表工時。
- 批次用 `add_hole`、`delete_hole`。洞號從 1 起，物件與節點索引從 0 起。

以下為舊版回歸截圖，按鈕位置以[工作區](WORKSPACE.md)為準。

![布章編輯](badge-edit.png)
![播放暫停](badge-playing.png)
![行距改為 0.65 mm 後](badge-preview.png)

## 舊版布章回歸

於專案根目錄設好 INKSTITCH_CLI 後執行 python badge_check.py。Linux 無桌面可用 xvfb-run -a python badge_check.py。加 --capture 會更新三張截圖及 example/badge 下的實測輸出，需 ImageMagick import。

|階段|轉角外框|填針|曲軌包針或直軌基準|三次繡|總落針點|
|---|---:|---:|---:|---:|---:|
|plain 無孔折線|77|787|188|51|1103|
|before 單孔曲線，行距 0.45 mm|77|786|188|51|1102|
|after 僅改行距至 0.65 mm|77|553|188|51|869|

各階段均附 project.json、design.svg、design.dst 和 threads.txt。plain 與 before 的兩條曲線雖然點數相同，逐點座標已改變。before 和 after 的外框、包針及三次繡座標完全相同。各段 SHA-256 見 reports/badge.log。色序取自線表並配合 DST 換色段檢查，DST 本身不記錄 RGB。

以對稱外框定位後，逐點檢查四個色段在設計座標 19 < X < 31、20 < Y < 30 mm 的矩形內部。無孔版有落針，兩個有孔版均為零。邊界點不列入，這項測試不證明跨孔線段或跳針已消除。此數據僅適用本例。**實際尺寸、跳針與剪線未驗證。此舊例未驗 Windows。未實繡。未支援 EMB。**

## 同一組命令供後續自動化使用

GUI 與批次均以 studio_core.execute 操作文件，以 render 呼叫既有 ink.export.export。FIELDS 定義針法、型別、範圍及官方屬性。命令為 JSON 陣列，索引自 0 起。reference(path)、add(kind, points, color, params 可省)、set(index, params 或 color)、node(index, node, point)、order(index, to)、delete(index)。批次指定全新輸出目錄，另產生 project.json，含本機底圖路徑，分享前應檢查。

```sh
python studio_core.py studio_demo.json output/new-run --commands studio_commands.json
python studio_check.py
```

無桌面 Linux 可用 xvfb-run -a python studio_check.py，附加 --capture 需 ImageMagick import。測試替代檔案對話框，以 Tk 事件繪圖、拖曳節點、變更欄位和按鈕操作。以獨立 DST 位元解碼核對 pyembroidery 顯示的各色座標，另改動單一參數比對針路。未驗原生選色器。表內各項只對應列名限定的操作，完整工具組不因局部功能而計入。

## 邊界

固定畫布，尚未支援任意貝茲把手、字型製版及直接儲存 EMB。詳見[剩餘事項](docs/REMAINING.md)。v1 JSON 仍用 desktop.py 或 Start-Needle.cmd。

## 畫中心線變平包針

1. 選「鋼筆 → 平包針」→「畫中心線，設定寬度」，填寬度（0.5–20 mm，超過 10 mm 要勾長針分割）。
2. 沿中間點線，至少兩點，色帶會跟著長出來。三點以上可選「平滑曲線」。Enter 完成。
3. 完成後就是一般平包針。右欄「整條寬度 mm」改一個數字，整條一起變，方向線等比例伸縮，起針收針留在同一個節點。
4. 拖動任何一個白點，就變回一般平包針，不能再一次改寬度，左下角會說。Ctrl+Z 可回來。

彎太急或兩段靠太近時會標紅，說出第幾段、寬度要降到多少，不會自己改形狀。交叉繞圈、頭尾相接的封閉外框、太尖的折線轉角這一版不能做，會說原因。

存檔：物件多一欄 `centerline`，內容是 `{"points": 中心線, "width": 寬度, "left": 0.5}`；`points` 仍是算好的左右兩側，產針只看它。`left` 是左側佔幾成，這一版只收 0.5，留給不等分。兩側和中心線對不上時（例如用舊版 Studio 拖過點），開檔會說明並當一般平包針。批次指令 `add` 可給 `centerline` 和 `smooth`，`set` 可給 `width`。

## 加點、刪點

- 加點：選物件，切到「節點」，按上方「加點」，在邊線上點一下就多一點，按著可直接拖。Esc 或再按一次結束。
- 刪點：點一個白點（變橘色），按 Delete 或「刪點」。只點一下不會移動它。
- 平包針左右一對一起加、一起刪。方向線和起針、收針會跟著走；刪掉的點若是起針或收針，就回到自動並告訴你。
- 最少要留：平針、三次繡 2 點，填針外圈和孔洞各 3 點，平包針 2 對（頭尾相接的 3 對）。
- 曲線加點後會微調形狀，畫面會說最多移動幾 mm；離舊點太近不能加。
- 中心線畫的平包針加刪後變回一般平包針，不能再一次改寬度。Ctrl+Z 都可回來。

批次指令：`insert` 給 `index`、`pos`（2.5 是第 3 段的中間），`remove` 給 `index`、`node`；改第 2 個洞時給 `hole=2`。

## 產生貼邊外框

1. 選一件平包針或填針，選「物件 → 產生外框…」。
2. 選平針或三次繡、針長（0.2–8 mm，預設 1.7）、顏色或「和原件同色」。填針有孔洞時，可選要不要連孔邊一起描。
3. 新外框排在原件後面。Ctrl+Z 一次復原。它是獨立物件，之後改原件不會跟著變。

平包針依序走左側、尾端、右側反向、頭端；圓環形會產生內外兩圈，手點的圓頭尾差 0.5 mm 以內就算接上。線貼著原件邊緣，只做偏移 0。往外偏移和寬的平包針外框這一版沒有。

有洞的填針若與外框同色，可能無法分辨針步來源，打樣包會攔下。可改用不同線色，再核對洞角與跨洞跳針。多洞外框會挑選各圈起點，依洞號走會橫越洞時再調整順序。請在輸出後核對圈間跳針，實繡未驗。

批次指令：`outline`，給 `index`、`kind`（run／bean）、`step`、`color`、`hole`。
