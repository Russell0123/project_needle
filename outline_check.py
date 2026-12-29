"""產生外框：圈數與順序、貼合程度、真的匯出量落針、畫面操作。

從 repo 根目錄用 quiet.py 執行；--no-gui 可略過視窗。
"""

import json
import math
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import outline
from sample_pack import package
from studio_core import blank, execute, render_preview, svg, validate
from studio_geometry import area2, rails_for, sample


def circle(r, last=True):
    pts = [[round(25 + r*math.cos(math.pi*k/6), 1), round(25 + r*math.sin(math.pi*k/6), 1)] for k in range(12)]
    return pts + pts[:1] if last is True else pts + last


def satin(points, smooth=True, **params):
    doc = execute(blank(), "add", kind="satin", color="#223344", points=points, params=params)
    return execute(doc, "smooth", enabled=smooth)


def fill():
    doc = execute(blank(), "add", kind="fill", color="#223344", points=[[8, 8], [42, 10], [38, 40], [12, 36]])
    return execute(doc, "hole", points=circle(6, []))


def square(turn):
    """方洞，第一點輪流是四個角。"""
    doc = execute(blank(), "add", kind="fill", color="#223344", points=[[5, 5], [45, 5], [45, 45], [5, 45]])
    corners = [[18, 18], [32, 18], [32, 32], [18, 32]]
    return execute(doc, "hole", points=corners[turn:] + corners[:turn])


LEAF = satin([[25, 5], [17, 18], [18, 32], [25, 45], [25.4, 5], [33, 18], [32, 32], [25.4, 45]], split_mm=7)
WAVE = satin([[10, 8], [20, 14], [20, 26], [30, 34], [40, 34], [8, 11], [16.5, 16], [16.5, 28], [29, 38], [40, 38]])
RING = satin(circle(14) + circle(10))
NEAR = satin(circle(14, [[39, 24.8]]) + circle(10, [[35, 24.8]]))  # 手點的圓，頭尾差 0.2 mm


def to_line(p, line):
    best = math.inf
    for (x, y), (u, v) in zip(line, line[1:]):
        dx, dy = u-x, v-y
        size = dx*dx + dy*dy
        t = min(1, max(0, ((p[0]-x)*dx + (p[1]-y)*dy) / size)) if size else 0
        best = min(best, math.hypot(p[0]-x-t*dx, p[1]-y-t*dy))
    return best


def fit(ring, edge):
    """兩條線互相離多遠，兩個方向都量。"""
    dense = [[a+(b-a)*k/20 for a, b in zip(p, q)] for p, q in zip(ring, ring[1:]) for k in range(20)]
    return max(max(to_line(p, edge) for p in dense), max(to_line(p, ring) for p in edge))


def refused(call, *words):
    try:
        call()
    except ValueError as exc:
        assert all(w in str(exc) for w in words), str(exc)
        return
    raise AssertionError(f"應該擋下：{words}")


def shape_check():
    for doc in (LEAF, WAVE):
        obj = doc["objects"][0]
        a, b = rails_for(obj)
        ring, = outline.rings(obj)
        assert ring[0] == ring[-1] == a[0]
        assert fit(ring, a + b[::-1] + a[:1]) < 0.03, "要貼合曲線，不能只連節點"
        # 左側 → 尾端 → 右側反向 → 頭端
        corners = [min(range(len(ring)-1), key=lambda k: math.dist(ring[k], p)) for p in (a[0], a[-1], b[-1], b[0])]
        assert corners[0] == 0 and corners == sorted(corners) and corners[2] == corners[1]+1 and corners[3] == len(ring)-2, corners
    for doc in (RING, NEAR):
        obj = doc["objects"][0]
        two = outline.rings(obj)
        assert len(two) == 2 and all(r[0] == r[-1] for r in two)
        for ring, edge in zip(two, rails_for(obj)):
            assert fit(ring, edge) < 0.12 and abs(area2(ring[:-1])) > 500
    for gap, count in ((0.45, 2), (0.6, 1)):  # 接縫 0.5 mm 以內才算接上
        obj = satin(circle(14, [[39, 25-gap]]) + circle(10, [[35, 25-gap]]))["objects"][0]
        assert [round(math.dist(r[0], r[-1]), 3) for r in rails_for(obj)] == [gap]*2
        assert len(outline.rings(obj)) == count, gap
    # 開口明顯的 C 形不是圓環，照一般帶子描一圈
    c = [circle(r, [])[:11] for r in (14, 10)]
    assert len(outline.rings(satin(c[0] + c[1])["objects"][0])) == 1
    obj = fill()["objects"][0]
    assert outline.rings(obj) == [obj["points"] + obj["points"][:1]]
    k = min(range(12), key=lambda i: math.dist(obj["hole"][i], obj["points"][0]))
    turned = obj["hole"][k:] + obj["hole"][:k]  # 孔邊從離外框起點最近的角開始
    assert outline.rings(obj, True) == [obj["points"] + obj["points"][:1], turned + turned[:1]]
    for turn in range(4):
        obj2 = square(turn)["objects"][0]
        assert outline.rings(obj2, True)[1] == [[18, 18], [32, 18], [32, 32], [18, 32], [18, 18]], turn
    # 最近的角若隔著洞，就改用看得到的角
    assert outline.near([[24, 22], [2, 20], [48, 20]], [24, 8])[0] == [2, 20]
    closed = dict(obj, points=obj["points"] + obj["points"][:1])
    assert outline.rings(closed) == outline.rings(obj), "已封口的填針不能多出重複點"
    straight = outline.rings(satin([[10, 10], [10, 40], [14, 10], [14, 40]], False)["objects"][0])
    assert straight == [[[10, 10], [10, 40], [14, 40], [14, 10], [10, 10]]]
    print("通過  帶子一圈、圓環兩圈、孔洞可選；離原輪廓不到 0.03 mm")


