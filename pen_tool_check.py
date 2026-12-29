"""鋼筆的完成方式、封閉、退點，以及畫完換針法。用真的滑鼠和鍵盤事件。

從 repo 根目錄用 quiet.py 執行；後面可加段落名稱：drawing others swapping。
"""

import os
import sys
import tempfile
from concurrent.futures import Future
from unittest.mock import patch

from outline_check import WAVE, fill
from studio_core import blank, execute

LINE = [[5, 5], [20, 8], [35, 5]]
FACE = [[5, 5], [35, 5], [35, 35], [5, 35]]


def at(app, point, dx=0):
    x, y = map(round, app.screen(*point))
    return dict(x=x+dx, y=y)


def tap(app, point, dx=0, times=1, state=0):
    spot = at(app, point, dx)
    app.c.event_generate("<Motion>", state=state, **spot)
    for _ in range(times):
        app.c.event_generate("<ButtonPress-1>", state=state, **spot)
        app.c.event_generate("<ButtonRelease-1>", state=state | 0x100, **spot)
    app.update()


def key(app, name):
    app.c.focus_force()
    app.update()
    app.c.event_generate(name)
    app.update()


def fresh(app, doc=None):
    app.reset()
    app.update_doc(doc or blank(), 0 if doc else -1)
    app.history, app.last_line, app.last_face, app.last_pen = [], "run", "fill", "pen"
    app.use("選取")
    app.buttons["鋼筆"].invoke()
    app.update()


def drawing(app):
    def done(kind, points, count=1):
        o = app.doc["objects"]
        assert len(o) == count and o[-1]["kind"] == kind, (kind, len(o), app.status["text"])
        assert [[round(v) for v in p] for p in o[-1]["points"]] == points, o[-1]["points"]
        assert app.index == count-1 and not app.mode and app.current_tool() == "鋼筆", "選到新物件，鋼筆還在"
        assert app.inspector.winfo_ismapped() and app.buttons["＋一般"].winfo_ismapped(), "右欄可立刻改針法"

    for way in ("Enter", "右鍵", "點兩下"):
        fresh(app)
        for p in LINE[:-1]:
            tap(app, p)
        assert app.step_label["text"] == "鋼筆，已點 2 點"
        assert app.c.find_withtag("node1") and not app.c.find_withtag("node2"), "點過的點要看得到"
        tap(app, LINE[-1], times=2 if way == "點兩下" else 1)
        if way == "Enter":
            key(app, "<Return>")
        elif way == "右鍵":
            app.c.event_generate("<Button-3>", **at(app, [40, 40]))
            app.update()
        done("run", LINE)
    # 接著畫下一件，不用再按鋼筆
    for p in ([5, 20], [20, 20]):
        tap(app, p)
    key(app, "<Return>")
    done("run", [[5, 20], [20, 20]], 2)
    key(app, "<Control-z>")
    assert len(app.doc["objects"]) == 1

    # 點回第一點：靠近才變色，8 像素內封閉
    near = round(6 * app.dpi_factor)
    fresh(app)
    for p in FACE[:2]:
        tap(app, p)
    app.c.event_generate("<Motion>", **at(app, FACE[0]))
    assert not app.c.find_withtag("close"), "只有 2 點還不能封閉"
    for p in FACE[2:]:
        tap(app, p)
    app.c.event_generate("<Motion>", **at(app, FACE[0], near*2))
    assert not app.c.find_withtag("close")
    app.c.event_generate("<Motion>", **at(app, FACE[0], near))
    assert app.c.find_withtag("close") and "封閉" in app.status["text"]
    app.c.event_generate("<Motion>", state=1, **at(app, FACE[0], near))
    assert not app.c.find_withtag("close"), "按住 Shift 不吸附"
    tap(app, FACE[0], near, times=2)  # 連點也只封閉一次，不多畫一點
    done("fill", FACE)
    assert app.status["text"].startswith("已變更"), app.status["text"]
    # Shift：首尾相接的線
    fresh(app)
    for p in FACE:
        tap(app, p)
    tap(app, FACE[0], state=1)
    assert len(app.draft) == 5 and app.mode == "pen"
    key(app, "<Return>")
    done("run", FACE + FACE[:1])
    # 交叉的形狀不能封閉：留在畫圖，也不會偷偷變成線
    fresh(app)
    cross = [[5, 5], [35, 35], [35, 5], [5, 30]]
    for p in cross:
        tap(app, p)
    tap(app, cross[0], times=2)
    assert app.mode == "pen" and len(app.draft) == 4 and not app.doc["objects"], app.status["text"]
    # 退點、取消、回選取
    key(app, "<BackSpace>")
    assert len(app.draft) == 3
    key(app, "<Control-z>")
    assert len(app.draft) == 2
    key(app, "<Escape>")
    assert not app.draft and not app.mode and app.current_tool() == "鋼筆"
    assert app.status["text"] == app.PEN_HINT, "還在鋼筆，提示也要是鋼筆的"
    key(app, "<Escape>")
    assert app.current_tool() == "選取"
    # 只有 1 點完成不了，要說原因
    fresh(app)
    tap(app, LINE[0], times=2)
    assert len(app.draft) == 1 and "還差 1 點" in app.status["text"]
    # 在欄位裡打字，按鍵只作用於欄位
    fresh(app, dict(blank(), objects=execute(blank(), "add", kind="run", color="#112233", points=LINE)["objects"]))
    entry = app.entries["step"]
    entry.focus_force()
    app.update()
    entry.delete(0, "end")
    entry.insert(0, "2.55")
    app.draft = []
    entry.event_generate("<BackSpace>")
    app.update()
    assert entry.get() == "2.5" and len(app.doc["objects"]) == 1
    print("通過  Enter、右鍵、點兩下、封閉；退點、取消、Shift、接著畫")


