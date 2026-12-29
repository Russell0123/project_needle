"""畫好的物件加點、刪點：形狀、方向線、起收針、最少點數、畫面操作與 Delete 順序。

從 repo 根目錄用 quiet.py 執行；--no-gui 可略過視窗。
"""

import json
import os
import random
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import nodes
from outline_check import LEAF, RING, WAVE, fill, satin
from rung_ux_check import click
from studio_core import blank, execute, render_preview, svg, validate
from studio_geometry import initial_rungs, pair_rungs, rails_for

BAR = satin([[x, y] for x in (10, 18) for y in (5, 15, 25, 35, 45)], False)


def line(kind="run", points=((5, 5), (10, 20), (30, 20), (40, 5))):
    return execute(blank(), "add", kind=kind, color="#223344", points=[list(p) for p in points])


def refused(call, *words):
    try:
        call()
    except ValueError as exc:
        assert all(w in str(exc) for w in words), str(exc)
        return
    raise AssertionError(f"應該擋下：{words}")


def simple_check():
    for kind in ("run", "bean"):
        doc = line(kind)
        old = json.dumps(doc)
        new = execute(doc, "insert", pos=1.25)["objects"][0]["points"]
        assert new == [[5, 5], [10, 20], [15, 20], [30, 20], [40, 5]] and json.dumps(doc) == old
        assert execute(doc, "remove", node=1)["objects"][0]["points"] == [[5, 5], [30, 20], [40, 5]]
        two = execute(execute(doc, "remove", node=3), "remove", node=0)
        refused(lambda: execute(two, "remove", node=0), "最少要留 2 點")
    curve = execute(line(points=[(5, 5), (10, 20), (30, 20)]), "smooth", enabled=True)
    assert execute(curve, "remove", node=1)["objects"][0]["smooth"] is False
    # 外框那種頭尾同一點的圈，刪掉接縫也仍是一圈
    ring = line(points=[(5, 5), (30, 5), (30, 30), (5, 30), (5, 5)])
    for node in (0, 4):
        assert execute(ring, "remove", node=node)["objects"][0]["points"] == [[30, 5], [30, 30], [5, 30], [30, 5]]
    refused(lambda: execute(execute(ring, "remove", node=0), "remove", node=1), "最少要留 3 點")
    refused(lambda: execute(line(), "insert", pos=1.01), "太近")
    refused(lambda: execute(line(), "insert", pos=3), "邊線")
    print("通過  平針、三次繡：加在線上、刪得掉、最少 2 點；頭尾相接的圈不會打開")


def fill_check():
    doc = execute(fill(), "commands", settings=dict(start=3, end=1, trim=True))
    obj = doc["objects"][0]
    pts, hole = obj["points"], obj["hole"]
    new = execute(doc, "insert", pos=0.5)["objects"][0]
    assert new["points"] == [pts[0], [25, 9], *pts[1:]] and new["hole"] == hole
    assert new["commands"] == dict(start=4, end=2, trim=True)
    last = execute(doc, "insert", pos=3.5)["objects"][0]  # 最後一點回第一點的那條邊
    assert last["points"] == pts + [[10, 22]] and last["commands"] == obj["commands"]
    refused(lambda: execute(doc, "remove", node=1), "洞")  # 少了這個角會切到孔洞
    plain = json.loads(json.dumps(doc))
    del plain["objects"][0]["hole"]
    gone = execute(plain, "remove", node=1)["objects"][0]
    assert gone["points"] == [pts[0], *pts[2:]] and gone["commands"] == dict(start=2, trim=True)
    refused(lambda: execute(execute(plain, "remove", node=1), "remove", node=0), "最少要留 3 點")
    more = execute(doc, "insert", pos=11.5, hole=True)["objects"][0]
    assert len(more["hole"]) == 13 and more["points"] == pts and more["commands"] == obj["commands"]
    small = doc
    for _ in range(9):
        small = execute(small, "remove", node=1 if len(small["objects"][0]["hole"]) % 2 else 0, hole=True)
    refused(lambda: execute(small, "remove", node=0, hole=True), "孔洞", "最少要留 3 點")
    closed = json.loads(json.dumps(plain))
    closed["objects"][0]["points"].append(pts[0])
    assert execute(closed, "remove", node=4)["objects"][0]["points"] == [*pts[1:], pts[1]], "已封口的仍要封口"
    print("通過  填針外圈與孔洞：每條邊都能加，最少 3 點，起收針跟著走")