def edit_check():
    doc = execute(WAVE, "add", kind="run", color="#010203", points=[[1, 1], [5, 5]])
    old = json.dumps(doc)
    new = execute(doc, "outline", index=0, kind="bean", step=1.7, color="#C0392B")
    assert json.dumps(doc) == old and [o["kind"] for o in new["objects"]] == ["satin", "bean", "run"]
    assert new["objects"][0] == doc["objects"][0] and new["objects"][2] == doc["objects"][1]
    made = new["objects"][1]
    assert set(made) == {"kind", "color", "points", "params"} and made["params"]["step"] == 1.7
    assert validate(json.loads(json.dumps(new))) == new
    moved = execute(new, "node", index=0, node=0, point=[10.2, 8])
    assert moved["objects"][1] == made, "外框不跟原件連動"
    thread = dict(brand="A", code="12")
    src = execute(WAVE, "set", color="#223344", thread=thread)
    assert execute(src, "outline", kind="run", step=2, color="#223344")["objects"][1]["thread"] == src["objects"][0]["thread"]
    assert "thread" not in execute(src, "outline", kind="run", step=2, color="#223345")["objects"][1]
    both = execute(RING, "outline", kind="run", step=2, color="#c0392b")["objects"]
    assert [o["kind"] for o in both] == ["satin", "run", "run"]
    refused(lambda: execute(doc, "outline", index=1, kind="run", step=2, color="#c0392b"), "平包針或填針")
    refused(lambda: execute(doc, "outline", kind="satin", step=2, color="#c0392b"), "平針或三次繡")
    refused(lambda: execute(doc, "outline", kind="run", step=9, color="#c0392b"), "0.2 和 8")
    assert svg(doc) == svg(json.loads(old))
    print("通過  排在原件後面、不連動、同色帶同一卷線、不合的會說原因")


def real_check():
    jobs = [(name, doc, kind) for name, doc in (("葉子", LEAF), ("S 形帶", WAVE), ("整圈 o", RING), ("含孔填針", fill()))
            for kind in outline.KINDS]

    def run(job):
        name, doc, kind = job
        doc = execute(doc, "outline", kind=kind, step=1.7, color="#c0392b", hole=True)
        with tempfile.TemporaryDirectory() as tmp:
            parts, center = render_preview(doc, Path(tmp) / "out")
        assert center
        return doc["objects"], [[(x+center[0], y+center[1]) for x, y in line]
                                for color, line in parts if color.upper() == "#C0392B"]

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(run, jobs))
    for (name, _, kind), (objects, lines) in zip(jobs, results):
        needles = [p for line in lines for p in line]
        src, made = objects[0], objects[1:]
        if src["kind"] == "satin":
            a, b = rails_for(src)
            edges = [a, b] if len(made) == 2 else [a + b[::-1] + a[:1]]
        else:
            edges = [sample(line, False) + line[:1] for line in (src["points"], src["hole"])]
        far = [min(to_line(p, e) for e in edges) for p in needles]
        # 頭尾幾針是固定針，會斜切過轉角；其餘才是沿邊走的針
        ends = [k for k, p in enumerate(needles) if any(math.dist(p, o["points"][0]) < 2 for o in made)]
        body = max(f for k, f in enumerate(far) if k not in ends)
        joints, cut = [], 0
        for o in made:
            mine = [p for p in needles if min(made, key=lambda x: to_line(p, x["points"])) is o]
            assert math.dist(mine[0], o["points"][0]) < 0.1
            joints.append(math.dist(mine[0], mine[-1]))
            cut = max(cut, max(to_line(v, mine) for v in o["points"]))  # 每個轉角與曲線點都要有線經過
        print(f"      {name}・{'平針' if kind == 'run' else '三次繡'}：{len(needles)} 針，沿邊落針離輪廓最遠 {body:.2f} mm，"
              f"含固定針 {max(far):.2f} mm，頭尾差 {max(joints):.2f} mm，"
              f"轉角處線離角尖 {cut:.2f} mm")
        assert body < 0.12 and max(far) < 0.3 and max(joints) < 0.1 and cut < 0.3, name
    print("通過  真的匯出 DST：外框落針貼著原件邊緣，頭尾接上")


