# Studio v0.6.0-dev.7 ｜ 布章定位與移動

依 [桌面啟動說明](STUDIO.md) 設定 Ink/Stitch 3.3.0。開啟 sample-badge.json 重算預覽，可先按「打樣包」保存原版。成品專案在 example/commands/after/project.json。

1. 選第二件榻榻米 →「定位與移動」。開始選 02 (15,14)，結束選 06 (35,36)，按「套用命令」。下拉選單列出外圈節點，移動節點會帶著定位。改回「自動」即可清除，換填法前請先清除。
2. 選第四件三次繡 →「定位與移動」→「套用並反轉走線」。平針、三次繡可交換行進方向，搭配清單上移、下移及填針起終點調整銜接。移動由後端產生，無任意跳針航點。若同時更改剪線，反轉和命令分兩步復原。
3. 重算預覽，開「定位與移動」檢視全圖記錄。設計座標左上為原點，表格是 DST 相對機器原點的 mm，Y 向下。本布章原點在設計 (25,25)，第二段實際首末落針為 (-10,-11) 和 (10,11)。色段可含多件，長跳針可拆成多筆。橘底為跨孔跳針。
4. 選第二件勾「物件後請求剪線」，套用、另存、重開、重算。用「針路檢查」複核全圖，再按「打樣包」。檔案內 README.txt 以 1 起算顯示節點，audit.json 的 requested_commands 採 1 起算物件序號、0 起算節點。實機剪線一律未知，須核對機台設定與試繡。

![定位與移動實測](commands.png)

## 同一布章實測

各階段在 example/commands 下，附設計、SVG、DST、線表及回讀報告。只有 before、after 有完整 sample.zip。unsafe 僅作失敗回歸，禁止直接上機。

|階段|四段落針數|跳針筆數|換色指令索引|打樣包|
|---|---|---:|---|---|
|before 原版|77 / 567 / 188 / 51|7|80、649、839|成功|
|unsafe 節點 05 → 02|77 / 565 / 182 / 51|12|80、650、836|孔角穿線，攔下|
|routed 節點 02 → 06 並反轉末件|77 / 561 / 178 / 51|7|80、643、823|中間對照，未打包|
|after 再要求剪線|77 / 561 / 178 / 51|10|80、646、826|成功|

前後外形相同，前三件幾何相同，末件三次貝茲曲線逐段反向。第三件平包針因後端銜接改為 178 針。前後最大步長均 3.026549 mm，孔內零落針、零穿線，首筆移動跨孔。unsafe 雖孔內零落針，指令 447、536、542 的線段穿孔。routed 與 after 去除新增的三筆往返跳針後，完整解碼序列一致。機器是否剪線無法從這三筆判定。

## 命令與驗收

依 [官方命令說明](https://inkstitch.org/docs/commands/) 與 [3.3.0 程式](https://github.com/inkstitch/inkstitch/blob/v3.3.0/lib/commands.py)，SVG 用 starting_point、ending_point、trim 連到物件。定位限榻榻米外圈，未做全域停機定位、自動布線或機台控制。Studio v2 舊檔可開，新命令請用本版輸出。

把以下內容存為 ops.json，使用全新輸出目錄執行 `python studio_core.py sample-badge.json out-new --commands ops.json`。物件、節點索引從 0 起算，settings 替換該件全部命令，空物件清除設定。

```json
[{"op":"commands","index":1,"settings":{"start":1,"end":5,"trim":true}},{"op":"reverse","index":3}]
```

- `python commands_verify.py` 離線驗證兩份包、曲線、線表及逐筆差異。
- `python commands_check.py` 需 Linux 圖形工作階段或 Xvfb、Tk、Pillow、pyembroidery 1.5.1、INKSTITCH_CLI。實際操作 Tk，替代原生檔案對話框。加 --capture 會覆寫合成案例和截圖，需要 ImageMagick import。
- [實測紀錄](reports/commands.log) · [53 項對照](COVERAGE.md)。未驗 Windows、實機、實繡、實體線色、EMB、AI 或真實 Bilibili。
