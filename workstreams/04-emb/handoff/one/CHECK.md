# Wilcom 驗收表｜one

共 1 個物件，畫布 50 × 50 mm。**Wilcom 匯入與轉換結果未驗**，請照實填。

1. 新設計匯入 `clean.svg`。先看物件數與尺寸；若比例不對，停下來記錄，不要手動縮放。
2. 轉換前先記「Use preset styles for traditional tools」是否勾選；它會影響轉換後的針法與底針。
3. 由順序 1 開始，逐一選向量 → 右鍵 Convert → 轉成下表類型，再填設定。
4. 核對 Color-Object List 的順序。匯入後 id 可能不保留，以順序和顏色認物件。
5. 還沒改設定前，先填「實測記錄」的轉換後原值；改完再填最後值。
6. 另存 EMB，關閉，重開磁碟上的檔，填「重開後核對」。

## 匯入與設定

| 順序／id | 該看到 | 尺寸 mm | 該設 | 對應 |
| --- | --- | --- | --- | --- |
| 1／piece0 | #165CA3 封閉填色形 | 30.00 × 20.00 | Complex Fill + Tatami；行距 0.4（Wilcom 預期填 0.8，實機量過才定案）；最大針長 4；角度 0°；底針關 | 官方 |

尺寸是輪廓外框，不含線寬與拉補償。拉補償 Studio 沒有設定，請記下 Wilcom 實際套用的值。

**行距先驗一次**：Studio 的行距是相鄰兩列的距離。Wilcom 文件有兩種說法（每列之間、兩個前進列之間）。填完後量連續十個列間距，除以十，得到相鄰列距。

**Tatami 預期要填兩倍，實機量過才定案**：依據是 Wilcom 官方部落格（2019 年，由總控查核）寫明量同方向的兩列。先填預期值；若量到的相鄰列距是 Studio 行距的兩倍，表示不該加倍，改填 Studio 原值，並記在備註。

## 實測記錄

Studio 沒有這些設定，所以沒有預期值。照畫面抄，不要用教學影片的數字代替。

- 預設樣式（Use preset styles for traditional tools）：☐ 開　☐ 關

每格填「轉換後原值／最後值」，單位 mm；開關填開或關。

| 順序／id | 可變針長開關 | 弦高 | Min Length | 實量相鄰列距 |
| --- | --- | --- | --- | --- |
| 1／piece0 | — | — | ＿／＿ | ＿ |

## 重開後核對

每格填實際值；和預期不同就寫出來。Tatami 行距列的是 Wilcom 欄位預期值（未驗）。

| 順序／id | 可單選 | 類型 | 顏色 | 行距 | 針長 | 角度 | 底針 | 孔數 | 尺寸 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1／piece0 | ＿ | ＿ | #165CA3→＿ | 0.8→＿ | 4→＿ | 0→＿ | 關→＿ | 0→＿ | 30.00 × 20.00→＿ |

- [ ] 可編輯測試：只選 piece0，行距欄位 0.8 → 0.9（定案值不同就從定案值加 0.1），重算後針數有變；另存、重開仍可選、欄位值不變，其他物件不變。

Wilcom 版本：＿　　總針數：＿　　備註：＿

## 依據

「官方」指文件有寫這個類型的用途；「推論」是找最接近的類型，針路不會相同。兩者都未實機驗證。

- [向量轉刺繡物件、Complex Turning 角度線](https://docs.wilcom.com/embroiderystudio/28/en/ProductHelp/Automatic/automatic/automatic-7.htm)
- [Complex Fill、Contour、Zigzag、Stitch spacing 定義](https://docs.wilcom.com/embroiderystudio/28/en/ProductHelp/glossary/glossary.htm)
- [Tatami 行距＝每列之間（e4 文件）](https://docs.wilcom.com/embroiderystudio/e4/en/MainHelp/Digitizing/stitches/Tatami_density.htm)
- [Tatami 行距＝兩個前進列之間（Program Split 頁）](https://docs.wilcom.com/embroiderystudio/28/en/ProductHelp/Decorative/patterns/patterns-9.htm)
- [Tatami 行距與 Min Length（29 版文件）](https://documentation.wilcom.com/embroiderystudio/29/en/ProductHelp/Digitizing/stitches/stitches-17.htm)
- [預設樣式開關（29 版文件）](https://documentation.wilcom.com/embroiderystudio/29/en/ProductHelp/Basics/settings/settings-7.htm)
- [底針類型](https://docs.wilcom.com/embroiderystudio/28/en/OnlineHelp/Quality/stabilizing/stabilizing-7.htm)
