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


CHECKS = [scroll_check]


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
