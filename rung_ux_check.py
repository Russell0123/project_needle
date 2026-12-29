"""方向線操作與針路提醒的畫面檢查。從 repo 根目錄用 quiet.py 執行。"""

import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from studio_core import blank, execute

LADDER = [[10, y] for y in (5, 15, 25, 35, 45)] + [[18, y] for y in (5, 15, 25, 35, 45)]


def design(count=2, lines=(), points=LADDER, **params):
    doc = blank()
    for i in range(count):
        doc = execute(doc, "add", kind="satin", color=f"#22{i}344", params=params,
                      points=[[x + 20*i, y] for x, y in points])
    return execute(doc, "rungs", index=0, lines=[list(map(list, x)) for x in lines])


def rung(y, tilt=0):
    return [[9, y], [19, y + tilt]]


def click(app, x, y, dx=0, dy=0):
    x, y = map(round, app.screen(x, y))
    for event, u, v in (("<Motion>", x, y), ("<Button-1>", x, y), ("<B1-Motion>", x+dx, y+dy),
                        ("<ButtonRelease-1>", x+dx, y+dy)):
        app.c.event_generate(event, x=u, y=v)
        app.update()


def lines(app):
    return app.doc["objects"][0].get("rungs", [])


def scroll_check(app):
    app.geometry("%dx%d" % app.minsize())
    app.update_doc(design(), 0)
    app.update()
    for step in ("加一條", "加一條", "刪除此條"):
        app.inspector.yview_moveto(1)
        app.update()
        was = app.inspector.canvasy(0)
        assert was > 0
        app.buttons[step].invoke()
        app.update()
        assert abs(app.inspector.canvasy(0) - was) < 45, (step, was, app.inspector.canvasy(0))
        b = app.buttons[step]
        top = b.winfo_rooty() - app.inspector.winfo_rooty()
        assert 0 <= top and top + b.winfo_height() <= app.inspector.winfo_height(), f"{step} 按完要還看得到"
    app.rows.selection_set("1")
    app.update()
    assert app.index == 1 and app.inspector.canvasy(0) == 0, "換物件要回頂端"
    print("通過  按方向線按鈕後右欄留在原地，換物件才回頂端")


def pick_check(app):
    orange = lambda j: app.c.itemcget(app.c.find_withtag(f"line{j}")[0], "fill") == "#ff7a00"

    def key(name="Delete"):
        app.c.focus_force()
        app.update()
        app.c.event_generate(f"<{name}>")
        app.update()

    three = [rung(12), rung(22), rung(32)]
    for way in ("Delete", "刪除此條"):
        app.update_doc(design(lines=three), 0)
        app.update()
        click(app, 14, 22.3)  # 差一點點也點得到
        assert app.rung == 1 and orange(1) and not orange(0) and app.rung_number.get() == "2"
        assert app.index == 0 and lines(app) == three and "第 2 條" in app.status["text"]
        key() if way == "Delete" else app.buttons[way].invoke()
        app.update()
        assert lines(app) == [three[0], three[2]] and len(app.doc["objects"]) == 2, way
        assert app.rung is None and app.status["text"].startswith("已刪第 2 條")
        app.undo()
        assert lines(app) == three
    app.rung_number.set("3")  # 改編號，畫布跟著變色
    assert app.rung == 2 and orange(2)
    app.rung_number.set("")
    assert app.rung is None and not orange(2)
    # 點端點只選中，不能讓線偷偷移動；真的拖才移動，移完仍選著
    odd = [rung(12), [[9.04, 22.03], [19, 22]]]
    app.update_doc(design(lines=odd), 0)
    app.update()
    click(app, 9.04, 22.03, 1, 1)
    assert app.rung == 1 and lines(app) == odd
    click(app, 19, 22, 0, 20)
    assert lines(app)[1][1][1] > 22.5 and app.rung == 1 and orange(1)
    # 點別的地方就取消；沒選線時 Delete 照舊刪物件
    click(app, 14, 17)
    assert app.rung is None and app.index == 0
    click(app, 14, 12)
    app.buttons["加一條"].invoke()
    assert app.rung is None, "加線後編號會重排，不能留著舊的選取"
    click(app, 14, 12)
    click(app, 5, 48)
    assert app.rung is None
    key()
    assert len(app.doc["objects"]) == 1 and not lines(app)
    # 只剩一條
    for way in ("Delete", "刪除此條", "按編號"):
        app.update_doc(design(lines=[rung(22)]), 0)
        app.update()
        assert app.rung_number.get() == "1"
        if way != "按編號":
            click(app, 14, 22)
        key() if way == "Delete" else app.buttons["刪除此條"].invoke()
        assert lines(app) == [] and len(app.doc["objects"]) == 2, way
    # 換物件要忘掉上一件的線
    both = execute(design(lines=three), "rungs", index=1, lines=[[[x+20, y] for x, y in r] for r in three])
    app.update_doc(both, 0)
    app.update()
    click(app, 14, 22)
    app.rows.selection_set("1")
    app.update()
    assert app.index == 1 and app.rung is None
    print("通過  點線選中變色，刪除鈕與 Delete 都刪那一條，剩一條也刪得掉")


def names_check(app):
    def shown():
        found = [w for w in walk(app.panel) if w.winfo_class() == "Button" and "色" not in w["text"]]
        return [w["text"] for w in sorted(found, key=lambda w: (w.winfo_rooty(), w.winfo_rootx()))]

    def walk(w):
        for child in w.winfo_children():
            yield child
            yield from walk(child)

    app.update_doc(design(), 0)
    app.update()
    assert shown() == ["建立方向線", "加一條", "用每一對當方向線"], shown()
    app.buttons["用每一對當方向線"].invoke()
    app.update()
    assert shown() == ["加一條", "改用每一對（取代現有）", "刪除此條", "移除全部"], shown()
    app.buttons["移除全部"].invoke()
    assert not lines(app) and app.status["text"].startswith("已移除全部方向線")
    assert "起收針與移動" in app.buttons and "定位與移動" not in app.buttons
    app.buttons["起收針與移動"].invoke()
    app.update()
    titles = [w for w in app.winfo_children() if w.winfo_class() == "Toplevel" and w.title() == "起收針與移動"]
    assert len(titles) == 1
    titles[0].destroy()
    print("通過  取代、移除全部都寫清楚，移除全部排最後；下排改叫「起收針與移動」")


CHECKS = [scroll_check, pick_check, names_check]


def main():
    from studio import Studio

    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, APPDATA=tmp):
        app, errors = Studio(), []
        app.report_callback_exception = lambda *e: errors.append(e)
        try:
            app.update()
            for check in CHECKS:
                check(app)
                assert not errors, errors
        finally:
            app.saved, app.draft, app.mode = app.doc, [], None
            app.close()
    print("全部通過")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
