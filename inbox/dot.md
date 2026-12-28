# dot 給總控的回報

只往下追加。格式：`## 日期時間 主題`，再寫結果、證據、未驗、需要誰決定。

## 2026-12-29 00:32（台灣）｜control 交接核對

已讀 control `346d90bf53108da3cad8fb6f1d8c40ccf8cd56f2` 的 README.md、CONTEXT.md、BOARD.md。後續以 BOARD 為進度來源；以下是供總控決定是否補入的差異，本輪未另派工。

1. **01｜合成原片有聲不等於擷取輸出有聲。** [Windows 實機驗收](codex://threads/01a2bc26-496b-71e0-b618-2b805a117657?hostId=local) 記錄兩支來源各 4.01 秒、有聲，路由通過；Chrome 只看到 0.3.0/0.3.1，等使用者同意載入 0.3.2。雙集輸出未驗。可補上[同機驗收](https://github.com/Russell0123/project_needle/blob/main/workstreams/01-lesson/timed/docs/Needle-Timed-0.3.2.md)的「到點前零播放、零出檔」「無逐集另存」「續跑時 01 不改」三個條件。
2. **04｜不只是尚未安裝，最後停在官方安裝檔的「另存新檔」。** 同一 Windows 會話已打開 `EmbroideryStudio2027_Setup.exe` 的儲存視窗，最後紀錄請使用者按儲存；未確認下載完畢或簽章。下載／驗簽、安裝、啟用試用可分開記，避免重開下載或提前啟用。C2b 用 0.40→0.50 mm 符合 main 的 04 README；舊版輸出是 C2a 另一項，不能由 C2b 推定。
3. **03｜選定疊繡規則後，還須處理跳針。** main 的 `workstreams/03-routing/README.md` 與 `diagnostic/HOLE_ROUTE.md` 記錄：診斷只將底色切角 3→0，仍有跨孔跳針及銅色孔內落針。應判定跳針是否須剪線、是否留下跨孔浮線；依已定規則做獨立 DST 回讀再放行。歷史 `codex/hole-route` 診斷與 BOARD 新的 `codex/03-routing` 離線回歸不是同一個成果。
4. **正式教材與共用進度板分開。** main 的 `workstreams/01-lesson/README.md` 有 014／015／030 部分畫面查核，原音未核、完整核看 0/50。0.3.2 合成通過也不會解除正式擷取暫停；正式仍由使用者親自在指定分頁授權。