def ring_check():
    """「哪一圈」要能指向第幾個洞，單洞和多洞同一套。"""
    a, b = [[10, 10], [16, 10], [16, 16], [10, 16]], [[30, 30], [36, 30], [36, 36], [30, 36]]
    obj = dict(kind="fill", points=[[5, 5], [45, 5], [45, 45], [5, 45]], holes=[a, b])
    assert [nodes.split(obj, n) for n in (3, 4, 11)] == [(0, 3), (1, 0), (2, 3)]
    assert all(nodes.join(obj, *nodes.split(obj, n)) == n for n in range(12))
    assert nodes.label(obj, 9) == "孔洞 2 第 2 點" and nodes.locate(obj, [33, 30.1])[1:] == (2, 0.5, 0)
    nodes.insert(obj, 0.5, 2)
    assert obj["holes"] == [a, [b[0], [33, 30], *b[1:]]] and len(obj["points"]) == 4
    nodes.remove(obj, 0, 1)
    assert obj["holes"][0] == a[1:] and len(obj["holes"][1]) == 5 and "hole" not in obj
    print("通過  加刪點可以指定第幾個洞")


def satin_check():
    doc = execute(BAR, "rungs", lines=[[[9, y], [19, y+1]] for y in (10, 22, 40)])
    doc = execute(doc, "commands", settings=dict(start=2, end=8))
    obj = doc["objects"][0]
    new = execute(doc, "insert", pos=2.5)["objects"][0]
    assert new["points"] == [[x, y] for x in (10, 18) for y in (5, 15, 25, 30, 35, 45)]
    assert new["commands"] == dict(start=2, end=10) and new["rungs"] == obj["rungs"]
    gone = execute(doc, "remove", node=2)["objects"][0]
    assert len(gone["points"]) == 8 and gone["commands"] == dict(end=6) and gone["rungs"] == obj["rungs"]
    assert execute(doc, "remove", node=7)["objects"][0]["points"] == gone["points"], "點右側也是刪同一對"
    head = execute(doc, "remove", node=0)["objects"][0]  # 5–15 那段沒了
    assert head["rungs"] == obj["rungs"][1:] and head["commands"] == dict(start=1, end=6)
    # 彎的帶子：刪掉中間一對，形狀變了，方向線要仍跨在兩側上
    wave = execute(WAVE, "rungs", lines=pair_rungs(WAVE["objects"][0]))
    less = execute(wave, "remove", node=2)["objects"][0]
    assert len(less["rungs"]) == 5 and less["rungs"] != wave["objects"][0]["rungs"]
    refused(lambda: execute(execute(satin([[10, 5], [10, 40], [18, 5], [18, 40]], False), "remove", node=0), "smooth"), "最少要留 2 對")
    ring = execute(RING, "commands", settings=dict(start=0, end=15))
    cut = execute(ring, "remove", node=12)["objects"][0]  # 接縫那一對
    rows = nodes.tracks(cut)
    assert all(r[0] == r[-1] and len(r) == 12 for r in rows) and cut["commands"] == dict(end=13), cut["commands"]
    band = execute(blank(), "add", kind="satin", color="#223344", smooth=True,
                   centerline=dict(points=[[10, 8], [20, 14], [28, 34], [40, 40]], width=4))
    for op in (dict(op="insert", pos=14.5), dict(op="remove", node=3)):
        assert "centerline" in band["objects"][0] and "centerline" not in execute(band, **op)["objects"][0]
    print("通過  平包針：左右一對一起加刪，方向線與起收針落在正確位置，中心線變回一般平包針")


