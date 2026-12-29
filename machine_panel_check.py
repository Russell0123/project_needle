"""起針與收針視窗、針路摘要的文字。會真的重算一次，請用 quiet.py 包起來。"""

import os
import sys
import tempfile
import time
import tkinter as tk

from route_audit import summary
from satin_point_check import column, design, run, satin


def report(records, longest, hole=None):
    return dict(max_stitch_mm=longest, jumps=[dict(record=n) for n in records], hole=hole, fill_limits=[])


def summary_check():
    assert summary(report([], 9.009)) == "最長 9.0 mm，跳針 0 次"
    assert summary(report([5, 90], 9.009)) == "最長 9.0 mm，跳針 2 次"
    assert summary(report([1, 2, 81, 870, 1060, 1061], 2.95)) == "最長 3.0 mm，跳針 4 次", "連續幾筆是同一次移動"
    hole = dict(interior_points=[1], stitch_segments=[1, 2], jump_segments=[])
    assert summary(report([5], 3, hole)) == "最長 3.0 mm，跳針 1 次，孔內落針 1、穿入針步 2、涉孔跳針 0"
    print("通過  摘要寫「最長 9.0 mm，跳針 2 次」，沒有孔洞就不寫，有孔洞照寫")


def seen(widget):
    """畫面上看得到的文字。"""
    out = []
    for w in widget.winfo_children():
        if w.winfo_ismapped():
            if isinstance(w, (tk.Label, tk.Button, tk.Checkbutton)):
                out.append(w["text"])
            out += seen(w)
    return out


def window_check(app):
    errors = []
    app.report_callback_exception = lambda *e: errors.append(e)

    def show():
        app.buttons["起收針與移動"].invoke()
        app.update()
        return app.machine_window

    i, l = column(12, (20, 25, 30)), column(17, (10, 20, 25, 30, 40))
    app.update_doc(design(satin(i), satin(l)), 1)
    w = show()
    assert w.title() == "起針與收針"
    text = seen(w)
    assert "套用" in text and app.buttons["套用"].cget("bg") == "#087b72", text
    assert not any("詳細跳針資料" in t and "▸" in t for t in text), "還沒重算，沒有資料可看"
    w.destroy()

    app.buttons["重算預覽"].invoke()
    end = time.time() + 120
    while app.busy and time.time() < end:
        app.update()
        time.sleep(.03)
    assert app.parts, app.status["text"]
    app.reset()
    app.select_layer_object(1)
    w = show()
    folded = w.winfo_reqheight()
    text = seen(w)
    assert "▸ 詳細跳針資料" in text and not app.travel.winfo_ismapped(), text
    assert not any(word in "".join(text) for word in ("機器座標", "DST", "命令")), text
    assert all(any(word in t for t in text) for word in ("開始", "結束", "前一件", "剪線")), text
    app.travel_toggle.invoke()
    app.update()
    assert app.travel.winfo_ismapped() and app.travel_toggle["text"].startswith("▾") and app.travel.get_children()
    assert w.winfo_reqheight() > folded + 200
    assert w.winfo_rooty() + w.winfo_height() <= w.winfo_screenheight(), "展開後超出螢幕"
    app.travel_toggle.invoke()
    app.update()
    assert not app.travel.winfo_ismapped() and w.winfo_reqheight() == folded, "收合要回到原本大小"
    assert abs(w.winfo_height() - folded) <= 2
    w.destroy()

    app.update_doc(design(run((5, 5), (9, 9))), 0)
    w = show()
    text = "".join(seen(w))
    assert "從第一點繡到最後一點" in text and "套用並反轉走線" in text and not app.pin_boxes, text
    w.destroy()
    assert not errors, errors
    print("通過  打開只看到開始、結束、前一件的結束、剪線、套用；跳針資料預設收合，可展開再收回")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    summary_check()
    from studio import Studio
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["APPDATA"] = tmp
        app = Studio()
        try:
            window_check(app)
        finally:
            app.destroy()
