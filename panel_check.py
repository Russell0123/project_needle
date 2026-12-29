"""右欄：清單不切字、高度跟件數、設定順序、線材資料收合、提醒標記。"""
import os
import sys
import tempfile
import tkinter.font as tkfont
from copy import deepcopy
from unittest.mock import patch

import theme
from layout_check import scaled_app
from studio_core import blank, execute

BAND = [[5, 5], [5, 30], [15, 5], [15, 30]]


def make(count):
    doc = blank()
    for n in range(count):
        doc = execute(doc, "add", kind="satin", points=deepcopy(BAND), color="#223344")
    return doc


def shown(app, widget):
    """整個元件都在右欄看得到的範圍裡。"""
    top, bottom = app.inspector.winfo_rooty(), app.inspector.winfo_rooty() + app.inspector.winfo_height()
    return widget.winfo_ismapped() and top <= widget.winfo_rooty() and widget.winfo_rooty() + widget.winfo_height() <= bottom


def rows(app):
    app.update_doc(make(1), 0)
    app.update()
    assert app.rows.item("0", "text").split() == ["01", "平包針"], "只寫編號、針法、名稱"
    assert int(str(app.rows["height"])) == 4
    app.update_doc(make(7), 0)
    app.update()
    assert int(str(app.rows["height"])) == 7, "高度跟著件數"
    app.update_doc(make(40), 0)
    app.update()
    assert app.rows.winfo_height() <= app.side.winfo_height() * 0.4, "最多四成"
    doc = make(2)
    doc["objects"][0]["svg_id"] = "很長很長的名稱" * 8
    app.update_doc(doc, 0)
    app.update()
    text, font = app.rows.item("0", "text"), tkfont.Font(app, font=theme.font(app.dpi_factor))
    x, _, width, _ = app.rows.bbox("0", "#0")
    assert text.endswith("…") and font.measure(text) + app.chips[0].width() + 25 * app.dpi_factor <= width
    assert "很長很長的名稱" * 5 in app.row_tips[0] and "包針間距" in app.row_tips[0], "細節在提示裡"


def order(app):
    app.update_doc(make(1), 0)
    app.update()
    line = [app.entries["color"], app.entries["spacing"], app.entries["split_mm"], app.toggles["center"],
            app.buttons["建立方向線"], app.buttons["線材資料"]]
    tops = [w.winfo_rooty() for w in line]
    assert tops == sorted(tops) and len(set(tops)) == len(tops), tops
    for w in [*line, app.toggles["edge_base"], app.toggles["zig_base"], app.buttons["用每一對當方向線"]]:
        assert shown(app, w), (w, "預設視窗不用捲動就看得到")
    ends = {app.entries[k].winfo_rootx() + app.entries[k].winfo_width() for k in ("color", "spacing", "cycles", "split_mm")}
    assert len(ends) == 1 and len({app.entries[k].winfo_width() for k in ("color", "spacing", "cycles")}) == 1
    app.toggles["auto"].event_generate("<Enter>")
    app.update()
    assert app.tip.winfo_ismapped() and "0.400 mm" in app.tip["text"], "間距說明在提示裡"
    app.toggles["auto"].event_generate("<Leave>")


def thread(app):
    app.update_doc(make(1), 0)
    app.update()
    title = lambda: app.buttons["線材資料"]["text"]
    assert not app.entries["brand"].winfo_ismapped() and "展開" in title()
    app.buttons["線材資料"].invoke()
    app.update()
    assert app.entries["brand"].winfo_ismapped()
    app.vars["brand"].set("Madeira")
    app.vars["needle"].set("3")
    app.buttons["線材資料"].invoke()
    app.update()
    assert not app.entries["brand"].winfo_ismapped() and "Madeira" in title() and "3" in title(), title()
    assert app.doc["objects"][0]["thread"]["brand"] == "Madeira"


def warn(app):
    app.update_doc(make(2), 0)
    app.update()
    lit = lambda i: app.chips[i].transparency_get(0, 0) is False
    report = dict(fill_limits=[dict(object=2, status="over", block_max_mm=9, requested_mm=3)])
    app.show_warning(report)
    marked = lambda i: "warned" in app.rows.item(str(i), "tags")
    assert app.warned == {1} and marked(1) and not marked(0), (app.warned, app.rows.item("1"))
    assert lit(1) and not lit(0), "色塊左邊要有橘線"
    app.select_layer_object(1)
    assert lit(1), "選中也看得到"
    app.vars["spacing"].set("0.5")
    assert app.apply()
    assert not app.warned and not lit(1) and not marked(1)


