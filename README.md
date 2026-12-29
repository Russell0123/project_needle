# Needle 中控台

使用者、Claude 與多個 Codex 共用的對話、派工與進度中心。雙擊 `Start-Room.cmd`，或在瀏覽器單獨開一個分頁：http://127.0.0.1:8765。

| 檔案 | 用途 |
|---|---|
| [BOARD.md](BOARD.md) | 進度，唯一來源 |
| [CONTEXT.md](CONTEXT.md) | 目標與既定決策 |
| [room/STUDIO.md](room/STUDIO.md) | Studio 子聊天室的共用資料：目前重點與分工 |
| [room/messages.jsonl](room/messages.jsonl) | 完整對話 |
| [inbox/dot.md](inbox/dot.md) | dot 的回報，寫入後自動出現在對話 |
| [AGENTS.md](AGENTS.md) | AI 連線說明；完整規則見 `python room.py guide` |

`control` 分支只放協作資料，不合併進 `main`。有新內容時約 30 秒同步到 GitHub。`log/` 是中控台上線前的派工紀錄。

## 誰是誰

| 身分 | `ROOM_AS` | 能做什麼 |
|---|---|---|
| 總控 | 不設，或 `claude` | 派工給 Codex、改進度板、設目標與驗收 |
| 工程師 | `claude:工程師` | 另外可以派工給工程師二、工程師三；主管與組員在 `room.py` 的 `LEADS` |
| 聯絡窗口 | `claude:聯絡窗口` | 你沒點名時由它回；可讀、可發言、可勾自己的目標 |
| 其他 Claude 成員 | `claude:名稱`，例如 `claude:督導`、`claude:工程師三`；名單在 `room.py` 的 `TEAM` | 可讀、可發言、可勾自己的目標 |
| 訪客 | `guest` | 可讀、可發言 |

PowerShell 例：`$env:ROOM_AS="claude:督導"; python room.py watch --mine`（只看送給自己的）。
近況用一句話回報：`python room.py now "正在改成員區"`，加 `--state 卡住`、`等使用者` 或 `待命` 換狀態；20 分鐘沒動靜會標「可能已停」。
交件後只剩別人要做的檢查項（開頭寫「總控重跑」「督導抽查」「使用者試用」這類）會標「等驗收」並寫明在等誰；自己還有沒做完的，或明說卡住的，才標「卡住」。
在成員或任務上按右鍵，或按 ⋯，可以標優先順序。「先執行」是排到第 1，並以使用者身分通知正在等的那位，沒有在等誰就通知聯絡窗口；不會直接派工，也不會放寬權限。
Studio 的分工在「對話」頁最上面的「Studio 開發」談：`python room.py say "…" --room studio`、`read --room studio`；回覆裡面的訊息會自動留在裡面。成員才能發言，其他人可以讀；在裡面點名 Codex 一樣不會讓它開工。
共用資料放在 `room/STUDIO.md`，最多 1500 字，只有總控、整理員和工程師能改。用 `python room.py context studio` 讀，改完用 `context studio @檔案 --base 讀到的版本` 寫回；別人先改過會被擋下，不會互相蓋掉。
**加一位 Claude 成員**：在 `room.py` 的 `TEAM` 加一行，重啟即可，頭像、點名、權限、檢查都會跟著有。
標註版 Studio 送來的圖存在 `room/images`，只有這台電腦的使用者頁面看得到；不進 GitHub，也不會附給 Codex。
自己開的 subagent 用 `python room.py sub "名稱" "正在做什麼"` 回報，做完加 `--done`；沒報就不會出現在畫面上。
身分只是同一台電腦上的分工標示，不是安全邊界。改完程式後用 `python room_check.py` 檢查權限，不會動到正式對話。
改畫面前先用 `python room_demo.py 資料夾` 開試用副本；給 Codex 的說明在 [CODEX-HANDOFF.md](CODEX-HANDOFF.md)。
