"""畫布上的多個洞：加一個、點選、只刪一個、加刪拖點、存檔重開。"""
import os
import sys
import tempfile
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from layout_check import scaled_app
from pen_tool_check import key, tap
from studio_core import blank, execute
from studio_geometry import holes


def box(x, y, size=6):
    return [[x, y], [x+size, y], [x+size, y+size], [x, y+size]]


SPOTS = [box(6, 6), box(20, 20), box(36, 36)]


def start(app, rings=()):
    doc = execute(blank(), "add", kind="fill", points=box(2, 2, 46), color="#223344")
    for ring in rings:
        doc = execute(doc, "add_hole", points=ring)
    app.update_doc(doc, 0)
    app.use("選取")
    app.use("節點")
    app.update()


def now(app):
    return holes(app.doc["objects"][0])


def orange(app):
    """畫面上變橘的洞。"""
    return [n for n in range(1, 21) for i in app.c.find_withtag(f"hole{n}") if app.c.itemcget(i, "fill") == "#ff7a00"]


def marked(app):
    return [n for n in range(1, len(now(app))+1) if app.buttons[f"洞 {n}"].on]


def can(app, label):
    return app.buttons[label]["state"] == "normal"


def adding(app):
    start(app)
    assert app.buttons["畫孔洞"]["text"] == "新增洞" and not can(app, "移除孔洞") and "沒有洞" in app.why("移除孔洞")
    for n, ring in enumerate(SPOTS, 1):
        app.buttons["畫孔洞"].invoke()
        for p in ring:
            tap(app, p)
        key(app, "<Return>")
        assert now(app) == SPOTS[:n], "加一個，原本的不變"
        assert orange(app) == [n] and marked(app) == [n] and can(app, "移除孔洞"), "自動選中新洞"
    tap(app, [23, 20])
    before = deepcopy(app.doc)
    assert orange(app) == [2] and marked(app) == [2], "點邊線選中"
    app.buttons["移除孔洞"].invoke()
    assert now(app) == [SPOTS[0], SPOTS[2]] and not orange(app) and not can(app, "移除孔洞")
    assert app.why("移除孔洞") == "先點一個洞"
    app.undo()
    assert app.doc == before, "復原後其餘完全不變"
    path = Path(tempfile.mkdtemp(dir=os.environ["APPDATA"])) / "holes.json"
    assert app.write(path)
    with patch("studio.filedialog.askopenfilename", return_value=str(path)):
        app.open()
    app.update()
    assert app.doc == before, "存檔重開後相同"


def picking(app):
    start(app, SPOTS)
    app.buttons["洞 3"].invoke()
    assert orange(app) == [3] and marked(app) == [3]
    tap(app, [23, 23])
    assert orange(app) == [2], "點洞裡面也算"
    key(app, "<Delete>")
    assert now(app) == [SPOTS[0], SPOTS[2]] and len(app.doc["objects"]) == 1, "Delete 只刪選中的洞"
    key(app, "<Delete>")
    assert len(app.doc["objects"]) == 1 and len(now(app)) == 2, "再按一次不能刪掉整件"
    tap(app, [36, 36])
    assert orange(app) == [2] and app.node is not None
    app.undo()
    tap(app, [20, 20])
    key(app, "<Delete>")
    assert [len(r) for r in now(app)] == [4, 3, 4], "選中點時只刪點"
    tap(app, [15, 30])
    assert not orange(app), "點別的地方就不選"
    app.use("選取")
    assert not orange(app)
    # 只有一個洞：不必點
    start(app, SPOTS[:1])
    assert can(app, "移除孔洞") and orange(app) == [1]
    app.buttons["移除孔洞"].invoke()
    assert not now(app)


def points(app):
    start(app, SPOTS)
    app.buttons["加點"].invoke()
    tap(app, [23, 20])
    assert [len(r) for r in now(app)] == [4, 5, 4] and "孔洞 2 第 2 點" in app.status["text"], app.status["text"]
    app.buttons["加點"].invoke()
    from pen_tool_check import at
    app.c.event_generate("<Motion>", **at(app, [36, 36]))
    app.update()
    app.c.event_generate("<Button-1>", **at(app, [36, 36]))
    app.c.event_generate("<B1-Motion>", **at(app, [34, 34]))
    app.c.event_generate("<ButtonRelease-1>", **at(app, [34, 34]))
    app.update()
    assert now(app)[2][0] == [34, 34] and now(app)[0] == SPOTS[0] and len(now(app)[1]) == 5, now(app)


def limit(app):
    many = [box(4 + 8*(n % 5), 4 + 9*(n//5), 4) for n in range(20)]
    start(app, many[:19])
    assert app.hole_box["values"][18] == "洞 19" and "洞 1" not in [b["text"] for b in app.hole_box.master.winfo_children()[:1]]
    app.hole_box.current(6)
    app.hole_box.event_generate("<<ComboboxSelected>>")
    app.update()
    assert orange(app) == [7] and app.hole_box.get() == "洞 7"
    assert can(app, "畫孔洞")
    start(app, many)
    assert not can(app, "畫孔洞") and app.why("畫孔洞") == "最多 20 個洞"


STEPS = dict(adding=adding, picking=picking, points=points, limit=limit)
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, APPDATA=tmp):
        app, errors = scaled_app(144), []
        app.report_callback_exception = lambda *e: errors.append(e)
        try:
            app.update()
            for name in sys.argv[1:] or STEPS:
                STEPS[name](app)
                assert not errors, errors
                print("通過 ", name)
        finally:
            app.mode, app.draft = None, []
            app.saved = app.doc
            app.close()