def random_check():
    """隨機加刪；能做的一定合法，起收針的座標不能跑掉，不行的要說原因。"""
    rng, done = random.Random(4), 0
    for src in (LEAF, WAVE, RING, BAR, fill(), line()):
        for turn in range(40):
            doc, obj = src, src["objects"][0]
            if obj["kind"] == "satin":
                doc = execute(doc, "rungs", lines=pair_rungs(obj) if turn % 2 and src is not LEAF else initial_rungs(obj))
            if obj["kind"] in ("satin", "fill"):
                n = len(obj["points"])
                doc = execute(doc, "commands", settings=dict(start=turn % n, end=(turn*3+1) % n))
            for _ in range(6):
                was = doc["objects"][0]
                hole = bool(was.get("hole")) and rng.random() < .4
                n = len(nodes.tracks(was, hole)[0])
                add = rng.random() < .5
                try:
                    new = (execute(doc, "insert", pos=rng.random()*(n-1), hole=hole) if add
                           else execute(doc, "remove", node=rng.randrange(n), hole=hole))
                except ValueError as exc:
                    assert len(str(exc)) > 5
                    continue
                now, done = new["objects"][0], done+1
                for key in ("start", "end"):
                    a, b = was.get("commands", {}).get(key), now.get("commands", {}).get(key)
                    assert b is None or was["points"][a] == now["points"][b], key
                    assert not add or (a is None) == (b is None)
                assert not add or len(now.get("rungs", [])) == len(was.get("rungs", []))
                doc = validate(json.loads(json.dumps(new)))
    assert done > 900, done
    print(f"通過  隨機加刪 {done} 次，每次都是合法物件，起收針不跑掉")


def real_check():
    """加在直線上的點不改形狀，針路也不該變。"""
    def dst(doc):
        with tempfile.TemporaryDirectory() as tmp:
            render_preview(doc, Path(tmp) / "out")
            return (Path(tmp) / "out/design.dst").read_bytes()

    doc = execute(BAR, "rungs", lines=[[[9, 15], [19, 18]], [[9, 30], [19, 33]]])
    assert dst(doc) == dst(execute(doc, "insert", pos=1.5))
    less = execute(WAVE, "remove", node=2)
    assert dst(less) != dst(WAVE) and svg(less) != svg(WAVE)
    print("通過  真的匯出：直線上多一點，DST 逐位元組相同")


