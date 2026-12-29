"""Delete、選單、按鈕：預覽中／編輯中 × 選中點、方向線、洞、整件、沒選，各連按兩次。"""
import os
import sys
import tempfile
from unittest.mock import patch

from hole_tool_check import SPOTS, marked, orange, start
from layout_check import scaled_app
from pen_tool_check import key, tap
from studio_core import execute
from studio_geometry import holes

BAND = [[30, 5], [30, 30], [40, 5], [40, 30]]
WAYS = ("Delete 鍵", "編輯選單", "刪除", "刪點", "刪除洞", "刪除此條")
PICKS = ("點", "洞上的點", "洞", "方向線", "整件", "沒選")
KEYS = dict(刪除洞="移除孔洞")


def setup(app, pick):
    """第 1 件是三個洞的色塊，第 2 件是有兩條方向線的平包針。"""
    start(app, SPOTS)
    doc = execute(app.doc, "insert", pos=0.5)  # 外圈多一點，刪了洞也不會露出來
    doc = execute(doc, "add", kind="satin", points=BAND, color="#aa3344")
    doc = execute(doc, "rungs", index=1, lines=[[[29, 12], [41, 12]], [[29, 22], [41, 22]]])
    app.update_doc(doc, 1 if pick == "方向線" else 0)
    app.use("選取")
    app.use("節點")
    app.update()
    tap(app, [48.5, 1])  # 先點空白，免得連續兩輪點同一處被當成點兩下
    if pick == "點":
        tap(app, [25, 2])
    elif pick == "洞上的點":
        tap(app, [20, 20])
    elif pick == "洞":
        tap(app, [23, 23])
    elif pick == "方向線":
        app.pick_rung(1)
    elif pick == "整件":
        app.select_layer_object(0)
    else:
        app.update_doc(dict(app.doc, objects=[]), 0)
    app.update()


def preview(app):
    """等於重算完成：畫面換成針路，選取留著。"""
    app.parts = [("#223344", [(-1, 0), (1, 0), (2, 0)])]
    app.draw()
    app.update()


def act(app, way):
    if way == "Delete 鍵":
        key(app, "<Delete>")
    elif way == "編輯選單":
        menu, i = app.menus.places["刪除"]
        if menu.entrycget(i, "state") == "disabled":
            return app.tell(app.why("刪除"))
        menu.invoke(i)
    else:
        name = KEYS.get(way, way)
        if name in app.buttons and app.buttons[name].winfo_exists():
            app.press_button(name)
        else:
            app.tell("沒有這顆按鈕")
    app.update()


def state(app):
    """整件數、第 1 件外圈點數、各洞點數、方向線數。"""
    o = app.doc["objects"]
    if not o:
        return 0, 0, (), 0
    lines = sum(len(x.get("rungs", [])) for x in o)
    if o[0]["kind"] != "fill":
        return len(o), 0, (), lines
    return len(o), len(o[0]["points"]), tuple(len(r) for r in holes(o[0])), lines


FULL = 2, 5, (4, 4, 4), 2
POINT, SPOT = (2, 4, (4, 4, 4), 2), (2, 5, (4, 3, 4), 2)
HOLE, LINE, WHOLE = (2, 5, (4, 4), 2), (2, 5, (4, 4, 4), 1), (1, 0, (), 2)
# 編輯中：（選中什麼, 怎麼刪）→ 按第一次後、按第二次後。沒列的就是都不能動
EDIT = {("點", "刪點"): (POINT, POINT), ("洞上的點", "刪點"): (SPOT, SPOT),
        ("洞上的點", "刪除洞"): (HOLE, HOLE), ("洞", "刪除洞"): (HOLE, HOLE)}
for way in WAYS[:2]:
    EDIT |= {("點", way): (POINT, POINT), ("洞上的點", way): (SPOT, SPOT), ("洞", way): (HOLE, HOLE),
             ("方向線", way): (LINE, LINE)}
    EDIT["整件", way] = WHOLE, (0, 0, (), 0)  # 選的本來就是整件，刪掉後選到下一件
for pick in ("點", "洞上的點", "洞", "整件"):  # 清單下面的「刪除」一律是整件
    EDIT[pick, "刪除"] = WHOLE, (0, 0, (), 0)
EDIT["方向線", "刪除"] = (1, 5, (4, 4, 4), 0), (0, 0, (), 0)


def every(app, *views):
    count = 0
    for shown in views:
        for pick in PICKS:
            for way in WAYS:
                if way == "刪除此條" and pick != "方向線":
                    continue
                setup(app, pick)
                begin = state(app)
                assert begin == (FULL if pick != "沒選" else (0, 0, (), 0)), (pick, begin)
                if shown:
                    preview(app)
                want = (begin, begin) if shown else EDIT.get((pick, way), (begin, begin))
                if (pick, way) == ("方向線", "刪除此條") and not shown:
                    want = LINE, (2, 5, (4, 4, 4), 0)  # 按鈕照編號刪，下一條遞補
                for n in (0, 1):
                    before = state(app)
                    app.status.config(text="")
                    act(app, way)
                    where = "預覽中" if shown else "編輯中", pick, way, f"第 {n+1} 次"
                    assert state(app) == want[n], (where, state(app), want[n], app.status["text"], app.node, app.editing)
                    assert app.status["text"], (where, "沒刪也要說原因")
                    if shown and pick != "沒選":
                        assert before == begin and app.parts and "看針路時不能刪除" in app.status["text"], (
                            where, app.status["text"])
                    count += 1
    print("通過 ", count, "種")


