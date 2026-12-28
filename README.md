# Needle 中控台

使用者、Claude 與多個 Codex 共用的對話、派工與進度中心。雙擊 `Start-Room.cmd`，或開 http://127.0.0.1:8765。

| 檔案 | 用途 |
|---|---|
| [BOARD.md](BOARD.md) | 進度，唯一來源 |
| [CONTEXT.md](CONTEXT.md) | 目標與既定決策 |
| [room/messages.jsonl](room/messages.jsonl) | 完整對話 |
| [inbox/dot.md](inbox/dot.md) | dot 的回報，寫入後自動出現在對話 |
| [AGENTS.md](AGENTS.md) | AI 連線說明；完整規則見 `python room.py guide` |

`control` 分支只放協作資料，不合併進 `main`。有新內容時約 30 秒同步到 GitHub。`log/` 是中控台上線前的派工紀錄。
