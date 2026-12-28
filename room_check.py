"""檢查中控台的身分與權限。用暫存資料夾自開一個伺服器，不碰正式對話，也不呼叫 Codex。
用法：python room_check.py（系統暫存資料夾不能寫時，用 ROOM_CHECK_DIR 指定一個能寫的）"""
import json, os, shutil, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request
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


room.ask, room.usage_loop = fake_ask, lambda: None
(DATA / "messages.jsonl").write_text(json.dumps({"id": 1, "at": "2026-01-01 00:00:00", "from": "claude", "to": "user", "mode": "read", "kind": "message", "text": "舊格式"}, ensure_ascii=False) + "\n", "utf-8")
(DATA / "state.json").write_text(json.dumps({"claude": 0}), "utf-8")
threading.Thread(target=room.serve, daemon=True).start()

failed = 0


def check(what, ok):
    global failed
    failed += not ok
    print(("通過  " if ok else "失敗  ") + what)


def hit(who, path, body=None, token=None, host=None):
    token = token if token is not None else next((t for t, k in room.tokens.items() if k == who), "")
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", None if body is None else json.dumps(body).encode() if body else b"", {"X-Room-Token": token, **({"Host": host} if host else {})})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as exc:
        return exc.code, json.load(exc)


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
B, W, D, E = "claude", "claude:聯絡窗口", "claude:督導", "claude:工程師"
others = [W, D, E, "claude:EMB 交接"]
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
js = page[page.index("// 進度板「等使用者」"):page.index("// 每個人現在的樣子。")] + next(x for x in page.splitlines() if x.startswith("const ago=")) + r"""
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
console.log(JSON.stringify(out))"""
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
check("不再只寫「離線」", "（離線" not in page)

print(f"\n{'全部通過' if not failed else f'{failed} 項失敗'}")
sys.stdout.flush()
shutil.rmtree(DATA, ignore_errors=True)
os._exit(bool(failed))
