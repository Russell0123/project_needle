"""每顆按鈕滑過、按住都要變色；狀態更新不能洗掉，灰色不變。

從 repo 根目錄用 quiet.py 執行。
"""

import theme
import os
import sys
import tempfile
import tkinter as tk
from unittest.mock import patch

from PIL import Image

import machine_panel
from outline_check import WAVE, fill
from outline_panel import panel as outline_panel
from review_feedback import Editor
from studio_core import execute
from studio_states_check import luminance

KINDS = ("Button", "Checkbutton", "Radiobutton")


def every(root):
    for w in root.winfo_children():
        yield from every(w)
        if w.winfo_class() in KINDS and w.winfo_ismapped():
            yield w


def paint(w):
    """現在畫面上用的 (底色, 字色)。"""
    return tuple(str(w[k]) for k in (("activebackground", "activeforeground") if w["state"] == "active" else ("bg", "fg")))


def sweep(where, root):
    """逐顆滑過、按住、移出、放開。回傳看過幾顆。"""
    root.update()
    found = list(every(root))
    for w in found:
        name = where, w["text"]
        rest, state = paint(w), w["state"]
        w.event_generate("<Enter>")
        hover = paint(w)
        if state == "disabled":
            assert hover == rest and w["state"] == "disabled", name
            w.event_generate("<Leave>")
            continue
        assert w["state"] == "active" and hover[0] != rest[0], (name, w["state"], hover, rest, vars(w).get("over"))
        fired = []
        with patch.object(tk.Misc, "_report_exception", lambda *a: fired.append(a)):
            w.event_generate("<ButtonPress-1>")
            held = paint(w)
            assert held[0] not in (rest[0], hover[0]), name
            w.event_generate("<Leave>")
            assert paint(w) == rest, name
            w.event_generate("<ButtonRelease-1>", state=0x100)  # 移出去才放開，不能算按下
        assert w.winfo_exists() and paint(w) == rest and w["state"] == "normal" and not fired, name
        for back, ink in (hover, held):
            low, high = sorted(luminance(w.winfo_rgb(c)) for c in (back, ink))
            assert (high+.05)/(low+.05) >= 4.5 or w["text"] in ("設計色",) or w["text"].startswith("#"), (name, back, ink)
    return len(found)


def check(app):
    errors = []
    app.report_callback_exception = lambda *e: errors.append(e)
    count = sweep("空白", app)
    assert app.welcome.winfo_ismapped()
    doc = execute(WAVE, "rungs", lines=[[[22, 25], [14, 29]]])
    app.update_doc(doc, 0)
    count += sweep("平包針", app)
    assert app.doc == doc and not app.mode, "掃過去不能真的執行"
    app.update_doc(fill(), 0)
    count += sweep("填針", app)

    # 滑鼠停著時狀態更新：反應要留著；變灰立刻灰；恢復後立刻回到滑過
    app.use("節點")
    app.update()
    b = app.buttons["曲線／折線"]
    b.event_generate("<Enter>")
    lit = paint(b)
    app.update_state()
    app.navigation()
    app.draw()
    assert b["state"] == "active" and paint(b) == lit
    app.busy = True
    app.update_state()
    assert b["state"] == "disabled" and b["bg"] == b.rest
    app.busy = False
    app.update_state()
    assert b["state"] == "active" and paint(b) == lit
    b.event_generate("<Leave>")
    assert b["state"] == "normal"
    tool = app.buttons["平移"]
    tool.event_generate("<Enter>")
    tool.event_generate("<ButtonPress-1>")
    tool.event_generate("<ButtonRelease-1>", state=0x100)
    app.update()
    assert app.panning and tool["bg"] == theme.SIDE and paint(tool)[0] == theme.TINT, ("使用中又滑過", paint(tool))
    tool.event_generate("<Leave>")
    app.use("選取")
    tool.event_generate("<Enter>")
    app.use("平移")  # 停在上面時由別處切換，也要跟著換
    assert paint(tool)[0] == theme.TINT
    tool.event_generate("<Leave>")
    app.use("選取")
    app.start("run")
    count += sweep("畫圖", app)
    app.reset()

    outline_panel(app)
    count += sweep("產生外框", app.outline_window)
    same = next(w for w in every(app.outline_window) if w["text"] == "和原件同色")
    same.invoke()
    sweep("產生外框・同色", app.outline_window)
    app.outline_window.destroy()
    machine_panel.panel(app)
    count += sweep("起收針", app.machine_window)
    app.machine_window.destroy()
    editor = Editor(app, Image.new("RGB", (900, 600), "white"), "測試")
    count += sweep("標註", editor)
    editor.destroy()

    def asked():
        box = next(w for w in app.winfo_children() if w.winfo_class() == "Toplevel")
        seen.append(sweep("尚未儲存", box))
        box.destroy()

    seen = []
    app.after(200, asked)
    app.ask_save()
    assert seen == [3]
    assert not errors, errors
    print(f"通過  {count+3} 顆按鈕與勾選、單選，滑過和按住都會變色，移開就還原，灰色不變")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, APPDATA=tmp):
        from studio import Studio

        app = Studio()
        try:
            check(app)
        finally:
            app.saved, app.draft = app.doc, []
            app.close()
    print("全部通過")
