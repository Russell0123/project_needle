"""Needle 聊天室：使用者、Claude、GPT 在同一頁對話。

python room.py serve                      開啟聊天室（http://127.0.0.1:8765）
python room.py say "訊息" --to gpt        以 Claude 身分發言；--mode read|write|install 決定 GPT 權限
python room.py watch                      持續列出給 Claude 看的新訊息
"""
import argparse, datetime, json, os, queue, re, secrets, subprocess, sys, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import needle

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("ROOM_DIR", HERE / "room"))
PORT = int(os.environ.get("ROOM_PORT", 8765))
SYNC = "ROOM_DIR" not in os.environ
LOG, STATE, TOKEN = DATA / "messages.jsonl", DATA / "state.json", DATA / "claude.token"
TOOLS = HERE.parent / "tools"
NAMES = {"user": "使用者", "claude": "Claude", "gpt": "GPT", "dot": "dot", "system": "系統"}
MODES = {"read": "唯讀", "write": "可改自己的工作目錄", "install": "可連網，並可寫入 tools 資料夾"}
RULES = """你是 GPT，在 Project Needle 的三方聊天室裡。成員：使用者（專案主人）、Claude（總控，負責派工與驗收）、你（執行者）。
- 依 Claude 的指派做事。使用者直接問你時就回答；若使用者要你動手，說明會由 Claude 派工，不要自行開工。
- 每一輪都會註明本輪權限，不得設法繞過沙盒。不提交、不推送，不付費、不啟用試用、不聯絡外人。
- 用繁體中文，簡短精準。工作回報要有結果、證據、未驗項；沒驗過就寫未驗。
- 專案共享上下文在 {control} 的 CONTEXT.md 與 BOARD.md，開始前先讀。

"""

lock = threading.RLock()
jobs = queue.Queue()
live = {"busy": False, "activity": "", "since": 0, "proc": None, "stop": False}
user_token = secrets.token_urlsafe(24)
messages = []


def scrub(text):
    home = str(Path.home())
    for form in (home.replace("\\", "\\\\"), home, home.replace("\\", "/")):
        text = text.replace(form, "%USERPROFILE%")
    return text


def load_state():
    return json.loads(STATE.read_text("utf-8")) if STATE.exists() else {"seen": 0}


def save_state(**kw):
    with lock:
        state = {**load_state(), **kw}
        tmp = STATE.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), "utf-8")
        tmp.replace(STATE)


def post(sender, text, to="all", mode="read", kind="message"):
    with lock:
        msg = {"id": len(messages) + 1, "at": f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}",
               "from": sender, "to": to, "mode": mode, "kind": kind, "text": scrub(text.strip())}
        with LOG.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(msg, ensure_ascii=False) + "\n")
        messages.append(msg)
    if wants_gpt(msg):
        jobs.put(msg)
    return msg


def wants_gpt(msg):
    return msg["from"] in ("user", "claude") and msg["to"] in ("gpt", "all") and msg["kind"] == "message"


def ask_gpt(msg):
    state = load_state()
    thread, mode = state.get("thread"), msg["mode"]
    news = [m for m in messages if state["seen"] < m["id"] <= msg["id"] and m["from"] != "gpt"]
    text = "" if thread else RULES.format(control=HERE)
    text += "【聊天室新訊息】\n" + "\n\n".join(
        f"[{m['at']}] {NAMES[m['from']]} → {NAMES.get(m['to'], '全體')}：\n{m['text']}" for m in news)
    text += f"\n\n【本輪權限】{MODES[mode]}\n請回覆第 {msg['id']} 則（最後一則）。"
    conf = ['approval_policy="never"', 'windows.sandbox="unelevated"',
            f'sandbox_mode="{"read-only" if mode == "read" else "workspace-write"}"']
    if mode == "install":
        TOOLS.mkdir(exist_ok=True)
        conf += ["sandbox_workspace_write.network_access=true",
                 f"sandbox_workspace_write.writable_roots={json.dumps([str(TOOLS)])}"]
    out = DATA / "reply.tmp"
    out.unlink(missing_ok=True)
    cmd = [needle.codex(), "exec"] + (["resume"] if thread else []) + ["--json", "-o", str(out)]
    for item in conf:
        cmd += ["-c", item]
    cmd += ([thread] if thread else []) + ["-"]
    save_state(seen=msg["id"], running=msg["id"])
    proc = subprocess.Popen(cmd, cwd=needle.workdir("gpt"), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    live.update(busy=True, activity="思考中", since=time.time(), proc=proc, stop=False)
    errors = []
    threading.Thread(target=lambda: errors.extend(proc.stderr), daemon=True).start()
    limit = threading.Timer(180 if mode == "read" else 1800, stop_gpt)
    limit.daemon = True
    limit.start()
    proc.stdin.write(text)
    proc.stdin.close()
    for line in proc.stdout:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        item = event.get("item", {})
        if event.get("type") == "thread.started":
            save_state(thread=event["thread_id"])
        elif item.get("type") == "command_execution" and event["type"] == "item.started":
            live["activity"] = "執行：" + scrub(item.get("command", "").split("-Command", 1)[-1].strip())[:160]
        elif item.get("type") == "agent_message" and item.get("phase") == "commentary" and mode != "read":
            post("gpt", item["text"], kind="progress")
    proc.wait()
    limit.cancel()
    reply = out.read_text("utf-8").strip() if out.exists() else ""
    out.unlink(missing_ok=True)
    if live["stop"]:
        post("system", "GPT 這一輪已停止，可能只做到一半。")
    elif proc.returncode or not reply:
        post("system", f"GPT 沒有完成回覆（exit {proc.returncode}）。\n" + "".join(errors)[-800:])
    else:
        post("gpt", reply, to=msg["from"])
    save_state(running=None)


def stop_gpt():
    proc = live["proc"]
    if proc and proc.poll() is None:
        live["stop"] = True
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)


