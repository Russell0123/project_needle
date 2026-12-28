"""Needle 總控工具：派工給本機 Codex、保存對話、同步進度板。"""
import argparse, datetime, json, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent / "project_needle"
WORK = HERE.parent / "work"
STATE = HERE / "sessions.json"
RULES = (
    "你是 Project Needle 的執行者，總控是 Claude。只做這次指派的事，不開新任務、不提交、不推送。"
    "先讀 AGENTS.md。用繁體中文簡短回報：結果、證據（命令與檔案行號）、未驗項、需要誰決定。"
    "沒驗過就寫未驗。\n\n任務：\n"
)


def run(cmd, **kw):
    return subprocess.run(cmd, text=True, encoding="utf-8", errors="replace", **kw)


def codex():
    found = run(["powershell", "-NoProfile", "-Command", "(Get-AppxPackage OpenAI.Codex).InstallLocation"],
                capture_output=True).stdout.strip()
    exe = Path(found) / "app/resources/codex.exe"
    if not found or not exe.exists():
        sys.exit("找不到 ChatGPT 桌面版內建的 codex.exe")
    return str(exe)


def workdir(name):
    path = WORK / name
    if not path.exists():
        run(["git", "-C", str(REPO), "fetch", "-q", "origin"], check=True)
        run(["git", "-C", str(REPO), "worktree", "add", "-b", f"codex/{name}", str(path), "origin/main"], check=True)
    return path


def send(name, text, write, minutes):
    state = json.loads(STATE.read_text("utf-8")) if STATE.exists() else {}
    old, cwd = state.get(name), workdir(name)
    cmd = [codex(), "exec"] + (["resume"] if old else []) + ["--json"]
    for item in ('approval_policy="never"', 'windows.sandbox="unelevated"',
                 f'sandbox_mode="{"workspace-write" if write else "read-only"}"'):
        cmd += ["-c", item]
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "reply.md"
        cmd += ["-o", str(out)] + ([old] if old else []) + ["-"]
        try:
            res = run(cmd, input=text if old else RULES + text, cwd=cwd, capture_output=True, timeout=minutes * 60)
            code, stdout, err = res.returncode, res.stdout, res.stderr
        except subprocess.TimeoutExpired as exc:
            raw = exc.stdout or b""
            stdout = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
            code, err = 124, f"超過 {minutes} 分鐘，已停止"
        reply = out.read_text("utf-8") if out.exists() else ""
    state = json.loads(STATE.read_text("utf-8")) if STATE.exists() else {}  # 重讀，避免蓋掉同時派出的會話
    for line in stdout.splitlines():
        if '"thread.started"' in line:
            state[name] = json.loads(line)["thread_id"]
    STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", "utf-8")
    if code or not reply:
        reply += f"\n[失敗 exit={code}]\n{err[-1500:]}"
    now = datetime.datetime.now()
    log = HERE / "log" / f"{now:%Y-%m-%d}-{name}.md"
    entry = f"\n## {now:%H:%M} 總控 → {name}（{'可寫' if write else '唯讀'}）\n\n{text}\n\n### {name} 回報\n\n{reply}\n"
    home = str(Path.home())
    for form in (home, home.replace("\\", "/")):
        entry = entry.replace(form, "%USERPROFILE%")
    with log.open("a", encoding="utf-8") as f:
        f.write(entry)
    print(reply)
    return code


def sync(message):
    git = ["git", "-C", str(HERE)]
    run(git + ["add", "-A"], check=True)
    if run(git + ["diff", "--cached", "--quiet"]).returncode:
        run(git + ["commit", "-qm", message + "\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"], check=True)
    if run(git + ["ls-remote", "--exit-code", "--heads", "origin", "control"], capture_output=True).returncode == 0:
        run(git + ["pull", "-q", "--rebase", "origin", "control"], check=True)
    run(git + ["push", "-q", "-u", "origin", "control"], check=True)
    run(git + ["log", "-1", "--oneline"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    s = p.add_subparsers(dest="cmd", required=True)
    a = s.add_parser("send")
    a.add_argument("name"); a.add_argument("text", help="訊息，或 @檔案路徑")
    a.add_argument("--write", action="store_true"); a.add_argument("--minutes", type=int, default=9)
    s.add_parser("sync").add_argument("message")
    o = p.parse_args()
    if o.cmd == "sync":
        sync(o.message)
    else:
        body = Path(o.text[1:]).read_text("utf-8") if o.text.startswith("@") else o.text
        sys.exit(send(o.name, body, o.write, o.minutes))
