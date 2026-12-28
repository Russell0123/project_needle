# 01 教學來源與轉錄

**接受標準**：用原音與時間碼畫面核對術語、否定、設定欄位和數值，整理可回查的製版手冊。播放、轉錄、摘要是三種不同驗證。

- 歷程與來源：[教學線](../../docs/needlelearn/README.md)、[50 集目錄](../../docs/needlelearn/sources/Needle-Bilibili-50.csv)。
- 課程整理工具與時間碼測資歸本線；共用既有入口 `needlelearn.py` 與 `extension/`。不改 Studio。
- 公開字幕抽查 5 集無結果。公開音軌資訊存在，直接請求素材回 403；正式課程無已核對內容。自製 8 秒短片同檔實測 SenseVoice 4/6、Whisper base 3/6，畫面辨識讀到未朗讀的 0.42 mm（測試值）。
- **下一步**：依 [查證清單](cards/README.md) 由 Claude 到播放器核對指定畫面，記錄集數、時間碼及觀察。暫停擴充錄製工具與 Needle-Timed，完整核看仍為 0/50。
- #44 GPT｜codex/gpt，基準 95349e1。負責 cards/、本頁及狀態紀錄。核對官方手冊能否解答操作問題。驗收時依來源 CSV 比對 50 列，逐卡核對六欄、數值原頁、coverage.json 與函式，問題不超過 12 題。

- [整理工具](course/COURSE.md)｜[定時工具 0.3.2](timed/docs/Needle-Timed-0.3.2.md)｜[SenseVoice 實驗](sensevoice/README.md)

## 014 正式來源查核

[官方嵌入播放器](https://player.bilibili.com/player.html?bvid=BV1LU4y1q74d&page=14&autoplay=0)正常觀看時由 00:01 前進到 00:27（總長 05:39），00:21 有 Wilcom 網格工作區。一般播放頁提示登入，未取得字幕。這是官方畫面與播放驗證，不是整集、語音轉錄或錄製通過。下一批只看幾個必要時點，核對存檔操作及格式；沒有證據的欄位保留待核。

## 014 畫面操作筆記

以[官方第 014 集嵌入頁](https://player.bilibili.com/player.html?bvid=BV1LU4y1q74d&page=14&autoplay=0)核對畫面：01:33 的「另存為」展開檔案類型，可辨認 Wilcom EMB e4.1、e4.0、ES2006；03:04 畫布有選取中的粉紅物件；04:28 為帶檔名欄與開啟按鈕的開檔視窗。這證明教學畫面上的版本選項，沒有證明已寫出舊版、舊版能開、現行試用能存舊版或保留物件。原音和字幕未核，正式完整核看 0/50。可把這些格式名稱列入 04 的候選，不視為新版驗收。

## 015 畫面操作筆記

[官方嵌入頁](https://player.bilibili.com/player.html?bvid=BV1LU4y1q74d&page=15&autoplay=0)：03:57 顯示 Wilcom `*.EMB`；04:08 檔名欄為 `2021-2`，04:14 編輯分頁改成同名，僅可證明介面顯示另存後的新名稱。02:02 開的是既有 `2021`，不是重開 `2021-2`。沒有從磁碟讀回新檔，也沒驗舊版相容。語音與字幕未核，未擷取分頁。完整核看仍為 0/50。

## 030 盾形輪廓畫面筆記

[官方嵌入頁](https://player.bilibili.com/player.html?bvid=BV1LU4y1q74d&page=30&autoplay=0)：06:03 左側斜線節點工具反黃，未核工具文字；06:33 至 06:41 游標沿盾形左側標點移向左上；07:06 看見綠色虛線沿盾形外輪廓排列，左上有十字標記。只證明畫面可見動作及結果，未核按鍵、講者用語、針距與縫線細節。原音未核，擷取未執行；維持不是完整核看。

## A8｜014 段落原音查核與替代教材

[第 014 集 01:20–01:45](https://player.bilibili.com/player.html?bvid=BV1LU4y1q74d&page=14&autoplay=0)：01:22 出現另存視窗，01:32 展開版本清單，01:42 收合。播放器未見字幕選項；本輪未取得可核聽原音，也未找到同作者公開逐字稿或講義。未擷取分頁，不算轉錄或完整核看。

獨立替代教材：[Wilcom 官方說明](https://docs.wilcom.com/embroiderystudio/26/en/OnlineHelp/Basics/basics/Save_close_designs.htm)指出，一般儲存使用最新 EMB 格式；需要舊版時用 File → Save As 選目標版本，部分新功能可能無法保留。這不是講者逐字稿，也不代表試用版能存舊版。取得本人授權的音訊後，先核對這 25 秒講者是否指定版本及理由。
