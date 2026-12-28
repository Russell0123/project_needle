# Project Needle｜中文辨識與畫面證據

## 來源查核

以作者「香山立珍」、BV 號、014 標題、字幕、講義及文字稿查找公開來源。[第一部目錄快照對應頁](https://www.bilibili.com/video/BV1LU4y1q74d?p=22)可核對 014 主題為儲存花樣和檔案類型。[014 正常播放頁](https://www.bilibili.com/video/BV1LU4y1q74d/?p=14)本次網頁工具無法存取。未找到可核對作者原字幕或可確認正常播放的替代來源。這不證明字幕不存在。上游五集抽查及 CDN 403 未重試。正式課程 0/50，未擷取分頁。

## 只用自製測材

clip.webm 為八秒原創介面示例，Piper huayan medium 普通話系統音，無音樂。reference.txt 為原創朗讀句，僅產生聲音及事後核分。ASR 只讀同一 decoded.wav，SHA-256 見 hashes.txt，無提示、字幕或詞庫。兩模型均為 CPU int8。分數看 score.csv，先做目標繁簡對應與去空白，再逐詞精確比對。

- Whisper base 命中 3/6（密度、顏色、線條），另有刺修、步料、正角。base.json 為 0 至 7 秒一段。
- SenseVoice 命中 4/6，多辨出布料。約 1.56 秒起為刺修，3.96 秒起為陣角同音錯字（原輸出「阵角」）。sense.json 含 32 個 token 及其時間點，0.12–6.42 秒。時間點沒有提供逐字結束時間。
- 第 4 秒 frame.png 是從成片抽出的畫面。field.png 是固定座標裁切。Tesseract 5.5.0 單行辨識與人工讀圖均為 0.42 mm，語音沒念數字，兩份轉錄也無值。只作測試，不能當作布料建議。尚未測自動找欄位或真實軟體畫面。
- 與上次 eSpeak 試音不同，不能把全部改善歸給換模型。只有一個句子，兩模型共同錯字仍需人工校對。

## 重跑

在副本執行。Python 3.12，FFmpeg 7（libvpx、libopus、drawtext），Tesseract 5.5。備妥 [SenseVoice ONNX](https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/tree/main) 的 model.int8.onnx、tokens.txt 至 sv 目錄，及 [Whisper base](https://huggingface.co/Systran/faster-whisper-base/tree/main) 的 config.json、tokenizer.json、vocabulary.txt、model.bin 至 fw 目錄。包內不含模型。可只跑 python score.py 離線核分。

```sh
python -m pip install sherpa-onnx==2.0.4 faster-whisper==1.2.1 av==16.0.1 ctranslate2==4.9.5
python asr.py sense sv/model.int8.onnx sv/tokens.txt
python asr.py base fw
tesseract field.png stdout --psm 7 > ocr.txt
python score.py
```

要重製短片，在空目錄複製 voice.wav 和 build.sh，執行 bash build.sh。原語音使用 [Piper huayan](https://huggingface.co/rhasspy/piper-voices/tree/main/zh/zh_CN/huayan/medium) 配套 onnx 及 json，以 piper-tts 1.9.2 執行 python -m piper -m zh_CN-huayan-medium.onnx -f voice.wav <reference.txt。重新合成會有差異，精確對照請用隨包音訊。

## 下一岔路

有作者字幕就先按 014、015、030 對齊。只有可正常播放的影片時，先由本人確認權利並選取授權分頁，再以一集核對詞彙與漏畫面。兩者都沒有時維持缺件，擴充不同句型的盲測組，特別驗證刺繡和針腳。
