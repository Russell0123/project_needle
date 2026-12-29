"""每一個輸入框：Ctrl+Z、Ctrl+Y、Ctrl+Shift+Z 只動框裡的字，不動設計、草稿和標註。"""
import os
import re
import sys
import tempfile
from collections import Counter
from copy import deepcopy
from pathlib import Path
from tkinter import simpledialog
from unittest.mock import patch

from PIL import Image

import machine_panel
import outline_panel
import review_feedback
from layout_check import scaled_app
from panel_check import BAND
from studio_core import blank, execute

SQUARE = [[4, 4], [40, 4], [40, 40], [4, 40]]
STEPS = "<Control-z>", "<Control-y>", "<Control-Shift-Z>"
# 程式裡建立輸入框的地方。多一個就要加進下面的檢查。desktop.py 是獨立的舊原型，Studio 沒用到
PLACES = {"machine_panel.py": 1, "outline_panel.py": 1, "production.py": 2, "review_feedback.py": 1,
          "satin_input.py": 1, "studio.py": 5}


def places():
    found = Counter()
    for path in Path(__file__).parent.glob("*.py"):
        if not path.stem.endswith("_check") and path.name != "desktop.py":
            found[path.name] += len(re.findall(r"\b(?:Entry|Spinbox|Combobox|Text|ScrolledText|askstring|askfloat"
                                               r"|askinteger)\(", path.read_text(encoding="utf-8-sig")))
    assert +found == PLACES, f"輸入框的位置變了，請補進檢查：{+found}"


def kept(app):
    return deepcopy(app.doc), app.draft[:], app.index, len(app.history)


def read(box):
    return box.get("1.0", "end-1c") if box.winfo_class() == "Text" else box.get()


def press(app, box, keys):
    box.event_generate(keys)
    app.update()


def grab(app, box):
    app.c.focus_force()
    app.update()
    box.focus_force()
    app.update()


def test(app, name, box, new=None):
    """沒打字：什麼都不動。打了字：還原那幾個字，再重做回來。"""
    before = kept(app)
    grab(app, box)
    old = read(box)
    for keys in STEPS:
        app.status.config(text="")
        press(app, box, keys)
        assert kept(app) == before and read(box) == old, (name, keys, "沒打字卻動了")
        assert "這一格沒有可" in app.status["text"], (name, keys, app.status["text"])
    if new is None:
        return
    if box.winfo_class() == "TCombobox":
        box.set(new)
        box.event_generate("<<ComboboxSelected>>")
    else:
        box.delete(0, "end")
        box.insert(0, new)
    app.update()
    press(app, box, "<Control-z>")
    if name.startswith("欄位"):
        box = app.entries[name.split()[-1]]  # 右欄會重畫
        assert app.focus_get() is box, (name, "游標要留在同一格")
    assert kept(app) == before and read(box) == old, (name, "還原", read(box), old)
    press(app, box, "<Control-z>")
    assert kept(app) == before and read(box) == old, (name, "再按一次")
    if name.startswith("欄位"):  # 針法參數的重做另由 panel_check 的 typing 檢查
        return
    press(app, box, "<Control-y>")
    assert kept(app) == before and read(box) == new, (name, "重做", read(box))
    press(app, box, "<Control-z>")
    assert kept(app) == before and read(box) == old, name


def design(app):
    doc = execute(blank(), "add", kind="fill", points=deepcopy(SQUARE), color="#335577")
    for n in range(7):
        x, y = 7 + n % 4 * 8, 7 + n // 4 * 10
        doc = execute(doc, "add_hole", index=0, points=[[x, y], [x+4, y], [x+4, y+4], [x, y+4]])
    doc = execute(doc, "add", kind="satin", points=deepcopy(BAND), color="#223344")
    doc = execute(doc, "rungs", index=1, lines=[[[4, y], [16, y]] for y in (10, 18, 26)])
    doc = execute(doc, "add", kind="run", points=[[5, 45], [45, 45]], color="#884422")
    app.update_doc(blank(), -1)
    app.commit(doc, 0)  # 有上一步可退，按錯就看得出來


