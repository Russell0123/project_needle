# PN-01 多來源核對紀錄｜2026-12-27 UTC

[統一索引](index/index.md) · [覆蓋表](index/coverage.csv) · [章節知識卡](index/052-card.md) · [EMB 索引](../docs/EMB-reference-index.md)

|ID|公開證據與限制|
|---|---|
|001–050|[第一部選集](https://www.bilibili.com/video/BV1LU4y1q74d?p=7)的公開搜尋快照列出 50 筆分集與片長，逐集秒數合計 14,164 秒，即 3:56:04。連結依分集參數建立，未逐個播放。|
|051|[官方 e4.2 指定連結](https://www.youtube.com/watch?v=NAq0OakWnRU)直接讀取失敗，搜尋亦未找到相符 ID。名稱沿用交接，頻道及內容未核實。|
|052|[Johan Designs Lesson 1](https://www.youtube.com/watch?v=7eGaijC-vcw&t=2315s)公開搜尋快照列有作者章節、時間與快捷鍵。38:35 為段落起點，非逐字稿。|
|053|[Hatch Academy](https://academy.hatchembroidery.com/courses/digitizing-introduction-1)可讀課綱，從規劃、顏色到建立物件、針法、進退點及路徑，共六課。未註冊、未取得內文。|
|054|[E15](https://www.bilibili.com/video/BV1a94y1D7t3/)搜尋快照顯示 50 集選單。此處以另一系列一筆登記，未展開或觀看。|

兩個影片平台的指定播放頁均無法透過本次工具直接讀取。搜尋快照可能落後現況。沒有真實字幕或影音匯入，沒有已看完的集數。未對外掛新增跨平台擷取能力。

## 重跑

在專案根目錄安裝 README 的依賴後執行下列命令。前兩個命令只重建本機資料，不會重新查網頁。

```sh
python sources.py knowledge/catalog.json output/catalog
python sources.py samples/sources.json output/mixed
python tests/sources_check.py
python tests/check.py example/capture
```

第一項輸出包含 index.md、coverage.csv、052-card.md 與 EMB-reference-index.md。第二項使用合成 SRT、VTT、文字、影片及純連結。逐字稿與字幕分開保存，來源字幕保留原時間，不覆蓋模型 skipped 狀態。
