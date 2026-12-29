"""平包針介面六點：假警告、點法切換、葉尖提示、名稱與復原、左右標亮、前一件的結束。

會開視窗，請用 quiet.py 包起來。
"""

import os
import sys
import tempfile
import tkinter as tk
from types import SimpleNamespace
from unittest.mock import patch

from satin_point_check import column, design, run, satin
from studio import Studio
from studio_core import FIELDS, blank


def words(widget):
    return "\n".join(w["text"] for w in widget.winfo_children() if isinstance(w, tk.Label))


def check(app):
    panel = app.satin_input
    errors = []
    app.report_callback_exception = lambda *e: errors.append(e)

    def begin(order, points=()):
        app.update_doc(blank(), -1)
        app.start("satin")
        panel.options[order].invoke()
        for p in points:
            click(p)

    def click(p):
        x, y = app.screen(*p)
        app.press(SimpleNamespace(x=x, y=y))
        app.update()

    def message():
        return panel.message["text"]

    def can_finish():
        return app.guide_finish["state"] == app.buttons["完成"]["state"] == "normal"

    # 1 先點完整左側：途中不報錯、不畫假色帶，按完成才檢查
    left, right = [[10, 10], [22, 12], [34, 10], [44, 14]], [[10, 16], [22, 18], [34, 16], [44, 20]]
    begin("rails")
    for n, p in enumerate(left + right, 1):
        click(p)
        assert message() == "" and f"已點 {n} 點" in app.step_label["text"], (n, message())
        assert not app.c.find_withtag("satin-band") and not app.c.find_withtag("satin-pair")
        assert len(app.c.find_withtag("satin-number")) == n
        assert can_finish() == (n >= 4)
    app.finish()
    assert app.doc["objects"][0]["points"] == left + right
    begin("rails", left + right[:3])
    app.finish()
    assert message() == app.status["text"] == "現在共 7 點，左右兩側的點數要一樣。" and app.draft == left + right[:3]
    click(right[3])
    assert message() == ""
    begin("rails", [[10, 5], [40, 5], [10, 20], [40, 20]])
    app.finish()
    assert "第 1 對太寬（15.00 mm）" in message() and not app.doc["objects"]
    app.split_toggle.invoke()
    app.finish()
    assert app.doc["objects"][0]["params"]["split_mm"] == 7
    print("通過  1 分側輸入：途中不報錯也不畫色帶，按完成才檢查")

    # 2 點到一半可換點法，點都留著
    begin("pairs", left[:2])
    assert "第 1 對太寬（12.17 mm）" in message() and "改選上面的點法，已點的點會保留" in message()
    assert panel.options["rails"]["state"] == "normal"
    panel.options["rails"].invoke()
    assert app.draft == left[:2] and message() == ""
    for p in left[2:] + right:
        click(p)
    panel.options["pairs"].invoke()
    assert app.draft == left + right and app.c.find_withtag("satin-pair")
    panel.options["rails"].invoke()
    app.finish()
    assert app.doc["objects"][0]["points"] == left + right
    print("通過  2 點到一半可換點法，已點的點保留")

    # 3 葉尖
    begin("pairs", [[20, 10], [20, 10]])
    assert message() == "第 1 對太窄（0.00 mm）。尖端左右請隔開至少 0.4 mm，Ctrl+Z 退一點。"
    assert "請先退回" in app.step_label["text"] and "第 2 對" not in panel.next_step
    assert app.draft == [[20, 10], [20, 10]], "不能自動撐開使用者的點"
    app.undo()
    click([20.4, 10])
    assert "太窄" not in message() and app.draft[-1] == [20.4, 10]
    print("通過  3 葉尖說出要隔開多少、怎麼退，不動使用者的點")

    # 6 名稱與復原
    wide = [[10, 5], [10, 20], [40, 5], [40, 20]]
    begin("pairs", wide)
    app.split_toggle.invoke()
    app.reset()
    app.undo()
    assert app.draft == wide and app.split_draft.get() and can_finish(), "取消再復原，勾選要回來"
    app.undo()
    app.redo()
    assert app.draft == wide and app.split_draft.get(), "重做也要帶著勾選"
    app.finish()
    app.start("satin")
    assert not app.split_draft.get(), "新的一件不沿用上一件的勾選"
    app.reset()
    label = FIELDS["split_mm"][0]
    assert label == "長針分割 mm（0 關閉）"
    app.update_doc(app.doc, 0)
    app.update()
    row = app.entries["split_mm"].master
    name = next(w for w in row.winfo_children() if isinstance(w, tk.Label))
    assert name["text"] == label and name.winfo_width() >= name.winfo_reqwidth(), "欄位名稱被切掉"
    app.vars["split_mm"].set("0")
    assert not app.apply()
    assert "開啟長針分割即可" in app.errors["split_mm"]["text"] and "設為 7" in app.status["text"]
    app.vars["split_mm"].set("0.2")
    assert not app.apply() and app.errors["split_mm"]["text"] == label + " 請填 0 或 0.5–10"
    app.refresh()
    assert "長針分割 mm 7" in app.rows.item("0", "text")
    print("通過  6 名稱統一成長針分割；復原與重做帶著勾選")

    # 5 左右名稱與標亮；4 同一視窗改前一件的結束
    i, l = column(12, (20, 25, 30)), column(17, (10, 20, 25, 30, 40))
    doc = design(satin(i, 0), satin(l))
    doc["objects"][0]["commands"]["trim"] = True
    app.update_doc(doc, 1)
    app.update()

    def pick(key, name):
        box = app.pin_boxes[key]
        box.current(next(k for k, v in enumerate(box["values"]) if v.split("   ")[0] == name))
        app.update()

    def marks():
        return sorted(app.c.itemcget(t, "text") for t in app.c.find_withtag("pin-label"))

    app.buttons["起收針與移動"].invoke()
    app.update()
    names = [v.split("   ")[0] for v in app.pin_boxes["start"]["values"]]
    assert names == ["自動"] + [f"{s} {n}" for s in "左右" for n in range(1, 6)], names
    assert marks() == []
    pick("start", "左 3")
    pick("end", "右 5")
    pick("previous", "右 2")
    assert marks() == ["前一件結束 右 2", "結束 右 5", "開始 左 3"], marks()
    dots = [app.c.coords(t) for t in app.c.find_withtag("pin") if app.c.type(t) == "oval"]
    centers = {(round((a+c)/2), round((b+d)/2)) for a, b, c, d in dots}
    assert centers == {tuple(map(round, app.screen(*p))) for p in ((17, 25), (20, 40), (15, 25))}, centers
    boxes = [app.c.coords(t) for t in app.c.find_withtag("pin-box")] + dots
    for n, (a, b, c, d) in enumerate(boxes):
        assert not any(a < g and e < c and b < h and f < d for e, f, g, h in boxes[n+1:]), "標籤互相蓋住"
    app.draw()
    assert len(marks()) == 3, "重畫後標記要還在"
    w = app.machine_window
    assert "只改這裡的開始，跳針可能變長" in words(w) and "多跳一次" not in words(w)
    x, y = app.c.winfo_rootx(), app.c.winfo_rooty()
    for a, b in centers:
        assert not (w.winfo_rootx() <= a+x <= w.winfo_rootx()+w.winfo_width()
                    and w.winfo_rooty() <= b+y <= w.winfo_rooty()+w.winfo_height()), "視窗蓋住標記"
    app.buttons["套用命令"].invoke()
    app.update()
    assert app.doc["objects"][0]["commands"] == {"start": 0, "trim": True, "end": 4}, app.doc["objects"][0]
    assert app.doc["objects"][1]["commands"] == {"start": 2, "end": 9}
    assert app.index == 1 and not app.c.find_withtag("pin"), "關窗後標記要清掉"
    app.undo()
    assert app.doc == doc, "兩件一起改，復原一次就回來"
    app.redo()
    app.buttons["起收針與移動"].invoke()
    assert app.pin_boxes["previous"].get().startswith("右 2")
    app.pin_boxes["previous"].current(0)
    app.buttons["套用命令"].invoke()
    assert app.doc["objects"][0]["commands"] == {"start": 0, "trim": True}
    same = app.doc
    app.buttons["起收針與移動"].invoke()
    app.buttons["套用命令"].invoke()
    assert app.doc == same
    for objects, index in ((design(satin(i), satin(l)), 0), (design(run((5, 5), (9, 9)), satin(l)), 1)):
        app.update_doc(objects, index)
        app.buttons["起收針與移動"].invoke()
        assert "previous" not in app.pin_boxes and "只改這裡，跳針可能變長" in words(app.machine_window)
        app.machine_window.destroy()
    print("通過  5 左右名稱和畫布標亮；4 同一視窗改前一件的結束，復原一次")
    assert not errors, errors


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, APPDATA=tmp):
        app = Studio()
        try:
            app.update()
            check(app)
        finally:
            app.saved = app.doc
            app.draft, app.mode = [], None
            app.close()
    print("全部通過")