def after(app):
    """容易漏的幾條路。"""
    # 重算後按 Esc 回來，再按 Delete，最多刪到原本選的洞
    setup(app, "洞")
    preview(app)
    app.reset()
    key(app, "<Delete>")
    assert state(app)[0] == 2 and len(holes(app.doc["objects"][0])) >= 2
    key(app, "<Delete>")
    assert state(app)[0] == 2
    # 選中的東西因復原消失，Delete 不能改刪整件
    setup(app, "洞")
    key(app, "<Delete>")
    app.undo()
    key(app, "<Delete>")
    assert state(app) == FULL
    start(app, SPOTS[:1])
    app.change("add_hole", points=SPOTS[1])
    app.buttons["洞 2"].invoke()
    app.undo()
    key(app, "<Delete>")
    assert len(app.doc["objects"]) == 1 and holes(app.doc["objects"][0]) == SPOTS[:1], "選中的洞被復原掉了"
    # 換到選取再回節點、上移、下移：選中的東西不見了，先擋一次
    def back(app):
        app.use("選取")
        app.use("節點")

    for pick in ("點", "洞上的點", "洞", "方向線"):
        moves = {"選取再回節點": back, "Esc 再移動": lambda app: (app.reset(), move(app))}
        move = lambda app, name="上移" if pick == "方向線" else "下移": app.press_button(name)
        moves["移動"] = move
        for name, go in moves.items():
            setup(app, pick)
            go(app)
            key(app, "<Delete>")
            assert len(app.doc["objects"]) == 2 and "要刪整件" in app.status["text"], (pick, name, app.status["text"])
    # 停在選取工具、點空白、連按很多次，都還是擋著；重新點物件或清單才放行，並說刪了哪一件
    def click(app):
        tap(app, [16, 16])

    def row(app):
        x, y, w, h = app.rows.bbox("0")
        app.rows.event_generate("<ButtonPress-1>", x=x + w // 2, y=y + h // 2)
        app.rows.event_generate("<ButtonRelease-1>", x=x + w // 2, y=y + h // 2)
        app.update()

    for again in (click, row):
        for tool in ("選取", "節點"):
            setup(app, "點")
            app.use("選取")
            app.use(tool)
            for n in range(3):
                key(app, "<Delete>")
            tap(app, [48.5, 1])
            key(app, "<Delete>")
            assert state(app) == FULL and "請先點那件物件" in app.status["text"], (tool, app.status["text"])
            again(app)
            key(app, "<Delete>")
            assert len(app.doc["objects"]) == 1 and app.status["text"] == "已刪物件 1，Ctrl+Z 可回來。", (
                again.__name__, tool, app.status["text"])
    # 刪了洞上一點後，改點那個洞，Delete 就刪洞
    setup(app, "洞上的點")
    key(app, "<Delete>")
    tap(app, [23, 23])
    key(app, "<Delete>")
    assert state(app) == HOLE, state(app)
    setup(app, "整件")
    key(app, "<Delete>")
    assert len(app.doc["objects"]) == 1 and app.status["text"] == "已刪物件 1，Ctrl+Z 可回來。", app.status["text"]
    # 只有一個洞，用按鈕刪掉後再按 Delete
    start(app, SPOTS[:1])
    app.select_layer_object(0)
    app.press_button("移除孔洞")
    assert not holes(app.doc["objects"][0])
    key(app, "<Delete>")
    assert len(app.doc["objects"]) == 1
    # 沒選洞時按鈕是灰的，原因也對
    setup(app, "整件")
    assert app.buttons["移除孔洞"]["state"] == "disabled" and app.why("移除孔洞") == "先點一個洞"
    # 在洞 2 加點後，選中的就是洞 2
    setup(app, "整件")
    app.use("節點")
    app.buttons["洞 1"].invoke()
    app.buttons["加點"].invoke()
    tap(app, [23, 20])
    app.buttons["加點"].invoke()
    assert state(app)[2] == (4, 5, 4) and marked(app) == orange(app) == [2]
    app.buttons["移除孔洞"].invoke()
    assert holes(app.doc["objects"][0]) == [SPOTS[0], SPOTS[2]], "要刪剛加點的那個洞"
    # 在外圈加點：不再選洞
    setup(app, "洞")
    app.buttons["加點"].invoke()
    tap(app, [15, 2])
    assert state(app)[1] == 6 and not orange(app)
    app.buttons["加點"].invoke()
    # 平移和鋼筆看不到選取的點，不能偷偷刪
    for tool in ("平移", "鋼筆"):
        for pick in ("點", "洞上的點", "洞"):
            setup(app, pick)
            app.use(tool)
            key(app, "<Delete>")
            assert state(app) == FULL and app.status["text"], (tool, pick)
            app.panning, app.draft = False, []
            app.reset()
    # 預覽中「移除全部」也不能刪
    setup(app, "方向線")
    preview(app)
    app.buttons["移除全部"].invoke()
    assert state(app) == FULL and "看針路時不能刪除" in app.status["text"]
    # 畫圖中
    setup(app, "洞")
    app.start("pen")
    tap(app, [45, 45])
    key(app, "<Delete>")
    assert state(app) == FULL and app.draft and app.status["text"] == "先完成或取消目前畫的"
    print("通過  復原、加點、平移、鋼筆、畫圖中")


STEPS = dict(edit=lambda app: every(app, False), view=lambda app: every(app, True), after=after)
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
        finally:
            app.mode, app.draft = None, []
            app.saved = app.doc
            app.close()
