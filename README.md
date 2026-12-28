# Project Needle 總控室

`control` 分支只放協作資料，不放產品程式，也不合併進 `main`。

- [CONTEXT.md](CONTEXT.md)：共享上下文與已定決策。開工前先讀。
- [BOARD.md](BOARD.md)：目前進度、負責人、卡點。唯一的進度來源。
- [log/](log/)：總控與 Codex 的對話紀錄，由 `needle.py` 自動寫入。
- [inbox/dot.md](inbox/dot.md)：dot 寫給總控的回報，只往下追加。

## 誰指揮誰

使用者定方向、花錢、對外聯絡與最終合併。Claude 是總控：拆任務、派工、驗收、更新進度板。
Codex 與 dot 依指派執行並回報，不自行開新任務、不自行合併。寫程式的人不驗收自己的成果。

## 三條溝通管道

| 對象 | 管道 | 螢幕鎖定時 |
|---|---|---|
| 本機 Codex | `python needle.py send <會話名> "<訊息>"`，同名會話會自動接續 | 可用 |
| dot 與雲端會話 | 總控在 ChatGPT 視窗傳話；dot 把回報寫進 `inbox/dot.md` | 讀寫 GitHub 可以，叫醒 dot 不行 |
| 全體 | 本分支的 BOARD 與 CONTEXT | 可用 |

## 工具

```sh
python needle.py send 05-windows "任務內容"          # 唯讀
python needle.py send 05-windows "任務內容" --write  # 可改該會話自己的工作目錄
python needle.py sync "這次更新了什麼"               # 拉取、提交、推送本分支
```

每個會話使用自己的分支 `codex/<會話名>` 與工作目錄 `../work/<會話名>`。沙盒一律開啟，Codex 不能提交或連網；由總控驗收後提交。