def others(app):
    """平包針、逐針、洞也能這樣完成；平包針和逐針不封閉。"""
    pairs = [[5, 5], [5, 10], [20, 5], [20, 10]]
    for name, kind, points in (("＋平包針", "satin", pairs), ("＋逐針", "manual", [[5, 5], [8, 5], [8, 8], [5, 8]])):
        for way in ("Enter", "右鍵", "點兩下"):
            fresh(app)
            app.buttons[name].invoke()
            app.update()
            if kind == "satin":
                app.satin_input.order.set("pairs")
            for p in points[:-1]:
                tap(app, p)
            tap(app, points[-1], times=2 if way == "點兩下" else 1)
            app.c.event_generate("<Motion>", **at(app, points[0]))
            assert not app.c.find_withtag("close"), name
            if way == "Enter":
                key(app, "<Return>")
            elif way == "右鍵":
                app.c.event_generate("<Button-3>", **at(app, [40, 40]))
                app.update()
            o = app.doc["objects"]
            assert len(o) == 1 and o[0]["kind"] == kind and len(o[0]["points"]) == 4, (name, way, app.status["text"])
            assert app.last_pen == kind and app.current_tool() == "鋼筆"
        tap(app, [30, 30])
        assert app.mode == kind and len(app.draft) == 1, "記住上次的畫法"
        key(app, "<BackSpace>")
        assert not app.draft
    fresh(app, fill())
    app.doc["objects"][0].pop("hole", None)
    app.hole()
    hole = [[15, 15], [20, 15], [20, 20], [15, 20]]
    for p in hole + hole[:1]:
        tap(app, p)
    assert len(app.doc["objects"][0].get("hole", [])) == 4 and app.editing == "節點", app.status["text"]
    print("通過  平包針、逐針和洞的完成方式")


