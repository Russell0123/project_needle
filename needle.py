"""中控台共用的底層：找 Codex、開工作目錄、同步 GitHub。"""
import argparse, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent / "project_needle"
WORK = HERE.parent / "work"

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
    p = argparse.ArgumentParser(description="立即把 control 分支同步到 GitHub")
    p.add_argument("message")
    sync(p.parse_args().message)
