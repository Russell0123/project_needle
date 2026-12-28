# A8c｜收到第一份課程音檔後的驗收

只處理有權錄製且由使用者提供的音檔；保留原檔，不上傳音訊。**本輪只重跑自製片的音訊解碼與封包檢查，沒有取得或轉錄正式課程。**

## 1. 完整集初檢

在 `workstreams/01-lesson/course` 執行，輸入資料夾只放同系列的完整集，不混入自製片或 25 秒片段：

```sh
python course.py private/part1 output/part1 --series BV1LU4y1q74d
```

查 `coverage.csv`、`rejected.json` 和該集 `report.json`：單一音軌、完整解碼、16 kHz 單聲道 PCM 出現絕對值大於 100 的樣本、與目錄片長差不超過 1 秒、相鄰封包邊界差不超過 0.25 秒。比對分集網址，並核聽開頭、中段和結尾是該集教學人聲；錯集、雜音、提示音或截斷不通過。

## 2. 抽驗第 014 集

在 `sensevoice` 乾淨工作副本依[說明](../sensevoice/README.md)備妥本機套件與模型。若原檔本來就是 01:20–01:45 的授權片段，省略 `-ss 80`，也不放進整集流程：

```sh
ffmpeg -n -nostdin -v error -xerror -i "完整014.webm" -ss 80 -t 25 -map 0:a:0 -vn -ac 1 -ar 16000 -c:a pcm_s16le decoded.wav
python asr.py sense sv/model.int8.onnx sv/tokens.txt
```

保留 `sense.json` 原稿，只有 token 起點，不虛構結束時間。以獨立播放器時間作準，找同時可辨認的聲畫事件測偏移；找不到就標「時間待核」。014 的 01:22 出現另存窗、01:32 展開版本、01:42 收合是畫面錨點，不是講者原話。人工核對術語、否定、版本、數值，聽不清就標待核，抽驗通過才擴大。

## 3. 自製片的本輪實測

| 檔案 | 音軌 | 16 kHz PCM 解碼時長 | 絕對峰值（PCM） | 封包邊界最大差 |
| --- | --- | ---: | ---: | ---: |
| course/demo/Needle-Audio-1.webm | Opus／48 kHz／單聲道 | 4.000 s | 16837 | 0.001 s |
| course/demo/Needle-Audio-2.webm | Opus／48 kHz／單聲道 | 4.000 s | 16800 | 0.001 s |
| sensevoice/clip.webm | Opus／48 kHz／單聲道 | 8.000 s | 32768 | 0.001 s |

FFprobe 讀音軌及封包，FFmpeg 解碼後按 PCM 樣本計數與計峰值。前兩份是提示音測材，第三份是原創合成語音。沒有正式內容。本輪無辨識套件及模型，未重跑 ASR；既有 SenseVoice 4/6 測試是舊結果。