def pack_check():
    """方洞四種起點，外框換色後都打得了包。"""
    def run(turn):
        doc = execute(square(turn), "outline", kind="run", step=1.7, color="#c0392b", hole=True)
        with tempfile.TemporaryDirectory() as tmp:
            render_preview(doc, Path(tmp) / "out")
            package(doc, Path(tmp) / "out", Path(tmp) / "a.zip")
            return (Path(tmp) / "a.zip").stat().st_size

    with ThreadPoolExecutor(2) as pool:
        assert all(pool.map(run, range(4)))
    print("通過  方洞不管從哪一角畫起，換色外框都能打包")


def window_check():
    from studio import Studio
    from windows_dpi_check import clipped_controls

    app, errors = Studio(), []
    app.report_callback_exception = lambda *e: errors.append(e)
    button = app.buttons["產生外框"]

    def show(doc):
        app.update_doc(doc, 0)
        app.history.clear()
        app.update()
        button.invoke()
        app.update()

    def checks():
        found, stack = [], [app.outline_window]
        while stack:
            w = stack.pop()
            stack += w.winfo_children()
            found += [w["text"]] if w.winfo_class() == "Checkbutton" else []
        return found

    try:
        app.geometry("%dx%d" % app.minsize())
        app.update()
        assert button["state"] == "disabled"
        show(WAVE)
        assert button["state"] == "normal" and app.outline_window.winfo_ismapped()
        assert not any("孔洞" in t for t in checks())
        assert not list(clipped_controls(app, app.winfo_screenwidth(), app.winfo_screenheight()))
        for bad, word in (("abc", "數字"), ("9", "針長 需介於 0.2 和 8"), ("nan", "針長")):
            app.outline_step.set(bad)
            app.outline_make.invoke()
            assert app.outline_window.winfo_exists() and word in app.outline_error["text"], app.outline_error["text"]
            assert app.doc == WAVE
        app.outline_step.set("2")
        app.outline_kind.set("bean")
        app.outline_make.invoke()
        app.update()
        assert not app.outline_window.winfo_exists()
        made = app.doc["objects"][1]
        assert app.index == 1 and made["kind"] == "bean" and made["params"]["step"] == 2
        assert made["color"].upper() != "#223344"
        assert "獨立物件" in app.status["text"] and "不會跟著變" in app.status["text"]
        assert button["state"] == "disabled", "外框本身不能再產生外框"
        app.undo()
        assert app.doc == WAVE and app.index == 0
        show(fill())
        assert any("孔洞" in t for t in checks())
        hint = app.outline_hint
        assert not hint.winfo_ismapped()
        same = [w for w in hint.master.winfo_children() for w in w.winfo_children()
                if w.winfo_class() == "Checkbutton" and "同色" in w["text"]][0]
        same.invoke()
        app.update()
        assert app.outline_same.get() and hint.winfo_ismapped() and "建議換色" in hint["text"]
        same.invoke()
        app.update()
        assert not hint.winfo_ismapped()
        same.invoke()
        app.outline_hole.set(False)
        app.outline_make.invoke()
        assert [o["color"] for o in app.doc["objects"]] == ["#223344"]*2
        show(fill())
        app.outline_make.invoke()
        assert len(app.doc["objects"]) == 3
        app.undo()
        assert app.doc == fill(), "兩圈也只要復原一次"
        show(RING)
        app.outline_window.event_generate("<Escape>")
        app.update()
        assert app.doc == RING and not app.outline_window.winfo_exists()
        assert not errors, errors
    finally:
        app.saved = app.doc
        app.close()
    print("通過  畫面：填錯會說、可同色、孔洞才問、一次復原")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    shape_check()
    edit_check()
    real_check()
    pack_check()
    if "--no-gui" not in sys.argv:
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, APPDATA=tmp):
            window_check()
    print("全部通過")
