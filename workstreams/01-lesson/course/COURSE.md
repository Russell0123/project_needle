# Project Needle｜課程整理準備包 0.4.0

適配 Needle-Timed 0.3.1。只讀本機，不取得網路影片。雲端工作區與可見專案檔案未找到正式錄音，第一部實際核看 0/50。Windows 本機狀況未知。未變動原錄音。

## 先看成果

- knowledge/index/index.md 與 coverage.csv 為原 54 筆來源，前 50 集目錄 14,164 秒，其餘 4 筆另列。knowledge/Project-Needle-Patch-Cards-zh-TW.md 為七張文件卡，獨立於原課。檢查的是實體檔案、編號、連結與欄位，沒有重新觀看或連網查證。
- example/course/coverage.csv 的 path 指向每集 lesson.md、transcript.json、transcript.srt、report.json。兩段四秒音訊是自製提示音，時間標籤來自旁附合成 SRT、VTT。沒有語音辨識結果。
- reports/course.log 記錄六組回歸。兩集音軌與時間碼、缺集及重複、半截檔、同集衝突及跨集同檔、封包中斷、實體索引與卡片均有測項。

## 解壓後在根目錄執行

Python 3.12 與 PATH 內的 FFmpeg、FFprobe 7。預設模式只需 Python 標準函式庫。快速重跑如下。

```sh
python course.py demo output/demo --series demo
python tests/course_check.py
```

正式音檔到手後，只把同一來源已獲授權的檔案放在獨立目錄 private/part1，例如 Needle-Audio-14.webm。人工核對播放網址、分集及下載記錄後才指定 BV。若有可信字幕可在同目錄附同檔名 .srt 或 .vtt，二選一，UTF-8。勿把 demo 混進去。

```sh
python course.py private/part1 output/part1 --series BV1LU4y1q74d
```

查看 output/part1/coverage.csv、rejected.json 與各列 path。新增集數後重跑同一命令。0.3.1 檔名只有集號，表中來源是宣告映射，不能證明錄製內容。保留所有版本，若同集有不同內容，將已確認的那一份複製到另一個乾淨輸入目錄。相同內容優先取最短檔名，字幕請附在該檔旁。沒有字幕或模型時 SRT 留空，筆記提供錄音起訖與待填欄位。只有音訊無法證實游標、按鈕或欄位值。

## 可選本機辨識與限制

已備妥 faster-whisper 及本機 CTranslate2 模型目錄才使用以下命令。此環境缺模型與套件，這條路徑未實測。CPU int8 中文辨識，逐集執行，不自動下載，不呼叫付費 API。外部字幕優先。時間碼相對錄音開始，未校正播放器延遲。

```sh
python course.py private/part1 output/asr --series BV1LU4y1q74d --model models/whisper
```

依輸入 SHA-256、目錄、字幕內容及模型路徑快取。完整集提交後才可續用，中斷中的單集重做。更換同路徑模型、程式或手動改壞輸出時請換新輸出目錄。只使用可信本機檔案，不同時寫同一輸出。模型失敗列待重試。內容不符或損壞另查報表，成功退出只表示批次已結束。

初篩會檢查單一音軌、完整解碼、樣本峰值、與目錄差異超過 1 秒及封包時間跳動超過 0.25 秒。此為排查門檻，並非課程完成證明。靜音插入、少量裁切、誤錄別集及連續時間戳內的缺字仍須人工核聽。字幕與筆記只在本機保存。