def main_window(app):
    places()
    design(app)
    count = 0
    for index in range(3):
        app.select_layer_object(index)
        app.thread_open = True
        app.refresh()
        app.update()
        for key in list(app.entries):
            entry = app.entries[key]
            if str(entry["state"]) == "disabled":
                continue
            new = "#112233" if key == "color" else "7"
            test(app, f"欄位 {index} {key}", entry, new)
            app.refresh()
            app.update()
            count += 1
    app.select_layer_object(0)
    app.update()
    test(app, "洞的選單", app.hole_box, "洞 3")
    app.select_layer_object(1)
    app.update()
    app.pick_rung(0)
    test(app, "方向線編號", app.rung_box, "3")
    app.start("satin")
    app.satin_input.order.set("center")
    app.draft = [[20, 20], [30, 22], [40, 20]]
    app.draw()
    app.update()
    test(app, "平包針寬度", app.satin_input.width_box, "5")
    app.draft = []
    app.reset()
    app.satin_input.order.set("pairs")
    print("通過  主畫面", count + 3, "個輸入框")


def windows(app):
    def inputs(w):
        for child in w.winfo_children():
            if child.winfo_class() in ("Entry", "Spinbox", "Text", "TEntry", "TSpinbox", "TCombobox"):
                yield child
            yield from inputs(child)

    def new_window(before):
        return next(w for w in app.winfo_children() if w.winfo_class() == "Toplevel" and w not in before)

    done = []
    design(app)
    for name, opener, index in (("產生外框", outline_panel.panel, 0), ("起針與收針", machine_panel.panel, 0)):
        app.select_layer_object(index)
        app.update()
        before, trouble = app.winfo_children(), []

        def visit():
            window = new_window(before)
            try:
                boxes = list(inputs(window))
                assert boxes, name
                for box in boxes:
                    test(app, name, box, box["values"][1] if box.winfo_class() == "TCombobox" else "2.5")
                    done.append(name)
            except Exception as exc:
                trouble.append(exc)
            finally:
                window.destroy()

        app.after(300, visit)
        opener(app)  # 有的視窗會等到關掉才回來
        while not trouble and name not in done:
            app.update()
        app.update()
        assert not trouble, trouble

    # 標註視窗：在文字框只退文字；畫完標註直接按 Ctrl+Z 退標註
    before = kept(app)
    editor = review_feedback.Editor(app, Image.new("RGB", (700, 460), "white"), "未選物件")
    app.update()
    for n in range(2):
        editor.view.event_generate("<Button-1>", x=60, y=60 + 40*n)
        editor.view.event_generate("<ButtonRelease-1>", x=200, y=160 + 40*n)
    app.update()
    assert len(editor.marks) == 2
    test(app, "標註文字", editor.note, "這裡歪了")
    assert len(editor.marks) == 2, "在文字框按 Ctrl+Z 不能退掉標註"
    editor.view.event_generate("<Button-1>", x=300, y=60)
    editor.view.event_generate("<ButtonRelease-1>", x=400, y=160)
    app.update()
    assert app.focus_get() is editor.view and len(editor.marks) == 3
    press(app, editor.view, "<Control-z>")
    assert len(editor.marks) == 2 and kept(app) == before
    editor.destroy()
    done.append("標註文字")

    # 儲存預設、工作單名稱共用同一種視窗
    def answer():
        window = new_window(before)
        try:
            box = next(inputs(window))
            test(app, "名稱", box, "布章")
            done.append("名稱")
        except Exception as exc:
            trouble.append(exc)
        finally:
            window.destroy()

    trouble, before = [], app.winfo_children()
    app.after(300, answer)
    simpledialog.askstring("生產工作單", "名稱", parent=app)
    assert not trouble and done[-1] == "名稱", trouble

    # 針路檢查的唯讀文字
    import tkinter as tk
    window = tk.Toplevel(app)
    text = tk.Text(window)
    text.insert("1.0", "內容")
    text.config(state="disabled")
    text.pack()
    app.update()
    test(app, "針路檢查文字", text)
    window.destroy()
    print("通過 ", "、".join(dict.fromkeys(done)), "、針路檢查文字")


CHECKS = dict(main=main_window, windows=windows)
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, APPDATA=tmp):
        app, errors = scaled_app(144), []
        app.report_callback_exception = lambda *e: errors.append(e)
        try:
            app.update()
            for name in sys.argv[1:] or CHECKS:
                CHECKS[name](app)
                assert not errors, errors
        finally:
            app.mode, app.draft = None, []
            app.saved = app.doc
            app.close()
