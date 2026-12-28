# Wilcom 驗收表｜sample-badge

共 4 個物件，畫布 50 × 50 mm。**Wilcom 匯入與轉換結果未驗**，請照實填。

1. 新設計匯入 `clean.svg`。先看物件數與尺寸；若比例不對，停下來記錄，不要手動縮放。
2. 由順序 1 開始，逐一選向量 → 右鍵 Convert → 轉成下表類型，再填設定。
3. 核對 Color-Object List 的順序。匯入後 id 可能不保留，以順序和顏色認物件。
4. 另存 EMB，關閉，重開磁碟上的檔，填第二張表。

## 匯入與設定

| 順序／id | 該看到 | 尺寸 mm | 該設 | 對應 |
| --- | --- | --- | --- | --- |
| 1／piece0 | #17354B 開放線條 | 44.00 × 44.00 | Run；針長 2.5 | 官方 |
| 2／piece1 | #087B72 封閉填色形，中間 1 個孔，孔內無色 | 30.00 × 22.00 | Complex Fill + Tatami；行距 0.65；最大針長 2.9；角度 0°；底針開（類型依布料選） | 官方 |
| 3／piece2 | #E37838 封閉填色形 | 30.00 × 4.02 | Complex Turning + Satin；間距 0.4；關 Auto Spacing；底針關 | 官方 |
| 4／piece3 | #A04662 開放線條 | 30.00 × 3.00 | Triple Run（Run Count 3）；針長 2.5 | 官方 |

尺寸是輪廓外框，不含線寬與拉補償。拉補償 Studio 沒有設定，請記下 Wilcom 實際套用的值。

**行距先驗一次**：Studio 的行距是相鄰兩列的距離。Wilcom 文件有兩種說法（每列之間、兩個前進列之間）。填完後量相鄰兩列；若只有設定值的一半，Wilcom 欄位改填兩倍，並記在備註。

**平包針角度線**：雙軌已合成一個封閉輪廓，因為兩條開放線轉換後會是兩條線，不是一個包針面。轉 Complex Turning 時，依下列兩端點輸入角度線（左上角為原點，y 向下，mm）：

- piece2：(10, 38)→(10, 40)、(17, 40)→(17, 42)、(25, 38)→(25, 41)、(33, 40)→(33, 42)、(40, 38)→(40, 40)

## 重開後核對

每格填實際值；和預期不同就寫出來。

| 順序／id | 可單選 | 類型 | 顏色 | 行距 | 針長 | 角度 | 底針 | 孔數 | 尺寸 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1／piece0 | ＿ | ＿ | #17354B→＿ | — | 2.5→＿ | — | — | 0→＿ | 44.00 × 44.00→＿ |
| 2／piece1 | ＿ | ＿ | #087B72→＿ | 0.65→＿ | 2.9→＿ | 0→＿ | 開→＿ | 1→＿ | 30.00 × 22.00→＿ |
| 3／piece2 | ＿ | ＿ | #E37838→＿ | 0.4→＿ | — | — | 關→＿ | 0→＿ | 30.00 × 4.02→＿ |
| 4／piece3 | ＿ | ＿ | #A04662→＿ | — | 2.5→＿ | — | — | 0→＿ | 30.00 × 3.00→＿ |

- [ ] 可編輯測試：只選 piece1，行距 0.65 → 0.75，重算後針數有變；另存、重開仍可選、仍為 0.75，其他物件不變。

Wilcom 版本：＿　　總針數：＿　　備註：＿

## 依據

「官方」指文件有寫這個類型的用途；「推論」是找最接近的類型，針路不會相同。兩者都未實機驗證。

- [向量轉刺繡物件、Complex Turning 角度線](https://docs.wilcom.com/embroiderystudio/28/en/ProductHelp/Automatic/automatic/automatic-7.htm)
- [CorelDRAW 轉換、Turning Satin 標記、拉補償加倍](https://docs.wilcom.com/embroiderystudio/28/en/ProductHelp/Automatic/automatic/automatic-6.htm)
- [Run、Triple Run](https://docs.wilcom.com/embroiderystudio/28/en/ProductHelp/Digitizing/stitches/stitches-3.htm)
- [Run Count 預設三次](https://docs.wilcom.com/embroiderystudio/28/en/ProductHelp/Digitizing/stitches/stitches-5.htm)
- [Complex Fill、Contour、Zigzag、Stitch spacing 定義](https://docs.wilcom.com/embroiderystudio/28/en/ProductHelp/glossary/glossary.htm)
- [Tatami 行距＝每列之間（e4 文件）](https://docs.wilcom.com/embroiderystudio/e4/en/MainHelp/Digitizing/stitches/Tatami_density.htm)
- [Tatami 行距＝兩個前進列之間（Program Split 頁）](https://docs.wilcom.com/embroiderystudio/28/en/ProductHelp/Decorative/patterns/patterns-9.htm)
- [Satin 關閉 Auto Spacing 才能填固定間距](https://docs.wilcom.com/embroiderystudio/28/en/OnlineHelp/Digitizing/stitches/stitches-9.htm)
- [底針類型](https://docs.wilcom.com/embroiderystudio/28/en/OnlineHelp/Quality/stabilizing/stabilizing-7.htm)