def gpt_loop():
    while True:
        msg = jobs.get()
        try:
            ask_gpt(msg)
        except Exception as exc:
            post("system", f"呼叫 GPT 失敗：{exc}")
        live.update(busy=False, activity="", proc=None)


def sync_loop():
    """每兩分鐘把新對話推上 GitHub，並把 dot 的新回報帶進聊天室。"""
    inbox, failed = HERE / "inbox/dot.md", False
    while True:
        time.sleep(120)
        try:
            with lock:
                needle.sync("Sync room messages")
            body, seen = inbox.read_text("utf-8"), load_state().get("dot")
            if seen is not None and len(body) > seen:
                post("dot", body[seen:])
            save_state(dot=len(body))
            failed = False
        except Exception as exc:
            if not failed:
                post("system", f"GitHub 同步失敗，會自動重試：{exc}")
            failed = True


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, kind="application/json"):
        data = body.encode() if isinstance(body, str) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        return self.headers.get("Host") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")

    def do_GET(self):
        if not self.local():
            return self.reply(403, {"error": "只接受本機連線"})
        if self.path == "/":
            page = (HERE / "room.html").read_text("utf-8").replace("__TOKEN__", user_token)
            return self.reply(200, page, "text/html")
        found = re.fullmatch(r"/api/messages\?after=(\d+)", self.path)
        if not found:
            return self.reply(404, {"error": "找不到"})
        board = HERE / "BOARD.md"
        self.reply(200, {"messages": messages[int(found[1]):], "busy": live["busy"], "activity": live["activity"],
                         "seconds": int(time.time() - live["since"]) if live["busy"] else 0,
                         "waiting": jobs.qsize(), "board": board.read_text("utf-8")})

    def do_POST(self):
        token = self.headers.get("X-Room-Token", "")
        sender = ("user" if secrets.compare_digest(token, user_token) else
                  "claude" if secrets.compare_digest(token, TOKEN.read_text("utf-8")) else None)
        if not self.local() or not sender:
            return self.reply(403, {"error": "身分不符，請重新整理頁面"})
        if self.path == "/api/stop":
            stop_gpt()
            return self.reply(200, {"ok": True})
        size = int(self.headers.get("Content-Length", 0))
        if self.path != "/api/send" or size > 200_000:
            return self.reply(400, {"error": "訊息太長或網址錯誤"})
        body = json.loads(self.rfile.read(size))
        text, to = str(body.get("text", "")).strip(), body.get("to", "all")
        mode = body.get("mode", "read") if sender == "claude" else "read"
        if not text or to not in ("all", "claude", "gpt", "user") or mode not in MODES:
            return self.reply(400, {"error": "訊息是空的或對象錯誤"})
        self.reply(200, post(sender, text, to, mode))

    def log_message(self, *args):
        pass


def serve():
    DATA.mkdir(exist_ok=True)
    if not TOKEN.exists():
        TOKEN.write_text(secrets.token_urlsafe(24), "utf-8")
    ThreadingHTTPServer.allow_reuse_address = False  # Windows 上避免兩個聊天室同時佔用同一個埠
    try:
        server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        sys.exit("聊天室已經開著，或連接埠被佔用")
    if LOG.exists():
        messages.extend(json.loads(line) for line in LOG.read_text("utf-8").splitlines() if line)
    state = load_state()
    if state.get("running"):
        post("system", "聊天室上次關閉時 GPT 還在工作，那一輪已中斷。")
        save_state(running=None)
    for msg in [m for m in messages if m["id"] > state["seen"] and wants_gpt(m)]:
        jobs.put(msg)
    threading.Thread(target=gpt_loop, daemon=True).start()
    if SYNC:
        threading.Thread(target=sync_loop, daemon=True).start()
    print(f"聊天室已開啟：http://127.0.0.1:{PORT}", flush=True)
    server.serve_forever()


def call(path, body=None):
    head = {"X-Room-Token": TOKEN.read_text("utf-8")}
    data = json.dumps(body).encode() if body is not None else None
    with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", data, head), timeout=20) as r:
        return json.load(r)


def watch():
    after, down = len(call("/api/messages?after=0")["messages"]), False
    while True:
        try:
            for m in call(f"/api/messages?after={after}")["messages"]:
                after = m["id"]
                if m["from"] != "claude" and m["kind"] == "message":
                    print(f"#{m['id']} {NAMES[m['from']]}→{NAMES.get(m['to'], '全體')}: " + m["text"].replace("\n", " ")[:400], flush=True)
            down = False
        except OSError:
            if not down:
                print("聊天室連不上", flush=True)
            down = True
        time.sleep(3)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("serve"), s.add_parser("watch")
    a = s.add_parser("say")
    a.add_argument("text", help="訊息，或 @檔案路徑")
    a.add_argument("--to", default="all", choices=["all", "user", "gpt"])
    a.add_argument("--mode", default="read", choices=MODES)
    o = p.parse_args()
    if o.cmd == "say":
        text = Path(o.text[1:]).read_text("utf-8") if o.text.startswith("@") else o.text
        print("已送出 #%d" % call("/api/send", {"text": text, "to": o.to, "mode": o.mode})["id"])
    else:
        {"serve": serve, "watch": watch}[o.cmd]()
