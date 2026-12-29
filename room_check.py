"""檢查中控台的身分與權限。用暫存資料夾自開一個伺服器，不碰正式對話，也不呼叫 Codex。
用法：python room_check.py（系統暫存資料夾不能寫時，用 ROOM_CHECK_DIR 指定一個能寫的）"""
import base64, io, json, os, shutil, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
DATA = Path(tempfile.mkdtemp(prefix="room-check-", dir=os.environ.get("ROOM_CHECK_DIR")))
PORT = 8778
os.environ.update(ROOM_DIR=str(DATA), ROOM_PORT=str(PORT), PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
for k in ("ROOM_AS", "ROOM_TOKEN"):
    os.environ.pop(k, None)

import room

ran, gate = [], threading.Event()


def fake_ask(agent, msg):  # 取代真的 Codex，只記下誰被叫去開工
    ran.append((agent["key"], msg["id"]))
    agent.update(seen=msg["id"], running=msg["id"])
    gate.wait(5)


real_ask = room.ask
room.ask, room.usage_loop = fake_ask, lambda: None
(DATA / "messages.jsonl").write_text(json.dumps({"id": 1, "at": "2026-01-01 00:00:00", "from": "claude", "to": "user", "mode": "read", "kind": "message", "text": "舊格式"}, ensure_ascii=False) + "\n", "utf-8")
(DATA / "state.json").write_text(json.dumps({"claude": 0}), "utf-8")
threading.Thread(target=room.serve, daemon=True).start()

failed = 0


def check(what, ok):
    global failed
    failed += not ok
    print(("通過  " if ok else "失敗  ") + what)


def hit(who, path, body=None, token=None, host=None, kind="application/json"):
    token = token if token is not None else next((t for t, k in room.tokens.items() if k == who), "")
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", None if body is None else json.dumps(body).encode() if body else b"", {"X-Room-Token": token, "Content-Type": kind, **({"Host": host} if host else {})})
    for left in (2, 1, 0):
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as exc:
            return exc.code, json.load(exc)
        except (ConnectionError, urllib.error.URLError):  # 伺服器沒讀完內容就拒絕時，Windows 偶爾會先切斷連線
            if not left:
                raise


def cli(who, *args):
    env = {**os.environ, **({"ROOM_AS": who} if who else {})}
    p = subprocess.run([sys.executable, str(room.HERE / "room.py"), *args], env=env, capture_output=True, text=True, encoding="utf-8", timeout=30)
    return p.returncode, p.stdout + p.stderr


for _ in range(100):
    if "gpt" in room.crew:
        break
    time.sleep(0.05)
time.sleep(0.3)
line = room.board_rows()[0][0].split()[0]
B, W, D, E, E2 = "claude", "claude:聯絡窗口", "claude:督導", "claude:工程師", "claude:工程師二"
others = [k for k in room.ROLES if k != B]  # 新加的成員自動一起檢查
goal = {"line": line, "goal": "測試", "steps": ["一", "二"]}
task = {"to": "GPT", "title": "t", "text": "x", **goal}

print("\n連線")
check("剛開機時沒有人在線", not any(c["online"] for c in room.snapshot(0)["claudes"]))
check("沒有權杖被拒絕", hit("", "/api/messages?after=0", token="")[0] == 403 and hit("", "/api/send", {}, token="")[0] == 403)
check("錯的權杖被拒絕", hit("", "/api/send", {}, token="nope")[0] == 403)
check("別的主機名稱被拒絕", hit("user", "/api/messages?after=0", host="evil.example")[0] == 403 and hit("user", "/api/send", {}, host="evil.example")[0] == 403)
check("每個身分的權杖都不同", len({t for t in room.tokens}) == len(room.ROLES) + 2)

print("\n只有總控能做")
code, g = hit(B, "/api/goal", {**goal, "who": "督導"})
check("總控能替督導設目標", code == 200 and g["who"] == D)
gid = g["id"]
before = room.BOARD.read_text("utf-8")
for who in [*others, "guest"]:
    n = room.names()[who]
    check(f"{n} 不能派工", hit(who, "/api/task", task)[0] == 400)
    check(f"{n} 不能設目標", hit(who, "/api/goal", goal)[0] == 400)
    check(f"{n} 不能改進度板", hit(who, "/api/board", {"line": line, "state": "完成"})[0] == 400)
    check(f"{n} 不能驗收、退回或轉手", all(hit(who, "/api/goal/check", {"goal": gid, **x})[0] == 400 for x in ({"state": "完成"}, {"undo": [1]}, {"who": who})))
    check(f"{n} 不能加人或停止別人", hit(who, "/api/agents", {"name": "新人"})[0] == 400 and hit(who, "/api/stop", {"key": "gpt"})[0] == 400)
check("使用者頁面也不能派工、設目標、改進度板", all(hit("user", p, b)[0] == 400 for p, b in (("/api/task", task), ("/api/goal", goal), ("/api/board", {"line": line}))))
check("進度板沒有被動過", room.BOARD.read_text("utf-8") == before)

print("\n小組主管")
Z = "claude:工程師三"
mine = {"to": "工程師二", "title": "補按鈕", "text": "照目標做，順便告訴 @GPT", "line": line, "goal": "按鈕都有反應", "steps": ["逐顆按過"]}
jobs = len(ran)
code, t2 = hit(E, "/api/task", mine)
check("工程師能派工給工程師二，附上目標與檢查項", code == 200 and t2["to"] == [E2] and t2["from"] == E and "逐顆按過" in t2["context"])
check("工程師能派工給工程師三，身分代號也行", all(hit(E, "/api/task", {**mine, "to": x})[1].get("to") == [Z] for x in ("工程師三", Z)))
check("工程師二用 read 看得到目標與檢查項", "逐顆按過" in cli(E2, "read", "--after", str(t2["id"] - 1))[1])
check("命令列也能派", cli(E, "task", "工程師二", "補按鈕", "照目標做", "--line", line, "--goal", "g", "--step", "s")[0] == 0 and room.messages[-1]["to"] == [E2])
count = len(room.messages), len(room.goals())
check("工程師不能派給 Codex、總控、督導、自己或別人", all(hit(E, "/api/task", {**mine, "to": x})[0] == 400 for x in ("GPT", "gpt", *room.crew, "總控", B, "督導", "整理員", "工程師", E, "使用者", "all")))
check("組員、督導、聯絡窗口與使用者頁面不能派給工程師們", all(hit(w, "/api/task", {**mine, "to": x})[0] == 400 for w in (E2, Z, D, W, "user", "guest") for x in ("工程師二", "工程師三", "工程師")))
room.tokens["codex-lead"] = "codex2"
check("Windows 是主管，但不能派工給任何人", all(hit("codex2", "/api/task", {**mine, "to": x}, token="codex-lead")[0] == 400 for x in ("GPT", "排針", "工程師二")))
room.tokens.pop("codex-lead")
check("工程師仍不能改進度板、設別人的目標、驗收或停止 Codex", all(hit(E, p, b)[0] == 400 for p, b in (("/api/board", {"line": line, "state": "完成"}), ("/api/goal", {**goal, "who": "工程師二"}), ("/api/goal/check", {"goal": t2["goal"], "state": "完成"}), ("/api/stop", {"key": "gpt"}), ("/api/agents", {"name": "新人"}))) and room.BOARD.read_text("utf-8") == before)
check("被擋下的沒有留下訊息或目標", (len(room.messages), len(room.goals())) == count)
check("工程師能接續自己組的目標，不能拿別人的", hit(E, "/api/task", {**mine, "goal_id": t2["goal"]})[0] == 200 and hit(E, "/api/task", {**mine, "goal_id": gid})[0] == 400 and next(g for g in room.goals() if g["id"] == gid)["who"] == D)
hit(B, "/api/goal/check", {"goal": t2["goal"], "done": [1], "state": "完成"})
check("總控驗收完成的，工程師不能重開", hit(E, "/api/task", {**mine, "goal_id": t2["goal"]})[0] == 400)
time.sleep(0.2)
check("工程師派工不會讓任何 Codex 開工", len(ran) == jobs)
leads = room.snapshot(0)["leads"]
check("工程師二、三由工程師指揮", leads.get(E2) == leads.get(Z) == E and E not in leads and B not in leads and D not in leads)
check("GPT、排針由 Windows 指揮", room.LEADS["codex2"] == ["gpt", "codex1"] and "codex2" not in leads)
check("派工一定要有目標", hit(B, "/api/task", {**task, "goal": "", "steps": []})[0] == 400)

print("\n勾選目標")
check("督導能勾自己的", hit(D, "/api/goal/check", {"goal": gid, "done": [1], "note": "看線"})[1]["steps"][0]["done"])
check("工程師不能勾督導的", hit(E, "/api/goal/check", {"goal": gid, "done": [2]})[0] == 400)
check("沒全勾完，總控也不能標完成", hit(B, "/api/goal/check", {"goal": gid, "state": "完成"})[0] == 400)
hit(D, "/api/goal/check", {"goal": gid, "done": [2]})
check("總控能驗收", hit(B, "/api/goal/check", {"goal": gid, "state": "完成"})[1]["state"] == "完成")

print("\n完成時間")
mark = lambda **b: hit(B, "/api/goal/check", {"goal": gid, **b})[1]
real, ticks = room.now, iter(range(60))
room.now = lambda: f"2026-01-01 00:00:{next(ticks):02}"
t = mark(undo=[1, 2], state="進行中")
check("取消勾選與重開會清掉時間", "done_at" not in t and not any("at" in x for x in t["steps"]))
first = mark(done=[1])["steps"][0].get("at")
t = mark(done=[1, 2])
check("勾選會記時間，重複勾不改", first and t["steps"][0]["at"] == first and t["steps"][1]["at"] > first and "done_at" not in t)
end = mark(state="完成").get("done_at")
check("標完成會記時間，重複標不改", end and mark(state="完成", note="再標一次")["done_at"] == end)
check("總控重開後再完成是新時間", "done_at" not in mark(state="進行中") and mark(state="完成")["done_at"] > end)
rows = room.goals()
old = next(x for x in rows if x["id"] == gid)
[x.pop(k, None) for x in (old, *old["steps"]) for k in ("at", "done_at", "since")]
old["at"] = "2025-12-31 00:00:00"
room.save_goals(rows)
t = mark(done=[1], state="完成")
check("舊資料讀得進來，也不補造時間", t["state"] == "完成" and "done_at" not in t and not any("at" in x for x in t["steps"]))
room.now = real

print("\n訊息送給誰")
send = lambda who, text, **kw: hit(who, "/api/send", {"text": text, **kw})[1]
check("使用者沒點名，給聯絡窗口", send("user", "大家好")["to"] == [W])
check("@督導 給督導", send("user", "@督導 你好")["to"] == [D])
check("@EMB 交接 給 EMB 交接", send("user", "@EMB 交接 你好")["to"] == ["claude:EMB 交接"])
check("舊稱呼 @Claude 給總控", send("user", "@Claude 你好")["to"] == [B] and send("user", "@總控 你好")["to"] == [B])
check("@claude:督導 給督導，不會誤給總控", send("user", "@claude:督導 你好")["to"] == [D])
check("@工程師二 只給工程師二，@工程師 只給工程師", send("user", "@工程師二 你好")["to"] == [E2] and send("user", "@工程師 你好")["to"] == [E])
check("兩個工程師一起點名，各收一次", send("user", "@工程師二 @工程師 你好")["to"] == [E2, E])
check("督導發言記在督導名下，要不到寫入權限", (lambda m: m["from"] == D and m["mode"] == "read")(send(D, "@總控 回報", mode="write")))
for who in [*others, "guest"]:
    send(who, "@GPT 開工")
time.sleep(0.3)
check("其他 Claude 與訪客點名 Codex，不會讓它開工", not ran)
m = send(B, "@GPT 開工")
time.sleep(0.3)
check("總控點名才會開工", ran == [("gpt", m["id"])])
m = send("user", "@GPT 進度？")
time.sleep(0.2)
s = hit("user", "/api/messages?after=0")[1]
check("Codex 忙碌時，系統自動回報使用者", s["messages"][-1]["from"] == "system" and s["messages"][-1]["reply"] == m["id"])
gate.set()
check("舊格式訊息仍讀得到", s["messages"][0]["to"] == ["user"])

print("\n近況回報")
say_now = lambda who, state, text="": hit(who, "/api/now", {"state": state, "text": text})[0]
look = lambda k: room.standing(k, room.goals())
check("工程師回報正在做", say_now(E, "正在做", "改成員區") == 200 and look(E)["state"] == "work" and look(E)["text"] == "改成員區")
room.claudes[E]["acted"] = room.claudes[E]["report"]["at"] = int(time.time()) - room.QUIET - 60
check("太久沒回報，標成可能已停", look(E)["state"] == "stale")
hit(E, "/api/messages?after=999999999")
check("只是掛著收訊息，不算還在做", look(E)["state"] == "stale")
check("等使用者、卡住都看得出來", say_now(E, "等使用者", "請看畫面") == 200 and look(E)["state"] == "wait" and say_now(E, "卡住", "少權限") == 200 and look(E)["state"] == "stuck")
check("待命會留著上次做的事", say_now(E, "待命") == 200 and look(E) ["state"] == "idle" and look(E)["text"] == "少權限")
check("沒寫內容、亂寫狀態、訪客與使用者頁面都被拒絕", all(x == 400 for x in (say_now(E, "正在做"), say_now(E, "隨便", "x"), say_now("guest", "正在做", "x"), say_now("user", "正在做", "x"))))
g = hit(B, "/api/goal", {**goal, "who": "GPT"})[1]
check("檢查項沒做完，不能標待驗收", hit(B, "/api/goal/check", {"goal": g["id"], "state": "待驗收"})[0] == 400)
rows = room.goals(); rows[-1]["state"] = "待驗收"; room.save_goals(rows)
check("舊資料裡沒做完的待驗收，讀出來是卡住", room.goals()[-1]["state"] == "卡住" and look("gpt")["state"] in ("stuck", "work"))

print("\n等驗收與卡住")


def handed(*steps, said=None, latest=True):
    """設一個目標（文字, 有沒有勾），然後交件。"""
    g = hit(B, "/api/goal", {**goal, "who": "GPT", "steps": [t for t, _ in steps]})[1]
    hit(B, "/api/goal/check", {"goal": g["id"], "done": [i for i, (_, ok) in enumerate(steps, 1) if ok]})
    room.crew["gpt"].update(report=said and {"state": said, "text": "少權限", "since": 1, "at": 1}, report_latest=latest, busy=False)
    room.finish_goal(room.crew["gpt"], next(x for x in room.goals() if x["id"] == g["id"]))
    return next(x for x in room.snapshot(0)["goals"] if x["id"] == g["id"])


who_waits = lambda g: [w["who"] for w in g["waits"]]
OUT = ("總控外部重跑通過", False)
until = time.time() + 6
while room.crew["gpt"]["busy"] and time.time() < until:
    time.sleep(0.05)
h = handed(("做完", True), OUT)
check("只剩總控重跑，是等驗收，也寫明等總控", h["state"] == "待驗收" and who_waits(h) == [B] and look("gpt")["state"] == "review" and look("gpt")["waits"][0]["who"] == B)
check("只剩督導抽查，是等督導", who_waits(handed(("做完", True), ("督導抽查沒有編造", False))) == [D])
check("只剩使用者試用，是等使用者", handed(("做完", True), ("使用者實際用過一次", False))["state"] == "等使用者" and look("gpt")["state"] == "wait")
check("全部勾完，是等總控驗收", who_waits(handed(("做完", True))) == [B])
check("自己還有沒做完的，仍是卡住", handed(("做完", False), OUT)["state"] == "卡住" and look("gpt")["state"] == "stuck")
check("提到使用者但不是檢查動作，不算等別人", handed(("使用者的話所有成員都看得到", False))["state"] == "卡住")
check("最後明說卡住，不會變成等驗收", handed(("做完", True), OUT, said="卡住")["state"] == "卡住")
check("先卡住、後來做完，就是等驗收", handed(("做完", True), OUT, said="卡住", latest=False)["state"] == "待驗收" and look("gpt")["state"] == "review")
h = handed(("做完", True), OUT)
check("總控明說卡住，照總控的", hit(B, "/api/goal/check", {"goal": h["id"], "state": "卡住"})[0] == 200 and room.goals()[-1]["state"] == "卡住")
rows = room.goals()
rows[-1].pop("stuck")
room.save_goals(rows)
check("舊資料被誤標的卡住，讀出來是等驗收", room.goals()[-1]["state"] == "待驗收")
hit(B, "/api/goal/check", {"goal": h["id"], "done": [2], "state": "完成"})
check("驗收完就回到待命", look("gpt")["state"] == "idle")

print("\n優先順序")
order = lambda: [p["key"] for p in hit("user", "/api/messages?after=999999999")[1]["priority"]]
rank = lambda who, key, to=0, **kw: hit(who, "/api/priority", {"key": key, "to": to, **kw})
g1, g2 = handed(("做", False)), handed(("做完", True), OUT)
k1, k2 = f"goal:{g1['id']}", f"goal:{g2['id']}"
check("可以標順序，也能插到前面", all(rank("user", k, n)[0] == 200 for k, n in ((k1, 1), ("gpt", 2), (k2, 1))) and order() == [k2, k1, "gpt"])
check("改順序與取消", rank("user", "gpt", 1)[0] == 200 and order() == ["gpt", k2, k1] and rank("user", k2, 0)[0] == 200 and order() == ["gpt", k1])
last, jobs = len(room.messages), len(ran)
code, got = rank("user", k2, run=True)
m = room.messages[-1]
check("先執行排第 1；在等總控的，才由使用者通知總控", code == 200 and order()[0] == k2 and len(room.messages) == last + 1 and m["from"] == "user" and m["to"] == [B] and "在等總控驗收" in m["text"])
check("重按先執行不重複通知", rank("user", k2, run=True)[1]["told"] is None and len(room.messages) == last + 1)
rank("user", k1, run=True)
time.sleep(0.2)
check("沒有在等總控的，通知聯絡窗口，不打擾總控", room.messages[-1]["to"] == [W])
check("先執行不會直接叫 Codex 開工，卡住的會寫明不是核准", len(ran) == jobs and "目前卡住" in room.messages[-1]["text"] and "不是核准" in room.messages[-1]["text"])
h = handed(("做完", True), ("督導抽查沒有編造", False))
rank("user", f"goal:{h['id']}", run=True)
check("在等督導的，直接通知督導", room.messages[-1]["to"] == [D])
rank("user", f"goal:{h['id']}", 0)
check("聯絡窗口驗收也認得", who_waits(handed(("做完", True), ("聯絡窗口驗收", False))) == [W])
check("只有使用者能按先執行", all(rank(w, k2, run=True)[0] == 400 for w in (B, *others, "guest")))
check("其他成員與訪客不能改順序", all(rank(w, k2, 1)[0] == 400 for w in (*others, "guest")))
check("亂寫的對象與順序被拒絕", rank("user", "goal:9999", 1)[0] == 400 and rank("user", "nobody", 1)[0] == 400 and rank("user", k1, -1)[0] == 400)
check("順序有存檔，重開讀得到", [p["key"] for p in json.loads(room.STATE.read_text("utf-8"))["priority"]] == order())
check("總控看狀態時列得出順序", "使用者標的優先順序\n1. 目標" in cli("", "status")[1])
hit(B, "/api/goal/check", {"goal": g2["id"], "done": [2], "state": "完成"})
check("做完的任務自動退出順序", k2 not in order())

print("\n標註圖")
from PIL import Image


def png(kind="PNG", size=(60, 40), **kw):
    b = io.BytesIO()
    Image.new("RGB", size, "red").save(b, kind, **kw)
    return base64.b64encode(b.getvalue()).decode()


note = {"note": "@GPT 這裡歪了", "selection": "第 3 件", "version": "v1", "key": "a" * 32, "png": png()}
mark_ = lambda who="user", **b: hit(who, "/api/annotation", {**note, **b})
last, jobs = len(room.messages), len(ran)
one, two = mark_(), mark_()
m = room.messages[-1]
check("使用者能送標註，重送只收一筆", one[0] == 200 and one == two and len(room.messages) == last + 1 and m["from"] == "user" and m["to"] == [B])
check("檔名由伺服器產生，圖存在 images", m["image"] != "a" * 32 + ".png" and [p.name for p in (DATA / "images").iterdir()] == [m["image"]])
time.sleep(0.2)
check("標註裡寫 @GPT 也不會讓 Codex 開工", len(ran) == jobs)


def picture(who, name=m["image"]):
    token = next(t for t, k in room.tokens.items() if k == who)
    try:
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/api/images/{name}", headers={"X-Room-Token": token}), timeout=10) as r:
            return r.status
    except urllib.error.HTTPError as exc:
        return exc.code


room.tokens["codex-check"] = "gpt"
check("只有使用者頁面讀得到圖，Codex 與其他人都不行", picture("user") == 200 and all(picture(w) == 403 for w in ("gpt", "guest", B, *others)))
check("其他人不能冒用使用者送標註", all(mark_(w, key="b" * 32)[0] == 403 for w in ("gpt", "guest", B, *others)))
room.tokens.pop("codex-check")
check("不能用路徑跳出圖片資料夾", picture("user", "../state.json") == 404 and picture("user", "..%2Fstate.json") == 404)
check("不是 PNG、壞圖、缺說明、亂寫編號都被拒絕", all(mark_(key="c" * 32, **b)[0] == 400 for b in ({"png": png("JPEG")}, {"png": "Zm9v"}, {"note": " "}, {"note": "x" * 501})) and mark_(key="../x")[0] == 400)
check("不是 JSON 或別的主機名稱被拒絕", hit("user", "/api/annotation", note, kind="text/plain")[0] == 415 and hit("user", "/api/annotation", note, host="evil.example")[0] == 403)
check("像素太多被拒絕", mark_(key="d" * 32, png=png(size=(6000, 4001)))[0] == 400)
check("被拒絕的都沒有留下檔案或訊息", len(list((DATA / "images").iterdir())) == 1 and len(room.messages) == last + 1)
where = str(DATA / "images" / m["image"])
seen_by = lambda who: cli(who, "read", "--after", str(m["id"] - 1))[1]
check("總控與各 Claude 用 read 看得到圖檔路徑", all(where in seen_by(w) for w in ("", W, D, E2)) and Path(where).is_file())
check("訪客看不到圖檔路徑", "標註圖" not in seen_by("guest") and note["selection"] in seen_by("guest"))
os.environ["ROOM_TOKEN"] = "x"
check("Codex 看不到圖檔路徑", "標註圖" not in room.show(m, room.names()))
os.environ.pop("ROOM_TOKEN")
check("即時收訊息也會印路徑，沒有圖的不印", where in room.show(m, room.names(), 500) and "標註圖" not in room.show(room.messages[0], room.names(), 500))
check("標註圖不進 Git", "room/images/" in (room.HERE / ".gitignore").read_text("utf-8").split())

print("\nStudio 子聊天室")
page_ = (room.HERE / "room.html").read_text("utf-8")
E3, X = "claude:工程師三", "claude:EMB 交接"
talk = lambda who, text, room_="studio", **kw: hit(who, "/api/send", {"text": text, "room": room_, **kw})
insiders = room.ROOMS["studio"]["members"]
room.tokens.update({"codex-gpt": "gpt"})
check("工程師、工程師二、工程師三與做 Studio 的 Codex 都是成員", {E, E2, E3, "gpt", "codex1", "codex2"} <= set(insiders))
NEW = {f"claude:{n}": n for n in ("工程師三", "整理員", "體驗審查", "複驗")}
snap = {c["key"]: c for c in room.snapshot(0)["claudes"]}
check("四位新成員都在名單上，沒回報過就不寫成工作中", all(k in snap and snap[k]["state"] == "idle" and not snap[k].get("text") and not snap[k]["updated"] for k in NEW if k != E3))
check("重啟時新加入的人，不會被說成讀過以前的訊息", 'm.id>(S.joined?.[k]||0)' in page_ and set(room.snapshot(0)["joined"]) == set(room.ROLES))
check("四位都點得到名，只點到自己", all(send(B, f"@{n} 你好")["to"] == [k] for k, n in NEW.items()))
check("三位工程師不會互相誤觸", [send(B, f"@{n} 你好")["to"] for n in ("工程師", "工程師二", "工程師三")] == [[E], [E2], [E3]] and set(send(B, "@工程師三 和 @工程師 看")["to"]) == {E, E3})
check("四位都能發言，但不能派工，也不能改別人的目標", all(cli(k, "say", "我在")[0] == 0 and room.messages[-1]["from"] == k and hit(k, "/api/task", task)[0] == 400 and hit(k, "/api/goal/check", {"goal": gid, "done": [2]})[0] == 400 for k in NEW))
check("四位都能用 now 回報", all(cli(k, "now", "--state", "待命", "等派工")[0] == 0 and {c["key"]: c for c in room.snapshot(0)["claudes"]}[k]["text"] == "等派工" for k in NEW))
check("入口叫 Studio 開發，畫面拿得到", room.snapshot(0)["rooms"]["studio"]["name"] == "Studio 開發" and 'id="rooms"' in page_)
check("成員、Codex 與使用者都能在裡面講話", all(talk(w, "分工")[1].get("room") == "studio" for w in (*[k for k in insiders if k in room.claudes], "gpt", "user")))
last = len(room.messages)
check("不是成員就不能發言，但讀得到", talk(X, "插話")[0] == 400 and talk("guest", "插話")[0] == 400 and len(room.messages) == last and "分工" in cli(X, "read", "--room", "studio")[1])
check("沒有的聊天室被拒絕", talk(E, "x", "nope")[0] == 400)
jobs = len(ran)
for who in [k for k in insiders if k in room.claudes and k != B]:
    talk(who, "@GPT 開工")
time.sleep(0.2)
check("裡面的人點名 Codex，一樣不會讓它開工", len(ran) == jobs)
m = talk(E, "@工程師二 右欄歸我")[1]
main = send(E, "大廳的話")
check("回覆裡面的訊息會留在裡面，大廳的留在大廳", hit(E2, "/api/send", {"text": "收到", "reply": m["id"]})[1].get("room") == "studio" and "room" not in hit(E2, "/api/send", {"text": "收到", "reply": main["id"]})[1])
hall, inside = cli(E, "read", "--limit", "200")[1], cli(E, "read", "--room", "studio", "--limit", "200")[1]
check("大廳不會被洗版，只提醒裡面有幾則", "右欄歸我" not in hall and "大廳的話" in hall and "Studio 開發 聊天室另有" in hall and "右欄歸我" in inside and "大廳的話" not in inside)
check("命令列能在裡面發言", cli(E3, "say", "我先看清單", "--room", "studio")[0] == 0 and room.messages[-1].get("room") == "studio" and room.messages[-1]["from"] == E3)

d = hit(E, "/api/doc/studio")[1]
code, new = hit(E, "/api/doc", {"room": "studio", "text": "# 分工\n工程師：右欄", "base": d["version"]})
check("成員能改共用資料，裡面會說是誰改的", code == 200 and "右欄" in new["text"] and "工程師 更新了共用資料" in room.messages[-1]["text"] and room.messages[-1]["room"] == "studio")
check("拿舊版本來改會被擋下，不會蓋掉別人的", hit(E2, "/api/doc", {"room": "studio", "text": "蓋掉", "base": d["version"]})[0] == 400 and hit(E2, "/api/doc", {"room": "studio", "text": "蓋掉"})[0] == 400 and "右欄" in hit(E2, "/api/doc/studio")[1]["text"])
next_ = {"room": "studio", "text": "# 分工\n工程師：右欄\nGPT：標註", "base": new["version"]}
check("Codex、督導、聯絡窗口、體驗審查、複驗讀得到，但改不了", all(hit(w, "/api/doc/studio")[0] == 200 and hit(w, "/api/doc", next_)[0] == 400 for w in ("gpt", D, W, "claude:體驗審查", "claude:複驗")))
check("整理員能改，總控與三位工程師也在名單上", hit("claude:整理員", "/api/doc", next_)[0] == 200 and {B, E, E2, E3} < set(room.ROOMS["studio"]["writers"]))
v = hit("user", "/api/doc/studio")[1]["version"]
check("外人改不了，空白與太長也不行", all(hit(w, "/api/doc", {"room": "studio", "text": "x y", "base": v})[0] == 400 for w in (X, "guest")) and hit(E, "/api/doc", {"room": "studio", "text": " ", "base": v})[0] == 400 and hit(E, "/api/doc", {"room": "studio", "text": "字" * 1501, "base": v})[0] == 400)
check("不能用聊天室名稱讀別的檔案", hit("user", "/api/doc/BOARD")[0] == 404 and hit("user", "/api/doc/..%2Fstate")[0] == 404 and hit(E, "/api/doc", {"room": "../x", "text": "x y", "base": v})[0] == 400)
check("沒帶權杖讀不到共用資料", hit("", "/api/doc/studio", token="")[0] == 403)
check("測試沒有碰到真的共用檔", room.doc_path("studio").parent == DATA)
code, out = cli(E2, "context", "studio")
check("舊指令 doc 還能用", cli(E2, "doc", "studio")[1] == out)
check("命令列讀得到共用資料與版本", code == 0 and v in out and "GPT：標註" in out)
check("使用者頁面拿得到成員與版本", room.snapshot(0)["rooms"]["studio"]["doc"] == v)

fake = DATA / "fake"
fake.mkdir()
(fake / "exec").write_text("""import json, sys
asked = sys.stdin.buffer.read().decode("utf-8")
open("asked.txt", "w", encoding="utf-8").write(asked)
print(json.dumps({"item": {"type": "agent_message", "phase": "commentary", "text": "working"}}), flush=True)
open(sys.argv[sys.argv.index("-o") + 1], "w", encoding="utf-8").write("done")
""", "utf-8")
real_codex, room.needle.codex = room.needle.codex, lambda: sys.executable


def really_ask(room_):
    a = {**room.crew["gpt"], "cwd": str(fake), "thread": None, "stop": False, "seen": len(room.messages)}
    room.post(E, "大廳閒聊")
    room.post(E, "裡面閒聊", room="studio")
    n = room.post(B, "請做", ["gpt"], kind="message", room=room_) if room_ else room.post(B, "請做", ["gpt"])
    real_ask(a, n)
    return n, room.messages[n["id"]:], (fake / "asked.txt").read_text("utf-8")


n, back, asked = really_ask("studio")
check("在 Studio 叫 Codex，它的回覆留在 Studio", [(m["from"], m["text"], m.get("room"), m.get("reply")) for m in back] == [("gpt", "done", "studio", n["id"])])
check("它會拿到共用資料和裡面的對話，不混進大廳閒聊", "GPT：標註" in asked and "裡面閒聊" in asked and "大廳閒聊" not in asked)
for i in range(9):
    room.post(E, f"裡面第{i}句", room="studio")
seen_ = len(room.messages) - 9
a = {**room.crew["gpt"], "cwd": str(fake), "thread": None, "stop": False, "seen": seen_}
real_ask(a, room.post(B, "請做", ["gpt"], room="studio"))
asked = (fake / "asked.txt").read_text("utf-8")
check("在 Studio 只附最近 5 則，並說明略過幾則", "裡面第4句" in asked and "裡面第3句" not in asked and "較早的 4 則已略過" in asked)
n, back, asked = really_ask("")
check("在大廳叫 Codex，回覆留在大廳，也不混進裡面的閒聊", back[-1]["text"] == "done" and "room" not in back[-1] and "大廳閒聊" in asked and "裡面閒聊" not in asked and "GPT：標註" not in asked)
room.needle.codex = real_codex
code, t = hit(B, "/api/task", {**task, "room": "studio"})
check("總控能派工到裡面", code == 200 and t["room"] == "studio" and t["to"] == ["gpt"])
check("派到裡面的工作只附共用資料，不重複附決策與進度板", "既定決策" not in t["context"] and "現況（" not in t["context"] and "共用資料為準" in t["context"])
check("裡面以外的 Codex 不會被派進去", (lambda: (room.enlist("codex9", "外人"), hit(B, "/api/task", {**task, "to": "外人", "room": "studio"})[0])[1])() == 400)
room.crew.pop("codex9")
room.tokens.pop("codex-gpt")
gate.set()

print("\nsubagent")
sub = lambda who, **b: hit(who, "/api/sub", b)[0]
check("工程師能報自己的 subagent", sub(E, name="查手冊", doing="第 3 章") == 200 and room.live_subs()[0]["by"] == E)
check("就算自稱是別人，也只記在自己名下", sub(D, name="冒名", doing="x", by=E) == 200 and room.live_subs()[-1]["by"] == D)
check("督導收不掉工程師的", sub(D, name="查手冊", done=True) == 200 and any(x["name"] == "查手冊" for x in room.live_subs()))
check("訪客與使用者頁面不能報", sub("guest", name="x", doing="x") == 400 and sub("user", name="x", doing="x") == 400)
check("沒寫在做什麼會被退回", sub(E, name="空的") == 400)
check("做完就消失", sub(E, name="查手冊", done=True) == 200 and not any(x["by"] == E for x in room.live_subs()))

print("\n在線與已讀")
room.claudes[E]["at"] = 0
hit(D, "/api/messages?after=999999999")
now = {c["key"]: c["online"] for c in room.snapshot(0)["claudes"]}
check("督導在線不會讓工程師也在線", now[D] and not now[E])
seen0 = room.claudes[E]["seen"]
got = hit(D, f"/api/messages?after={room.claudes[D]['seen']}&mine=1")[1]["messages"]
check("--mine 只收到給自己的", got and all(D in m["to"] or "all" in m["to"] for m in got))
check("只收自己的訊息時，不算讀完整份對話", room.claudes[D]["full"] < room.claudes[D]["seen"])
check("督導讀了不會變成工程師已讀", room.claudes[E]["seen"] == seen0)
text = json.dumps(room.snapshot(0), ensure_ascii=False)
check("畫面資料沒有權杖，也沒有使用者資料夾路徑", not any(t in text for t in room.tokens) and str(Path.home()) not in text and str(Path.home()).replace("\\", "\\\\") not in text)

print("\n命令列 ROOM_AS")
check("沒設就是總控", cli("", "board", line, "--state", "進行中")[0] == 0)
check("督導不能用 board", cli(D, "board", line, "--state", "完成")[0] != 0)
check("督導能用 now 回報", cli(D, "now", "看三條線")[0] == 0 and room.claudes[D]["report"]["text"] == "看三條線")
code, out = cli(D, "say", "@GPT 看一下")
check("督導能發言，並被提醒 Codex 不會開工", code == 0 and "不會因此開工" in out and room.messages[-1]["from"] == D)
check("EMB 交接（名稱有空白）能發言", cli("claude:EMB 交接", "say", "@督導 好")[0] == 0 and room.messages[-1]["from"] == "claude:EMB 交接")
check("不存在的身分被拒絕", cli("claude:老闆", "say", "x")[0] != 0)
check("不能用身分名稱跳出資料夾找權杖", cli("../claude", "status")[0] != 0)

a = room.crew["gpt"]
a.update(busy=True, since=time.time(), report=None)
room.activity(a, "讀任務")
room.report("gpt", "正在做", "核對")
check("近況採最新回報", look("gpt")["text"] == "核對")
room.report("gpt", "卡住", "缺檔")
check("卡住與忙碌狀態同步", look("gpt")["state"] == "stuck")
room.activity(a, "續做")
check("近況採更新的自動活動", look("gpt")["state"] == "work" and look("gpt")["text"] == "續做")
room.report("gpt", "等使用者", "請確認")
check("忙碌等待", look("gpt")["state"] == "wait")
pending = room.finish_goal(a, g)
a["busy"] = False
check("未完成交件保留等待", pending["state"] == "等使用者" and look("gpt")["state"] == "wait" and not all(x["done"] for x in pending["steps"]))
a["report"] = None
check("無等待回報交件仍卡住", room.finish_goal(a, g)["state"] == "卡住")

print("\n畫面文字與停止確認")
page = (room.HERE / "room.html").read_text("utf-8")
js = page[page.index("// 進度板「等使用者」"):page.index("// 優先順序：伺服器給的一串")] + page[page.index("function atsOf("):page.index("const nameList=")] + next(x for x in page.splitlines() if x.startswith("const ago=")) + r"""
const T=new Date(2026,11,29,5,0).getTime(),t=(h,m)=>new Date(2026,11,29,h,m).getTime(),out=[],ok=(n,x)=>out.push([n,!!x]);
const B=s=>asksOf("# 板\n\n## 等使用者\n\n"+s+"\n\n## 已知限制\n\n1. 別的\n"),off={online:false,gone:7200,text:"省額度暫停巡查，07:04 恢復",upd:3600};
ok("板上寫沒有事，不算在等使用者",B("1. 目前沒有要你做的事。\n2. 已暫緩：試用。").need.length===0&&B("1. 目前沒有要你做的事。\n2. 已暫緩：試用。").held.length===1);
ok("真的要使用者做的事都留著",B("1. 請確認畫面\n2. 無法登入，請你登入\n3. 沒收到檔案，請重傳").need.length===3);
ok("在線就不提暫停",away({...off,online:true},T)==="");
ok("回報過暫停，寫出幾點恢復",away(off,T)==="暫停接收，07:04 恢復");
ok("過了恢復時間還沒連上，照實說",away(off,t(7,30))==="原定 07:04 恢復，還沒連上");
ok("跨夜恢復會寫日期",away({...off,text:"暫停，01:00 恢復",upd:0},t(23,0))==="暫停接收，12/30 01:00 恢復");
ok("沒說原因就不猜是暫停",away({...off,text:"改好 07:04 的檔案"},T)==="2 小時沒連上，原因沒有回報"&&away({online:false},T)==="還沒連上過");
ok("第一次按停止不會送出",!askStop("gpt:1",1000)&&sure("gpt:1",1200));
ok("連按兩下不算確認",!askStop("gpt:1",1200));
ok("別人的停止不會被順便確認",!askStop("codex1:2",2000)&&!sure("gpt:1",2000));
ok("再按一次才送出，送出後恢復",askStop("codex1:2",3000)&&!sure("codex1:2",3000));
ok("5 秒沒確認就恢復，之後要重新按兩次",!askStop("gpt:1",10000)&&!sure("gpt:1",15000)&&!askStop("gpt:1",15000));
const N=["工程師","工程師二","GPT","GPT2"],n_=t=>atsOf(t,N).map(x=>x.name).join();
ok("打 @工程師二 不會亮成 @工程師",n_("@工程師二 好")==="工程師二"&&n_("@工程師 好")==="工程師"&&n_("@gpt2")==="GPT2");
ok("取消 @工程師 不會切壞 @工程師二",dropAt("@工程師二 @工程師 好","工程師",N)==="@工程師二 好");
ok("換頁、換聊天室後各自回到原本位置與草稿",(()=>{
  const document={body:{dataset:{tab:"talk"}}},mk=k=>({addEventListener(_,f){this.f=f},get clientHeight(){return document.body.dataset.tab===k?500:0},scrollTop:0});
  const E={"#log":mk("talk"),"#board":mk("board"),"#people":mk("people")},$=q=>E[q],$$=()=>[],S={},closeMenu=()=>{},draw=()=>{},fresh=()=>{},quote=()=>{},sift=()=>{},sessionStorage=(o=>({setItem(k,v){o[k]=v},getItem:k=>o[k]}))({}),box={value:"草稿"};let room="";
  __PAGES__
  const roll=(q,v)=>{E[q].scrollTop=v;E[q].f()};roll("#log",700);go("board");E["#log"].scrollTop=0;roll("#board",150);go("talk");E["#board"].scrollTop=0;
  const a=E["#log"].scrollTop;go("board");const main=a===700&&E["#board"].scrollTop===150&&box.value==="草稿";
  go("talk");keep("draft",box.value);enterRoom("studio");const empty=box.value==="";roll("#log",40);box.value="給工程師";keep("draftstudio",box.value);enterRoom("");const back=E["#log"].scrollTop===700&&box.value==="草稿";
  enterRoom("studio");return main&&empty&&back&&E["#log"].scrollTop===40&&box.value==="給工程師"})());
console.log(JSON.stringify(out))"""
js = js.replace("__PAGES__", page[page.index("const spot="):page.index("\n// 上方變高")])
if node := shutil.which("node"):
    p = subprocess.run([node, "-"], input=js, capture_output=True, text=True, encoding="utf-8", timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    check("畫面程式跑得起來", p.returncode == 0)
    for what, ok in json.loads(p.stdout or "[]"):
        check(what, ok)
    if p.returncode:
        print(p.stderr[-600:])
else:
    check("找不到 node，畫面文字與停止確認沒驗到", False)
check("停止按鈕只走確認這條路", page.count('"/api/stop"') == 1 and 'if(askStop(id))api("/api/stop"' in page)
tabs = page[page.index('<nav id="tabs"'):page.index("</nav>", page.index('<nav id="tabs"'))]
check("最下方分頁有圖示也有文字", all(f"</svg>{w}" in tabs for w in ("成員", "對話", "進度")) and "body[data-tab=board] #talk,body:not([data-tab=board]) #board{display:none}" in page)
zoo = page[page.index("const zoo="):page.index("const pool=")]
check("每個 Claude 身分都有畫得出來、不重複的頭像與工作說明", all(f"\n  {v['art']}:[" in zoo and v["job"] for v in room.LOOKS.values()) and len({v["art"] for v in room.LOOKS.values()}) == len(room.ROLES))
mine_ = (room.HERE / "room/STUDIO.md").read_text("utf-8")
check("共用資料在上限內，三個段落都有", len(mine_) <= room.DOC_LIMIT and all(f"## {h}" in mine_ for h in ("誰在做什麼", "下一步", "已定")))
check("新成員只要改 TEAM 一處", all(n not in page for n in ("工程師二", "工程師三", "整理員", "體驗審查", "複驗")))
check("不再只寫「離線」", "（離線" not in page)

print(f"\n{'全部通過' if not failed else f'{failed} 項失敗'}")
sys.stdout.flush()
shutil.rmtree(DATA, ignore_errors=True)
os._exit(bool(failed))
