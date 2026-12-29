"""用正式對話的副本開一個試用中控台，給改畫面時看效果。不碰正式資料，也不會呼叫 Codex。
用法：python room_demo.py 資料夾 [--port 8777] [--crowd]    資料夾會被清空重建；--crowd 加上長名字與更多成員"""
import argparse, json, os, shutil, sys, threading, time
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("folder"); p.add_argument("--port", default="8777"); p.add_argument("--crowd", action="store_true")
p.add_argument("--source", default=str(Path(__file__).resolve().parent))
o = p.parse_args()
data, src = Path(o.folder).resolve(), Path(o.source)
if data.exists() and any(data.iterdir()) and not (data / "demo.txt").exists():
    sys.exit("這個資料夾裡有別的東西，請換一個空的")
shutil.rmtree(data, ignore_errors=True)
data.mkdir(parents=True)
(data / "demo.txt").write_text("room_demo.py 的測試資料，可以刪除", "utf-8")
for f in ("room/messages.jsonl", "room/goals.json", "BOARD.md"):
    shutil.copy(src / f, data)
doc = next((d / "room/STUDIO.md" for d in (src, Path(__file__).resolve().parent) if (d / "room/STUDIO.md").exists()), None)
if doc:
    shutil.copy(doc, data)
os.environ.update(ROOM_DIR=str(data), ROOM_PORT=o.port)
import room

last = json.loads((data / "messages.jsonl").read_text("utf-8").splitlines()[-1])["id"]
crew = {k: {"name": n, "line": l, "thread": None, "cwd": None, "seen": last, "running": None} for k, n, l in (("gpt", "GPT", ""), ("codex1", "排針", "03"), ("codex2", "Windows", "05"), ("codex3", "實機", "04"))}
if o.crowd:
    crew |= {f"codex{i}": {**crew["gpt"], "name": n, "line": "01"} for i, n in ((4, "超級長名稱的成員測試一二三四"), (5, "VeryLongName_123"))}
(data / "state.json").write_text(json.dumps({"crew": crew}, ensure_ascii=False), "utf-8")


def fake_ask(agent, msg):
    agent.update(seen=msg["id"], running=msg["id"], activity="先核對座標換算，再重跑回歸測試，最後比對 DST 是否完全相同。")
    time.sleep(10**6)


def fake_usage():
    room.usage.update(Claude={"at": "02:36", "windows": [{"label": "5 小時", "left": 83, "reset": "12/29 07:00"}, {"label": "每週", "left": 95, "reset": "01/04 19:00"}]},
                      Codex={"at": "02:36", "windows": [{"label": "5 小時", "left": 19, "reset": "12/29 05:22"}, {"label": "每週", "left": 80, "reset": "01/04 08:29"}]})


def scene():
    time.sleep(1)
    room.report("claude", "正在做", "整理 04 的安裝步驟，等你回報畫面")
    room.report("claude:聯絡窗口", "待命", "把用量顯示的問題轉給工程師")
    room.report("claude:督導", "等使用者", "請確認新版成員區看不看得懂")
    room.report("claude:工程師", "正在做", "改成員區，讓每個人都有一句近況")
    room.sub_report("claude:工程師", "截圖檢查", "比對淺色與深色，看有沒有字被切掉")
    room.post("claude:督導", "@工程師 頭像先做，配色晚點再談。")
    room.post("claude:工程師", "@工程師二 右欄歸我，加點刪點這週收完；中控台那邊的收圖你來。", room="studio")
    room.post("claude:工程師二", "@工程師 收到，studio.py 我不碰。", room="studio")
    if o.crowd:
        room.sub_report("claude:工程師", "名字特別長的權限檢查 subagent", "逐項試每一種身分能不能派工、改進度板、驗收，並確認應該被拒絕的都真的被拒絕")
        room.claudes["claude:EMB 交接"].update(acted=1, report={"state": "正在做", "text": "把 Studio 設計打包成 Wilcom 可以直接轉換的檔案", "since": time.time() - 9000, "at": time.time() - 5400})
        room.assign("claude", "超級長名稱的成員測試一二三四", "整理教材", "整理。", "read", "01", None, "把五十集課程整理成可以直接查詢的索引", ["列出每集主題", "標出影片時間"])
        room.post("user", "@GPT 現在 EMB 那條線卡在哪？")


room.ask, room.usage_loop = fake_ask, fake_usage
threading.Thread(target=scene, daemon=True).start()
room.serve()