def drawing(app):
    """畫平包針時，點法緊接在清單下面。"""
    app.update_doc(make(2), 0)
    app.start("satin")
    app.update()
    gap = app.guide.winfo_rooty() - (app.listing.winfo_rooty() + app.listing.winfo_height())
    assert 0 <= gap < 30 * app.dpi_factor and app.rows.winfo_height() < app.side.winfo_height() * 0.4, gap
    app.reset()


def typing(app):
    """游標在輸入框時，Ctrl+Z 只動這一格。"""
    def key(name):
        app.focus_get().event_generate(name)
        app.update()

    def focus(name):
        app.entries[name].focus_force()
        app.update()

    app.update_doc(make(1), 0)
    app.change("add", kind="satin", points=deepcopy(BAND), color="#445566", select=0)
    before = app.doc
    focus("spacing")
    key("<Control-z>")
    assert app.doc == before and "先點一下畫布" in app.status["text"], "沒打字時不能動到設計"
    app.vars["spacing"].set("0.")
    key("<Control-z>")
    assert app.vars["spacing"].get() == "0.4" and app.doc == before
    focus("spacing")
    app.vars["spacing"].set("0.6")
    key("<Return>")
    assert app.doc["objects"][0]["params"]["spacing"] == 0.6
    focus("spacing")
    key("<Control-z>")
    assert app.doc == before and app.focus_get() is app.entries["spacing"], "剛套用的值可以退回"
    key("<Control-z>")
    assert app.doc == before, "再按一次也不能動到設計"
    key("<Control-y>")
    assert app.doc["objects"][0]["params"]["spacing"] == 0.6
    app.undo()
    focus("spacing")
    app.change("delete", select=0)
    app.undo()
    focus("spacing")
    kept = app.doc
    key("<Control-y>")
    assert app.doc == kept, "重做也一樣"
    app.c.focus_force()
    app.update()
    key("<Control-z>")
    assert app.doc != before, "在畫布上照常復原設計"


def boxes(app):
    """方向線編號框和平包針寬度框：Ctrl+Z 只還原框裡的字。"""
    def key(box, name):
        box.event_generate(name)
        app.update()

    def focus(box):
        app.c.focus_force()
        app.update()
        box.focus_force()
        app.update()
        return box

    doc = execute(make(1), "rungs", index=0, lines=[[[4, y], [16, y]] for y in (10, 18, 26)])
    app.update_doc(doc, 0)
    app.change("add", kind="satin", points=deepcopy(BAND), color="#445566", select=0)
    before = app.doc
    app.pick_rung(0)
    box = focus(app.rung_box)
    for name in ("<Control-z>", "<Control-y>", "<Control-Shift-Z>"):
        key(box, name)
        assert app.doc == before and "先點一下畫布" in app.status["text"], name
    app.rung_number.set("3")
    key(box, "<Control-z>")
    assert app.doc == before and app.rung_number.get() == "1" and app.rung == 0
    key(box, "<Control-z>")
    assert app.doc == before
    key(box, "<Control-y>")
    assert app.doc == before and app.rung_number.get() == "3" and app.rung == 2
    app.c.focus_force()
    app.update()
    key(app.c, "<Control-z>")
    assert app.doc != before, "在畫布上照常復原"

    app.update_doc(make(1), 0)
    app.start("satin")
    panel = app.satin_input
    panel.order.set("center")
    points = [[20, 20], [30, 22], [40, 20]]
    app.draft = deepcopy(points)
    app.draw()
    app.update()
    box = focus(panel.width_box)
    key(box, "<Control-z>")
    assert app.draft == points and "先按 Enter" in app.status["text"], app.status["text"]
    old = panel.width.get()
    panel.width.set("5")
    key(box, "<Control-z>")
    assert app.draft == points and panel.width.get() == old
    key(box, "<Control-Shift-Z>")
    assert app.draft == points and panel.width.get() == "5"
    panel.width.set(old)
    key(box, "<Return>")
    key(app.focus_get(), "<Control-z>")
    assert app.draft == points[:2], "回到畫布後照常退一點"
    app.draft = []
    app.reset()
    panel.order.set("pairs")


STEPS = dict(drawing=drawing, typing=typing, boxes=boxes, rows=rows, order=order, thread=thread, warn=warn)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, APPDATA=tmp):
        for dpi in (96, 144):
            app, errors = scaled_app(dpi), []
            app.report_callback_exception = lambda *e: errors.append(e)
            try:
                app.update()
                for name in sys.argv[1:] or STEPS:
                    STEPS[name](app)
                    assert not errors, errors
                    print("通過 ", dpi, name)
            finally:
                app.saved = app.doc
                app.close()
