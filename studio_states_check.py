"""Real Tk state transitions. No CLI or native dialogs required."""
import json
import tkinter as tk
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import theme
from studio import GREEN, Studio
from windows_dpi_check import clipped_controls


def luminance(hex_color):
    def linear(v):
        return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    return sum(w * linear(v / 65535) for w, v in
               zip((.2126, .7152, .0722), hex_color))


def check(app):
    buttons = app.buttons
    errors = []
    app.report_callback_exception = lambda *args: errors.append(args)

    def state(name, enabled, disabled):
        app.update()
        assert not errors, errors
        for expected, labels in (("normal", enabled), ("disabled", disabled)):
            for label in labels:
                assert buttons[label]["state"] == expected, (name, label, expected)
        primary = []
        for label, b in buttons.items():
            if not isinstance(b, tk.Widget) or not b.winfo_exists() or not b.winfo_ismapped():
                continue
            if b["bg"] == GREEN:
                primary.append(label)
            fg = "disabledforeground" if b["state"] == "disabled" else "fg"
            if b["state"] == "disabled":  # 灰色不能看起來像綠色主要按鈕
                assert b["bg"] == (theme.SIDE if b.look in ("out", "primary") or b.on else b.rest), (label, b["bg"])
            low, high = sorted(luminance(b.winfo_rgb(b[k])) for k in (fg, "bg"))
            assert (high + .05)/(low + .05) >= (2.3 if b["state"] == "disabled" else 4.5), (name, label)  # 灰字顏色照定稿 #83928f
        expected_primary = ["匯出 DST"] if buttons["匯出 DST"]["state"] == "normal" and not app.draft else []
        if buttons["完成"]["state"] == "normal":
            assert not expected_primary
            expected_primary = ["完成"]
        assert primary == expected_primary, (name, primary)
        for label in ("完成", "取消"):
            assert bool(buttons[label].winfo_ismapped()) == bool(app.draft or app.mode == "hole")
        clipped = list(clipped_controls(app, app.winfo_screenwidth(), app.winfo_screenheight()))
        assert not clipped, (name, clipped)
        print("PASS", name)

    export = ["匯出 DST", "重算預覽", "打樣包"]
    playback = ["播放", "單步", "回起點"]
    edit = ["曲線／折線", "刪除", "畫孔洞"]
    state("empty", ["開啟", "匯入 SVG"], export + playback + edit + ["上移", "完成"])
    assert app.welcome.winfo_ismapped()
    with patch.object(app.pool, "submit") as submit:
        app.preview()
        app.output()
        submit.assert_not_called()
        assert "INKSTITCH_CLI" not in app.status["text"]
    app.geometry("%dx%d" % app.minsize())
    doc = json.loads(Path("workstreams/05-windows/qa/QA/ridge.json").read_text(encoding="utf8"))
    app.update_doc(doc, 0)
    state("selected", export + edit + ["下移"], playback + ["上移", "移除孔洞", "工作單"])
    assert not app.welcome.winfo_ismapped()
    assert buttons["填針"].on and buttons["填針"]["bg"] == theme.SIDE and buttons["填針"].master["bg"] == GREEN
    assert app.bind("<Alt-x>")
    app.start("pen")
    state("drawing", ["取消"] + export, playback + ["完成", "刪除"])
    app.draft = [[2, 2], [3, 3]]
    app.draw()
    state("drawing ready", ["完成", "取消"] + export, playback)
    buttons["取消"].invoke()
    app.use("選取")  # 取消後還在鋼筆
    app.busy = True
    app.update_state()
    state("busy", ["平移"], export + playback + edit + ["開啟", "匯入 SVG"])
    app.busy = False
    app.index = 1
    app.parts = [("#E68B32", [(9, -12), (10, -12)])]
    app.draw()
    state("preview", playback + export, ["完成"])
    x, y = app.screen(34, 13)
    app.press(SimpleNamespace(x=round(x), y=round(y)))
    assert app.parts is None and app.index == 0 and app.rows.selection() == ("0",)
    state("picked", export + edit, playback)
    app.start("pen")
    app.draft = [[2, 2], [3, 3]]
    app.draw()
    buttons["完成"].invoke()
    assert app.status["text"] == "已變更。可預覽，或直接匯出。"


if __name__ == "__main__":
    app = Studio()
    app.attributes("-alpha", 0)
    try:
        check(app)
    finally:
        app.pool.shutdown()
        app.destroy()