def swapping(app):
    fresh(app)
    for p in LINE:
        tap(app, p)
    key(app, "<Return>")
    line = [p[:] for p in app.doc["objects"][0]["points"]]
    obj = lambda: app.doc["objects"][0]

    def swap(label):
        app.buttons[label].invoke()
        app.update()

    for label, kind in (("三次繡", "bean"), ("鋸齒", "zigzag"), ("平包針", "satin"), ("平針", "run")):
        before, steps = app.doc, len(app.history)
        assert app.buttons[label].winfo_ismapped() and app.buttons[label]["state"] == "normal"
        swap(label)
        assert obj()["kind"] == kind and app.buttons[label].on, app.status["text"]
        assert (obj()["centerline"]["points"] if kind == "satin" else obj()["points"]) == line, "點完全相同"
        assert len(app.history) == steps+1 and "已換成" in app.status["text"]
        app.undo()
        assert app.doc == before
        app.redo()
        app.update()
    # 平包針寬度第一次用預設，改過後換回來還在
    swap("平包針")
    app.vars["band"].set("4")
    assert app.apply()
    swap("平針")
    swap("平包針")
    assert obj()["centerline"]["width"] == 4
    app.add_points(False)
    app.buttons["加一條"].invoke()
    assert obj().get("rungs")
    swap("平針")
    assert "方向線" in app.status["text"] and "Ctrl+Z" in app.status["text"] and obj()["points"] == line
    app.undo()
    assert obj().get("rungs")
    # 換過的針法，下一條線沿用；連續畫只要點和 Enter
    fresh(app)
    for n in range(2):
        for p in LINE:
            tap(app, p)
        key(app, "<Return>")
        if not n:
            swap("三次繡")
    assert [o["kind"] for o in app.doc["objects"]] == ["bean", "bean"]
    for n in range(2):
        face = [[x+n*8, y+n*8] for x, y in FACE]  # 錯開，免得和上一下連成點兩下
        for p in face + face[:1]:
            tap(app, p)
        if not n:
            swap("輪廓")
    assert [o["kind"] for o in app.doc["objects"][2:]] == ["contour", "contour"]
    # 不能換的都說原因
    fresh(app, WAVE)
    for label in ("平針", "三次繡", "鋸齒"):
        b = app.buttons[label]
        assert b["state"] == "disabled"
        b.event_generate("<ButtonPress-1>")
        assert app.status["text"] == "左右點的平包針沒有中心線，不能改成線"
    manual = execute(blank(), "add", kind="manual", color="#112233", points=LINE)
    fresh(app, manual)
    assert not any(k in app.buttons and app.buttons[k].winfo_exists() for k in ("平針", "填針"))
    swap("逐針")
    assert app.status["text"] == "逐針是固定針點，不能換針法" and app.doc == manual
    fresh(app, fill())
    swap("波紋")
    assert app.doc == fill() and "洞" in app.status["text"], app.status["text"]
    # 正在看針路時換，會自動重算
    doc = execute(blank(), "add", kind="run", color="#112233", points=LINE)
    fresh(app, doc)
    app.parts = [("#112233", [(0, 0), (1, 1)])]
    app.draw()
    with patch.object(app.pool, "submit", return_value=Future()) as submit:
        swap("三次繡")
    submit.assert_called_once()
    app.busy = False
    print("通過  線和色塊換針法，點不變、一步復原、設定還在，不能換會說原因")


def band(app):
    """中心線草稿取消後改了設定，復原和重做都要帶回原本的寬度和平滑。"""
    fresh(app)
    box = app.satin_input
    app.start("satin")
    box.order.set("center")
    for p in LINE:
        tap(app, p)
    box.width.set("4.5")
    box.smooth.set(False)
    app.update()
    key(app, "<Escape>")
    box.width.set("2")
    box.smooth.set(True)
    app.undo()
    app.update()
    now = lambda: (app.draft, box.order.get(), box.width.get(), box.smooth.get())
    assert now() == (LINE, "center", "4.5", False), now()
    assert box.center["width"] == 4.5, "畫面上的色帶也要是原本的寬度"
    app.undo()
    app.redo()
    assert now() == (LINE, "center", "4.5", False), now()
    key(app, "<Return>")
    assert app.doc["objects"][0]["centerline"]["width"] == 4.5 and not app.doc["objects"][0].get("smooth")
    box.width.set("3")
    box.smooth.set(True)
    box.order.set("pairs")


STEPS = dict(band=band, drawing=drawing, others=others, swapping=swapping)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, APPDATA=tmp):
        from studio import Studio

        app, errors = Studio(), []
        app.report_callback_exception = lambda *e: errors.append(e)
        try:
            app.update()
            for name in sys.argv[1:] or STEPS:
                STEPS[name](app)
                assert not errors, errors
        finally:
            app.busy, app.mode, app.draft = False, None, []
            app.saved = app.doc
            app.close()
    print("全部通過")
