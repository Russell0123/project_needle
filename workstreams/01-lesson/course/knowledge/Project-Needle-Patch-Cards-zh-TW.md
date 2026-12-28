# Project Needle｜首件布章的七張製版知識卡

**證據範圍**　僅核讀 Wilcom EmbroideryStudio 與 Ink/Stitch 官方文件。各卡的「建議」與「驗收」由 Project Needle 提出。七卡均未操作軟體、未產生機器檔、未實繡。B 站核看維持 0/50。新版說明不能證明 ES4.2 有相同介面或預設。

**共用試片**　建議用一個有細弧線、粗邊、留空內孔及兩色疊放的圖形。圖形輪廓是可編輯物件，針法和間距是產針規則，針點則是重算後的落針位置。三者分層顯示，讓操作者看得出改了哪一層。以下示例不設定通用毫米門檻。

## 01｜細弧線要保留線感

**文件明說**　平針沿直線或曲線依次落針。單趟太細時，Bean Stitch 可藉重複走針讓線條更明顯。[Ink/Stitch｜Running Stitch / Bean Stitch，Description、Creation](https://inkstitch.org/docs/stitches/running-stitch/)

**建議**　眉線或髮絲先保留中心路徑，將單趟與重複走針列為兩種候選。分開設定沿線針長與重複次數。

**驗收**　複製同一條弧，只改重複次數。檢視逐針回放中的折返、端點及針數，再比對實繡線條是否清楚。

**限制**　有明確左右邊界、需要變寬的筆畫，另看卡 02。不能以螢幕描邊寬度推算成品線寬。

## 02｜粗邊用平包針，分開控制方向與間距

**文件明說**　Wilcom 可用平包針製作厚邊。固定間距模式中，間距縮小會提高密度，放大則降低密度。[Wilcom｜Apply satin stitch with fixed spacing，操作步驟 3–4](https://docs.wilcom.com/embroiderystudio/27/en/OnlineHelp/Digitizing/stitches/stitches-9.htm) Ink/Stitch 的兩側邊線和橫向控制線可控制平包針方向。[Ink/Stitch｜Satin Column，Rung Method](https://inkstitch.org/docs/stitches/satin-column/)

**建議**　保存左右邊線與方向線，讓間距模式可選自動或固定。介面標出間距單位與「值小較密」。

**驗收**　固定輪廓和方向，用兩個固定間距重算相同直段，檢查較小間距是否排得較密。再單獨移動彎角的方向線，確認外輪廓沒被改動。

**限制**　此比較限定固定間距。急彎內側須另查堆針；圖案粗邊也不能直接當成切邊或包邊工序規格。

## 03｜填針保留內孔

**文件明說**　榻榻米填針可用帶填色的封閉路徑建立，形狀可含孔洞。每列的針長和列與列的間距分別控制。[Ink/Stitch｜Tatami Stitch，Creation、Spacing between rows、Max stitch length](https://inkstitch.org/docs/stitches/fill-stitch/)

**建議**　眼睛高光或字母中空處若要露出底布，保存為內輪廓。若要繡白線，另建白色物件，避免把兩種意圖合併。

**驗收**　以帶孔圓環測試，移動內孔、重算、另存重開。分層檢查面針、底針與連接線有無跨孔，連線兩端都在孔外也要檢查線段本身。

**限制**　數位留白不能保證小孔實繡後仍清楚。此處的孔只指不繡區域，不含實體裁孔。

## 04｜依布料選底針

**文件明說**　彈性針織物通常比穩定梭織物更容易內縮。Wilcom 的布料設定會影響密度、補償、覆蓋與底針結構。[Wilcom｜About auto fabrics](https://docs.wilcom.com/embroiderystudio/28/en/ProductHelp/Digitizing/properties/properties-9.htm) 大面積填區可用疏排的榻榻米底針穩定布面，柔軟或有彈性的布料可試雙層搭配沿邊底針。[Wilcom｜Tatami underlay settings](https://docs.wilcom.com/embroiderystudio/26/en/OnlineHelp/Quality/underlays/Tatami_underlay_settings.htm)

**建議**　布章先記錄實際承繡底布、襯材及線材。布料未知時標待確認，保留手動覆寫，不直接套用衣物面料設定。

**驗收**　同底布、同襯材、同面針，只改底針方案。比對露底、皺縮、厚度與邊緣是否露出底針。

**限制**　雙層方案可能增加隆起。大填區的例子不能直接套到細線或刻意稀疏的效果。

## 05｜用補償處理拉縮，保留原稿輪廓

**文件明說**　刺繡時布料可能向內拉，造成輪廓失真。拉縮補償讓針跡稍微超出物件輪廓，以抵銷內縮。[Wilcom｜Pull compensation](https://docs.wilcom.com/embroiderystudio/28/en/ProductHelp/Quality/stabilizing/stabilizing-16.htm)

**建議**　將補償保存為物件參數。預覽疊加原輪廓與補償後針跡，允許逐物件關閉。

**驗收**　用相鄰色塊試繡，固定底針及材料，只改其中一塊的補償。按同一基準量測接縫露底、重疊及外寬，同時檢查內孔有無縮小。

**限制**　若所有色塊一起平移，先查定位。不能把整體錯位直接歸因於布料拉縮，也沒有通用補償量。

## 06｜看清填區之間的針路

**文件明說**　Ink/Stitch 在填針底針的 Travel stitches 設定中，區段間的平針可走形狀內部或沿邊。連接針有自己的針長設定。[Ink/Stitch｜Tatami Stitch，Underlay → Travel stitches](https://inkstitch.org/docs/stitches/fill-stitch/)

**建議**　逐針回放中分色顯示面針、底針、連接平針和跳針。先查看路徑有沒有落在可遮蓋區，再比較總路程。

**驗收**　對卡 03 的圓環切換內走與沿邊，固定入口、出口和填針方向。逐段檢查跨孔、外露與沿邊重走，另列跳針及剪線指令。

**限制**　走在圖形內部仍可能從疏填區透出。底針的連接選項不能推導機台一定會剪線。

## 07｜依色段對照實體線號

**文件明說**　DST 不保存可還原實際線色的資料。Ink/Stitch 可套用外部線色表，但應維持顏色數量與順序。需要變更時宜保留完整 SVG。[Ink/Stitch｜Thread Color Management，Working with Threadlists → Apply Threadlist](https://inkstitch.org/docs/thread-color/)

**建議**　每次連續用線建立一列。將色段順序、物件、預覽色、線品牌、系列、線號及廠商確認狀態分欄。以下為順序測例，沒有指定採購色。

|段次|用途|預覽色|品牌／系列／線號|確認|
|---|---|---|---|---|
|1|底部色塊|A|待填|未確認|
|2|上層圖案|B|待填|未確認|
|3|回到輪廓|A|待填|未確認|

**驗收**　輸出後回讀，按換色順序對照三段。即使只有兩種線，也要保留第三段。故意交換兩列或刪一列，檢查系統能否依段次與物件發出警告。

**限制**　僅靠 DST 不能查出相同段數下的線號錯配。需要原設計、已核准線表和實體線卡交叉核對。

---

**首件試繡紀錄**　設計版本＿＿　實際寬高＿＿ mm　底布／襯材＿＿　線表版本＿＿　機台＿＿　本次唯一變因＿＿　正反面附尺照片＿＿　觀察與下一次修正＿＿。數位檢查與實繡結論分欄保存。
