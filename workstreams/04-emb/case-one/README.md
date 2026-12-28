# Project Needle｜一物件 EMB 轉接驗收

**先跑 N01、S01、D01。** 本包只有測試輸入，原生 EMB 須經同意後在合法 Wilcom 實機建立。所有實機欄均未測。最短候選路線為 one.svg 匯入向量 → 轉刺繡物件 → 調整填針 → 另存 EMB → 關閉再開。這條路線建立新物件，尚未證實會繼承 Ink/Stitch 屬性。僅供軟體檢驗，勿直接上機試繡。

## 三條路線

- **N 原生正對照**　在 50 × 50 mm 畫布手工建立一個無外框封閉 Complex Fill，四角 (10,15)、(40,15)、(40,35)、(10,35) mm。選 Tatami，固定行距 0.40 mm、針長上限 4 mm、角度 0°、底針關，選近似 #165CA3 的藍線並記色號。保存 N-base.emb，關閉後 Open。此案先確認該版本與權限能做物件編輯。
- **S 主要候選**　插入 one.svg，確定是單一 30 × 20 mm 向量，使用向量轉刺繡功能。若已整合 CorelDRAW，可用 Mode > Convert Graphics to Embroidery。先記自動轉出的類型、物件數與所有參數，再設定為 N 的基準。若須手動補參數，註「新建可編輯，參數需重設」。若成點陣圖或不接受擴充欄位，另跑 P 的 plain.svg，保留 S 的失敗紀錄。不得以手描替代轉換。
- **D 負對照**　Open one.dst，關閉物件辨識（如可選），記錄實際設定及等級。檢查能否直接選取填針輪廓及調行距。若只能選針，記「僅針跡」，結束此案。若系統辨識成物件，記「重建」，可另測重算與回存，不能算原生保真。DST 無本案色號和參數保留承諾。

## 一次只改行距

1. 在 evidence.csv 填 Help > About 組建、Design Properties 來源、Color-Object List 物件數。留 01-open.png。Reshape 檢查四角與尺寸，Object Properties 留 02-before.png。基準存為案號-base.emb。
2. 僅改行距 0.40 → 0.60 mm，套用後以逐針播放確認行變疏、針路重算。記前後針數，留 03-after.png。不得藉重新製版通過。若不能改行距，保留原畫面及原因。
3. Save As 另存案號-edit.emb，截下目標版本、警告，關閉文件再開磁碟檔。留 04-reopen.png。須仍可獨立選取同一填針物件、調節節點、行距仍 0.60 mm、輪廓 30 × 20 mm（容差 0.1 mm），角度、底針及色號未漂移。針數相同本身不足以判斷重算。逐項填通過、失敗或未測。
4. **版本分流**　01 是新端原生回讀。02 從同一已編輯的 01 檔只改 Save As 版本為 e4，留 02-edit.emb（加路線前綴），新端回讀。03 在真正的 e4 開同一份 02 檔，再只改行距回 0.40、重算、另存 03-return.emb、舊端再開及新端複驗。僅 02 通過不代表 e4 可讀。無 e4 選項或舊端則記未測。每案獨立資料夾，請勿覆寫來源。
5. **判讀**　N 通過才有正對照。S 通過只支持該組建把 SVG 轉成可編輯 EMB。需逐欄比較初轉值才可報參數是否一致。D 的辨識結果另列。無任何結果可代替 Needle 直接解析原生 EMB 的測試。

## 既有舊檔及官方依據

[MIT 固定快照](https://github.com/EmbroidePy/samples/tree/6e65f1ae8599b1e04d3e082aae1b86abed52ec9e) 的五份 random1-wilcom 樣本見同資料夾 Needle-EMB.md，依其雜湊確認。L 欄以新端各開一檔，僅選第一個可編輯填針，記物件序號與原值，只增加 0.10 mm 後另存再開，無填針記不適用。原摘要顯示 10 物件，不能當作單物件基準。檔名字尾不是已驗證版本。未附他人樣本。

Wilcom [圖稿格式](https://docs.wilcom.com/embroiderystudio/28/en/ProductHelp/Setup/machine-files/machine-files-17.htm) 列 SVG，[向量轉換](https://docs.wilcom.com/embroiderystudio/26/en/OnlineHelp/Summary/summary_-_create/Convert_vector_embroidery_objects.htm) 說明轉成刺繡物件。[來源分級](https://docs.wilcom.com/embroiderystudio/28/en/OnlineHelp/Basics/basics/basics-15.htm) 區分 A 原生與 C 針跡重建。[e4 另存說明](https://docs.wilcom.com/embroiderystudio/e4/en/MainHelp/Summary/summary_-_designs/Save_design_files.htm) 說明不同原生版本選擇。文件跨代，實際功能依組建記錄。

## 雲端已驗

委派標記 fb89594，所給 Needle-Studio-EMB-first.zip SHA-256 為 436e2b837348f3d0298fef4bffe0724b9f21d1ef788ecaaf151f1994f0ea0e00。以封存檔識別，未從 Git 獨立核定提交。one.json 經 studio_core.svg 產生 one.svg，僅一個封閉路徑。pn03.json 經 pn03/needle.py 產生 plain.svg 及 one.dst。兩者幾何相同，DST 由 PN-03 獨立產生，未經 Wilcom 或 Studio 的 Ink/Stitch 後端。studio_dst_check.decode 與 pyembroidery 1.5.1 逐點一致，459 筆縫針、一色段，另有 2 次跳針和 1 個結束命令，外框 30 × 20 mm。這些數字只適用於所附 DST。
