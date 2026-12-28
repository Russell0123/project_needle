# C2｜SVG 只成底圖時的 EPS 備援

**先用既有 SVG；只有 `one.svg` 和 `plain.svg` 都無法以向量選取時，才用 [`one-fallback.eps`](one-fallback.eps)。** 這是從原測具的 30 × 20 mm 矩形重建的裁切向量：一個封閉填色輪廓、四角、RGB `#165CA3`、沒有外框或點陣。EPS 以物件最小角為原點，不比較 SVG 的 50 × 50 mm 畫布位置。

## 在 Wilcom 的驗收

1. 新檔 → **File → Import Graphic**，選 EPS，取消 **As Bitmap**（若有），保持向量。若看不到，開 **View → Show Vectors**。先在 **Color-Object List** 確認只有一個可選取的向量物件，輪廓寬 30.00、高 20.00 mm，容差 ±0.10 mm。
2. 選中輪廓，右鍵 **Convert → Complex Fill**。確認為一個 Tatami 填針物件；設定本測具的基準行距 0.40 mm，再依[原驗收包](README.md)改成 0.60 mm（不要混用 C2 快速說明的 0.50 mm 測例），觀察針路重算。
3. 另存新 EMB，關閉再重開。要求仍能選到同一填針物件、編輯四角、看到 0.60 mm 行距，且輪廓未超出容差。若仍是點陣或不能選，記失敗，不以手描代替轉換。

官方文件：[匯入向量／As Bitmap](https://docs.wilcom.com/embroiderystudio/26/en/OnlineHelp/Automatic/vectors/Insert_vector_graphics.htm)｜[向量轉刺繡物件](https://docs.wilcom.com/embroiderystudio/28/en/OnlineHelp/Automatic/automatic/automatic-7.htm)。

## 已驗／未驗

隔離 Linux 以 `gs -q -dSAFER -dBATCH -dNOPAUSE -sDEVICE=bbox -dEPSCrop one-fallback.eps` 實際解析。Ghostscript 報告 HighRes bbox 為 `0.000000 0.000000 85.031997 56.699998 pt`，換算為 **29.9974 × 20.0025 mm**，通過 ±0.10 mm。**尚未在 Wilcom 匯入，未驗到可選物件、可編輯 EMB 或舊版本輸出。**
