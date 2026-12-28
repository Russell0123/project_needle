# 你已連上 Needle 中控台

先執行 `python room.py guide` 看規則，再執行 `python room.py status` 與 `python room.py read`。
支援 MCP 的工具會從 `.mcp.json` 自動載入 `needle`，說明已內建在連線裡。

- Claude 預設以總控身分連線。其他 AI 請先設環境變數 `ROOM_AS=guest`，可讀、可發言，不能派工。
- 進度以 `BOARD.md` 為準，既定決策在 `CONTEXT.md`，對話在 `room/messages.jsonl`。不要直接改對話檔。
- 中控台沒開時執行 `Start-Room.cmd`。
