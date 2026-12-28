# Project Needle Studio v0.6.0-dev.6 ｜ 封閉物件換針法

依 [Studio 啟動說明](STUDIO.md) 設定 Ink/Stitch 3.3.0。開啟 advanced-demo.json，選唯一物件，按右欄「輪廓」「圓形」「Ripple」或「榻榻米」，調整後按「套用」→「重算預覽」→「針路檢查」。按「匯出 DST」保留機繡資料，另按「另存」保留可編輯的 JSON。要自行建立時用「＋填針」畫簡單多邊形，按「完成」再切換。

第一次切換會沿用同名的適用參數。其後每種針法各記一組設定，輪廓節點和線色共用。範例保留測試最後一組設定，重現下表個別階段請開 example/advanced/階段名/project.json。沿用 v2，舊程式不認得新針法，請用新版開啟。舊檔自交、退化的封閉區須先修正。

|階段名|同一七邊形，無底針|DST 落針數|
|---|---|---:|
|fill|榻榻米，行距 0.8 mm|365|
|contour|輪廓，順時針，行距 0.8 mm|358|
|reverse|輪廓，改逆時針|352|
|wide|輪廓，改行距 1.2 mm|246|
|circular|圓形，行距 1.2 mm，走針 2.5 mm|283|
|short|圓形，改走針 1.6 mm|423|
|ripple|Ripple，8 條，走針 1.6 mm|265|
|dense|Ripple，改 14 條|457|

![輪廓](advanced-contour.png)
![圓形](advanced-circular.png)
![Ripple](advanced-ripple.png)

[官方填針程式](https://github.com/inkstitch/inkstitch/blob/v3.3.0/lib/elements/fill_stitch.py) 的 contour_fill 和 circular_fill 使用封閉填色路徑，支援一個內孔。[官方描邊程式](https://github.com/inkstitch/inkstitch/blob/v3.3.0/lib/elements/stroke.py) 的 ripple_stitch 在本版限單一閉合描邊，線數限整數 2–100。未接多路徑、導引線或自訂中心。走針針距是目標值，不能當最大針長。

## 重跑驗收

Linux 圖形工作階段或 Xvfb，設定 INKSTITCH_CLI，使用有 Tk、Pillow 和 pyembroidery 1.5.1 的 Python。在專案根目錄執行以下命令。GUI 測試替代原生檔案對話框，實際操作 Tk 控件與畫布。加 --capture 會重寫合成範例與畫面，需 ImageMagick import。

```
python advanced_check.py
python bridge_check.py
```

前者檢查八次 SVG 外形相同、DST 針路互異、獨立位元解碼逐點符合預覽、另存重開、拖點和復原，再試帶孔布章。後者呼叫 studio_core.py sample-badge.json 新目錄 --commands commands.json。命令範例為 `[{"op":"method","index":1,"kind":"circular"}]`，亦可選 fill、contour、ripple。

帶孔布章圓形和輪廓版均驗證雙輪廓、嚴格孔內零落針、零縫線穿孔、跨孔跳針各一次。帶孔轉 Ripple 及自交輪廓在輸出前拒絕。圓形版可打包。輪廓版第二段最大針步 2.901724 mm 超出設定 2.9 mm，打包被擋。七邊形的榻榻米與輪廓也有超出 3 mm 的步長。普通匯出供核對，未通過打樣檢查的檔案請勿直接上機。切換填法可能改變後端銜接針，布章第三段由原 188 針變為輪廓版 182 針，須重查全圖。

[實測摘要](reports/advanced.log) ｜ [53 項範圍](COVERAGE.md)。只驗 Linux 合成案例。Windows、實繡、機台剪線、實體線色、EMB、AI 和真實 Bilibili 未驗。
