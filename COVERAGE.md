# 製版功能核對表
依 [官方針法庫](https://inkstitch.org/docs/stitch-library/) 與側欄製版功能分類，另拆出可單獨驗證的操作。平台安裝、翻譯與教學頁不列入。參見 [進階針法與孔洞驗收](ADVANCED.md)。[命令與移動清單](COMMANDS.md) 僅核對設計意圖及 DST 記錄。[參數預設及工作單](PRODUCTION.md) 限同針法套用與瀏覽器列印，詳見 [舊參數測試](reports/studio.log)。[SVG 匯入](SVG.md) 限明列的向量子集。各列範圍不等，不以列數估算整體覆蓋率。後端指本專案已接線的功能，非官方軟體能力上限。UI 實測限 Linux Tk，自動替代檔案對話框。底圖、播放與存取由桌面處理。[線色與走線實測](THREADS.md) 涵蓋物件欄位及 CSV 核對。官方 TXT 線表僅後端匯出，不計入 UI。[方向線及針路檢查](RUNGS.md) 僅計已驗子功能，未涵蓋完整官方排錯工具。打樣布章已核對 DST 尺寸、跳針與針步，實物及機台剪線未驗。詳見 [打樣](SAMPLE.md)。核對見 [布章測試](reports/badge.log)、[前版實測](reports/studio.log) 及 [範圍](STUDIO.md)。

|功能及來源|自有介面|後端|目前未接入|UI 實測|
|---|---|---|---|---|
|[平針](https://inkstitch.org/docs/stitches/running-stitch/)|✓|✓|—|✓|
|[Ripple（無孔封閉單線、波紋線數）](https://inkstitch.org/docs/stitches/ripple-stitch/)|✓|✓|—|✓|
|[Zigzag 走線（寬度與同側峰距）](https://inkstitch.org/docs/stitches/zigzag-stitch/)|✓|✓|—|✓|
|[手動針點（逐點折線）](https://inkstitch.org/docs/stitches/manual-stitch/)|✓|✓|—|✓|
|[平包針（雙軌、三條方向線、固定或目標週期換算）](https://inkstitch.org/docs/stitches/satin-column/)|✓|✓|—|✓|
|[E-Stitch](https://inkstitch.org/docs/stitches/e-stitch/)|—|—|✓|—|
|[S-Stitch](https://inkstitch.org/docs/stitches/s-stitch/)|—|—|✓|—|
|[Zigzag Satin](https://inkstitch.org/docs/stitches/zigzag-satin-stitch/)|—|—|✓|—|
|[Tatami 填針（簡單多邊形，可有一個孔洞）](https://inkstitch.org/docs/stitches/fill-stitch/)|✓|✓|—|✓|
|[圓形填針（多邊形、走針針距）](https://inkstitch.org/docs/stitches/circular-fill/)|✓|✓|—|✓|
|[輪廓填針（多邊形、方向與行距）](https://inkstitch.org/docs/stitches/contour-fill/)|✓|✓|—|✓|
|[Cross stitch](https://inkstitch.org/docs/stitches/cross-stitch/)|—|—|✓|—|
|[Guided Fill](https://inkstitch.org/docs/stitches/guided-fill/)|—|—|✓|—|
|[Linear Gradient Fill](https://inkstitch.org/docs/stitches/linear-gradient-fill/)|—|—|✓|—|
|[Meander Fill](https://inkstitch.org/docs/stitches/meander-fill/)|—|—|✓|—|
|[Tartan Fill](https://inkstitch.org/docs/stitches/tartan-fill/)|—|—|✓|—|
|[鎖針（手動首尾、Zigzag 起退分控）](https://inkstitch.org/docs/stitches/lock-stitches/)|✓|✓|—|✓|
|[Stitch patterns](https://inkstitch.org/docs/stitches/patterns/)|—|—|✓|—|
|[Clones](https://inkstitch.org/docs/stitches/clone/)|—|—|✓|—|
|[命令（榻榻米起終點、物件後剪線意圖）](https://inkstitch.org/docs/commands/)|✓|✓|—|✓|
|[Cutwork](https://inkstitch.org/docs/cutwork/)|—|—|✓|—|
|[其他編輯工具](https://inkstitch.org/docs/edit/)|—|—|✓|—|
|[Font Management](https://inkstitch.org/docs/font-tools/)|—|—|✓|—|
|[Lettering](https://inkstitch.org/docs/lettering/)|—|—|✓|—|
|[Install Addons](https://inkstitch.org/docs/install-addons)|—|—|✓|—|
|[參數（九種針法指定欄位，榻榻米預設存取實測）](https://inkstitch.org/docs/params/)|✓|✓|—|✓|
|[Preferences](https://inkstitch.org/docs/preferences/)|—|—|✓|—|
|[Tools: Fill](https://inkstitch.org/docs/fill-tools/)|—|—|✓|—|
|[Tools: Satin](https://inkstitch.org/docs/satin-tools/)|—|—|✓|—|
|[Tools: Stroke](https://inkstitch.org/docs/stroke-tools/)|—|—|✓|—|
|[物件設計色、指定品牌／色號與上機針位](https://inkstitch.org/docs/thread-color/)|✓|✓|—|✓|
|[Studio 針路檢查（孔洞、針步、色段首末、換色與跳針清單）](https://inkstitch.org/docs/troubleshoot/)|✓|✓|—|✓|
|[DST 落針播放、暫停、續播、單步、回起點](https://inkstitch.org/docs/visualize/)|✓|—|—|✓|
|[其他檔案格式](https://inkstitch.org/docs/file-formats/)|—|—|✓|—|
|[公制 SVG 子集匯入（可編輯描邊與單色區）](https://inkstitch.org/docs/import-export/)|✓|✓|—|✓|
|[生產工作單（HTML 經瀏覽器列印 PDF）](https://inkstitch.org/docs/print-pdf/)|✓|✓|—|✓|
|[線表 TXT 輸出](https://inkstitch.org/docs/threadlist/)|—|✓|—|—|
|[Fonts](https://inkstitch.org/docs/fonts/)|—|—|✓|—|
|[Machine Database](https://inkstitch.org/docs/machine-database/)|—|—|✓|—|
|[CLI（專案命令與官方 ZIP 匯出）](https://inkstitch.org/docs/command-line/)|—|✓|—|—|
|[三次繡（固定反覆一次，含節點曲線）](https://inkstitch.org/docs/stitches/running-stitch/)|✓|✓|—|✓|
|[舊式填針](https://inkstitch.org/docs/stitches/fill-stitch/#legacy-fill)|—|—|✓|—|
|[參考底圖](https://inkstitch.org/docs/workflow/)|✓|—|—|✓|
|[建立折線、平滑曲線與節點拖曳](https://inkstitch.org/docs/basic-usage/)|✓|✓|—|✓|
|[封閉多邊形與單孔的繪製、節點拖曳](https://inkstitch.org/docs/basic-usage/)|✓|✓|—|✓|
|[新增、刪除、調序](https://inkstitch.org/docs/edit/)|✓|✓|—|✓|
|[填針底針](https://inkstitch.org/docs/stitches/fill-stitch/)|✓|✓|—|✓|
|[填針行距](https://inkstitch.org/docs/stitches/fill-stitch/)|✓|✓|—|✓|
|[填針方向](https://inkstitch.org/docs/stitches/fill-stitch/)|✓|✓|—|✓|
|[DST 靜態針路](https://inkstitch.org/docs/visualize/)|✓|✓|—|✓|
|[輸出 DST](https://inkstitch.org/docs/import-export/)|✓|✓|—|✓|
|[物件 RGB](https://inkstitch.org/docs/params/)|✓|✓|—|✓|
|[專案存取](https://inkstitch.org/docs/workflow/)|✓|—|—|✓|