def window_check():
    from studio import Studio

    app, errors = Studio(), []
    app.report_callback_exception = lambda *e: errors.append(e)

    def show(doc):
        app.update_doc(doc, 0)
        app.update()

    def obj():
        return app.doc["objects"][0]

    def key():
        app.c.focus_force()
        app.update()
        app.c.event_generate("<Delete>")
        app.update()

    def lit():
        return [k for k in range(len(obj()["points"]) + len(obj().get("hole", [])))
                if app.c.itemcget(f"node{k}", "fill") == "#ff7a00"]

    try:
        app.geometry("%dx%d" % app.minsize())
        app.use("節點")
        app.update()
        assert app.buttons["加點"]["state"] == app.buttons["刪點"]["state"] == "disabled"
        two = execute(execute(BAR, "rungs", lines=[[[9, 10], [19, 10]], [[9, 30], [19, 30]]]),
                      "add", kind="run", color="#010203", points=[[30, 5], [30, 20], [40, 40]])
        two = execute(two, "commands", settings=dict(start=1))
        show(two)
        # 點、方向線、整件：Delete 依序來，而且不連刪
        click(app, 10, 15)
        assert app.doc == two and app.node == 1 and lit() == [1, 6] and "左 2／右 2" in app.status["text"]
        assert app.buttons["刪點"]["state"] == "normal"
        key()
        assert len(obj()["points"]) == 8 and len(obj()["rungs"]) == 2 and not lit()
        assert "已刪左 2／右 2" in app.status["text"] and "起針原本在這裡，已回到自動" in app.status["text"]
        key()
        key()
        assert len(app.doc["objects"]) == 2 and len(obj()["points"]) == 8, "連按不能刪到別的"
        app.undo()
        assert app.doc == two and app.node is None
        click(app, 10, 25)
        click(app, 14, 30)
        assert app.node is None and app.rung == 1 and not lit(), "點、線只選一種"
        click(app, 10, 25)
        assert app.rung is None and app.node == 2
        click(app, 10, 5)
        app.buttons["刪點"].invoke()
        assert "1 條方向線也移除了" in app.status["text"], app.status["text"]
        app.undo()
        # 看針路時按 Delete、復原後再按 Delete，都不能刪到整件
        with patch("studio.render_preview", return_value=([("#223344", [(-1, 0), (1, 0)])], (25, 25))):
            for spot, name in (((14, 30), "rung"), ((10, 25), "node")):
                click(app, *spot)
                assert getattr(app, name) is not None
                app.buttons["重算預覽"].invoke()
                while app.busy:
                    app.update()
                assert app.parts
                key()
                assert app.doc == two and app.parts and "看針路時不能刪" in app.status["text"]
                app.reset()
                key()
                assert app.doc == two and "請先點那件物件" in app.status["text"]
                click(app, 14, 20)
        click(app, 14, 30)
        key()
        app.undo()
        assert app.doc == two
        key()
        assert app.doc == two and "已刪" not in app.status["text"], app.status["text"]
        click(app, 14, 20)
        assert app.node is None and app.rung is None
        key()
        assert len(app.doc["objects"]) == 1
        # 只點一下不能讓點移動
        odd = line(points=[(5.04, 5.03), (10, 20), (30, 20)])
        show(odd)
        click(app, 5.04, 5.03, 1, 1)
        assert app.doc == odd and app.node == 0
        click(app, 30, 20, 0, 20)
        assert obj()["points"][2][1] > 20.5 and app.node == 2 and lit() == [2]
        # 加點：點邊線、直接拖、點錯地方會說
        show(line())
        app.buttons["加點"].invoke()
        assert app.adding and str(app.c["cursor"]) == "crosshair"
        click(app, 45, 45)
        assert app.doc == line() and "邊線上" in app.status["text"]
        click(app, 20, 20.2)
        assert obj()["points"][2][1] == 20 and len(obj()["points"]) == 5 and lit() == [2] and "第 3 點" in app.status["text"]
        click(app, 35, 12.5, 0, 25)
        assert len(obj()["points"]) == 6 and obj()["points"][4][1] > 13.2, "加完按著就能拖"
        app.reset()
        assert not app.adding and str(app.c["cursor"]) == "arrow"
        show(fill())
        app.buttons["加點"].invoke()
        x, y = [(a+b)/2 for a, b in zip(*obj()["hole"][:2])]
        click(app, x, y)
        assert len(obj()["hole"]) == 13 and "孔洞第 2 點" in app.status["text"]
        app.buttons["加點"].invoke()
        assert not app.adding
        key()
        assert obj() == fill()["objects"][0]
        show(WAVE)
        app.buttons["加點"].invoke()
        a, b = rails_for(obj())
        click(app, *b[36])
        assert len(obj()["points"]) == 12 and "一對點" in app.status["text"] and "最多移動" in app.status["text"]
        app.add_points(False)
        # 方向線正好壓在白點上：點白點選點，點線的中段選線，加點後只亮新的點
        pairs = execute(WAVE, "rungs", lines=pair_rungs(WAVE["objects"][0]))
        show(pairs)
        click(app, *obj()["points"][2])
        assert app.node == 2 and app.rung is None and lit() == [2, 7]
        click(app, 18.25, 27)
        assert app.rung == 2 and app.node is None
        app.buttons["加點"].invoke()
        click(app, *b[60])
        assert app.rung is None and app.node == 9 and lit() == [3, 9], (app.node, app.rung)
        app.undo()
        app.buttons["加點"].invoke() if not app.adding else None
        click(app, *b[60], 0, 12)
        moved = obj()["points"]
        assert abs(moved[3][1] - a[60][1]) < 0.1 and moved[9][1] - b[60][1] > 0.4, "拖的是點下去那一側"
        app.add_points(False)
        band = execute(blank(), "add", kind="satin", color="#223344",
                       centerline=dict(points=[[10, 25], [40, 25]], width=4))
        show(band)
        click(app, *obj()["points"][0])
        key()
        if len(obj()["points"]) == len(band["objects"][0]["points"]):
            assert "最少" in app.status["text"] and len(app.doc["objects"]) == 1
        app.buttons["加點"].invoke()
        click(app, 25, 23)
        assert "centerline" not in obj() and "已變回一般平包針" in app.status["text"], app.status["text"]
        with patch.object(app, "calculate", side_effect=ValueError("不用真的算")):
            app.buttons["重算預覽"].invoke()
            assert not app.adding, "看針路時不能還在加點"
            while app.busy:
                app.update()
        # 少到不能再少：說明原因，也不能改成刪整件
        show(line(points=[(5, 5), (30, 20)]))
        click(app, 5, 5)
        key()
        assert len(app.doc["objects"]) == 1 and "最少要留 2 點" in app.status["text"]
        assert not errors, errors
    finally:
        app.saved = app.doc
        app.close()
    print("通過  畫面：選中的點變橘色，加點可直接拖，Delete 先點、再線、最後整件")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    simple_check()
    fill_check()
    ring_check()
    satin_check()
    random_check()
    if "--no-gui" not in sys.argv:
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, APPDATA=tmp):
            window_check()
    real_check()
    print("全部通過")
