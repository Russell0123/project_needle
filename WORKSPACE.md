# Studio 工作區｜ee5b231

雙擊 `Start-Studio.cmd`，按 Ctrl+O 開啟 `example/svg/before/project.json`。獨立體驗版使用已部署的 `Start-Review.cmd`。環境見 [Windows 說明](WINDOWS.md)。

## 先選左側工具，再看上方選項

|工具|操作|
|---|---|
|選取|點圖形或右欄清單選一件。右欄可換針法、改線色與參數，來源有圖層才分組。|
|節點|雙擊物件可切入。拖白點調形，雙擊邊線加點。用「路徑」選單加點、刪點、新增洞或刪除洞。多洞先在右欄確認洞號。|
|鋼筆|上方選一般、平包針或逐針。一般畫線按 Enter 完成，畫色塊點回首點封閉。畫到一半切換時依提示完成、取消或繼續。|
|平移|左鍵拖畫布，按鋼筆接著描。也可暫按中鍵拖曳。滾輪以游標為中心縮放，Ctrl+0 適合視窗。|

## 常用操作

- 頂端八個選單為檔案、編輯、檢視、工具、物件、路徑、針路、說明。灰色項目的原因看左下提示。底部顯示儲存狀態與預覽是否過期。
- Ctrl+Z 復原，Ctrl+Y 或 Ctrl+Shift+Z 重做。輸入框內 Ctrl+Z 只退文字。繪圖時在畫布按 Backspace 退點，Esc 取消，Ctrl+Z 可還原草稿。
- Ctrl+S 儲存，Ctrl+Shift+S 另存新檔。Ctrl+Enter 在重算預覽與返回編輯間切換。畫布有焦點時按空白鍵播放或暫停。
- 選「針路 → 建議繡的順序…」比較物件順序與走線方向。跳針與換色數字是估算，按「套用」才改變設計，Ctrl+Z 一次復原。請回讀 DST 核對，實繡未驗。
- Alt+X 開「檔案」並定位「匯出 DST」，Ctrl+E 直接匯出。打樣包及工作單也在「檔案」。調整起收針用「物件 → 起針與收針…」。
- F8 或「說明 → 標註問題給總控」定格本視窗。圈選或畫箭頭，點文字框寫說明，確認無私人資料後按「送出給總控」。未送達會留在本機，待中控台恢復後手動重送。尚未送出的修改離開前會詢問。

[製版步驟](STUDIO.md) · [功能對照](COVERAGE.md) · [剩餘事項](docs/REMAINING.md)

## 舊版同圖對照（僅供回歸，不代表目前介面）

|dev.9|dev.10|
|---|---|
|![原編輯](sail-edit.png)|![新編輯](workspace-edit.png)|
|![原預覽](sail-preview.png)|![新預覽](workspace-preview.png)|

從帆第三點 (8,26) 拖至 (6,26) mm，匯出結果在 example/workspace。與 dev.9 的 example/svg/after 對照，SVG、DST 各自逐位元組相同，獨立解碼為 267 + 44 針。另以合成底圖描出方形，平移、拖點、復原、改成輪廓填針，獨立回讀 610 針。

Linux 圖形工作階段或 Xvfb，依 STUDIO.md 設定 Ink/Stitch 3.3.0，執行 python workspace_check.py。使用真 Tk 控件與滑鼠事件，檔案選擇框以固定路徑替代。加 --capture 更新樣本和截圖，需 ImageMagick import。見 [測試摘要](reports/workspace.log)。此舊版測試不涵蓋新版 Windows 畫面、原生對話框、高 DPI、印表機與實繡。
