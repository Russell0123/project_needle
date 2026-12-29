"""畫中心線變平包針：兩側計算、急彎與交叉、存檔、真的匯出量寬度、畫面操作。

從 repo 根目錄執行。會開視窗，請用 quiet.py 包起來；--no-gui 可略過視窗。
"""

import json
import math
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import centerline
from studio_core import blank, execute, render_preview, svg, validate
from studio_geometry import initial_rungs, rails_for

LINE = [[8, 25], [42, 25]]
CURVE = [[10, 8], [20, 14], [22, 24], [28, 34], [40, 40]]
BEND = [[10, 10], [30, 10], [34, 14], [30, 18], [10, 18]]
LOOP = [[10, 10], [40, 40], [40, 10], [10, 40]]


def make(points, width, smooth=True, **params):
    return execute(blank(), "add", kind="satin", color="#223344", params=params, smooth=smooth,
                   centerline=dict(points=points, width=width))


def to_line(p, line):
    best = math.inf
    for (x, y), (u, v) in zip(line, line[1:]):
        dx, dy = u-x, v-y
        t = min(1, max(0, ((p[0]-x)*dx + (p[1]-y)*dy) / (dx*dx + dy*dy)))
        best = min(best, math.hypot(p[0]-x-t*dx, p[1]-y-t*dy))
    return best


def refused(call, *words):
    try:
        call()
    except ValueError as exc:
        assert all(w in str(exc) for w in words), str(exc)
        return str(exc)
    raise AssertionError(f"應該擋下：{words}")


def shape_check():
    for name, pts, width, smooth in (("直線", LINE, 4, False), ("S 形", CURVE, 4, True), ("急彎", BEND, 3, True)):
        obj = make(pts, width, smooth)["objects"][0]
        dense = centerline.dense(pts, smooth)[0]
        off = [2*to_line(p, dense) - width for side in rails_for(obj) for p in side]
        assert max(map(abs, off)) < 0.06, (name, min(off), max(off))
        assert obj["centerline"] == dict(points=pts, width=width, left=0.5)
    corner = make([[10, 10], [30, 10], [30, 40]], 4, False)["objects"][0]["points"]
    assert corner[1] in ([32, 8], [28, 12]) and corner[4] in ([32, 8], [28, 12]), "折線轉角兩邊直段都要是 4 mm"
    for pts, first in ((LINE, [8, 23]), (LINE[::-1], [42, 23]), ([[25, 5], [25, 45]], [23, 5]), ([[25, 45], [25, 5]], [23, 45])):
        assert make(pts, 4, False)["objects"][0]["points"][0] == first, "左 1 要在畫面左邊或上面"
    print("通過  直線、S 形、急彎的兩側離中心線都是一半寬度，左右和畫面一致")


def refuse_check():
    text = refused(lambda: make(BEND, 7), "第 2 段彎太急，內側會打結", "寬度請降到 4.7 mm 以下")
    limit = 4.7
    make(BEND, limit)
    refused(lambda: make(BEND, limit + 0.1), "打結")
    hook = [[10, 10], [40, 10], [40, 30], [20, 30], [20, 14]]
    refused(lambda: make(hook, 9, False), "第 1、4 段靠太近，會疊在一起", "寬度請降到 7.9 mm")
    make(hook, 7.9, False, split_mm=7)
    refused(lambda: make(LOOP, 3), "第 1 段和第 3 段交叉", "還不能繞圈")
    refused(lambda: make([[10, 10], [40, 10], [25, 40], [10, 10]], 3), "起點和終點接在一起")
    refused(lambda: make([[10, 10], [40, 10], [12, 14]], 3, False), "轉角太尖")
    refused(lambda: make([[1, 10], [40, 10]], 25, False), "0.5 和 20")
    refused(lambda: make([[10, 1.5], [40, 1.5]], 4, False), "超出畫布", "3 mm")
    refused(lambda: make(LINE, 12, False), "開啟長針分割即可")
    make(LINE, 12, False, split_mm=7)
    for bad in (dict(points=LINE, width=4, left=0.2), dict(points=LINE[:1], width=4, left=0.5), dict(points=LINE, width="4", left=0.5)):
        refused(lambda: execute(blank(), "add", kind="satin", color="#223344", centerline=bad))
    print("通過  急彎說出第幾段和可行寬度（" + text + "）；交叉、封閉、尖角、超界都擋下")


def edit_check():
    doc = make(CURVE, 4)
    doc = execute(doc, "rungs", lines=initial_rungs(doc["objects"][0]))
    doc = execute(doc, "commands", settings=dict(start=3, end=30))
    old = json.dumps(doc)
    wide = execute(doc, "set", width=8, params={})
    a, b = doc["objects"][0], wide["objects"][0]
    assert json.dumps(doc) == old and b["points"] == make(CURVE, 8)["objects"][0]["points"]
    assert b["commands"] == a["commands"] and len(b["rungs"]) == 3 and b["centerline"]["width"] == 8
    back = execute(wide, "set", width=4, params={})["objects"][0]
    assert back["points"] == a["points"]
    assert all(abs(x-y) < 1e-3 for p, q in zip(back["rungs"], a["rungs"]) for u, v in zip(p, q) for x, y in zip(u, v))
    refused(lambda: execute(doc, "set", width=19, params={}), "寬度")
    flat = execute(doc, "smooth", enabled=False)["objects"][0]
    assert flat["centerline"] == a["centerline"] and len(flat["points"]) == 10 and flat["commands"] == {"start": 0, "end": 6}, flat["commands"]
    # 動過任何一點就是一般平包針；沒動的存檔重開還在
    assert validate(json.loads(json.dumps(doc))) == doc
    moved = execute(doc, "node", node=4, point=[a["points"][4][0]+0.2, a["points"][4][1]])["objects"][0]
    assert "centerline" not in moved and moved["smooth"] and len(moved["points"]) == len(a["points"])
    refused(lambda: execute(dict(doc, objects=[moved]), "set", width=5, params={}), "中心線")
    plain = json.loads(old)
    del plain["objects"][0]["centerline"]
    assert svg(plain) == svg(doc), "匯出只看兩側，多一欄不能改 SVG"
    print("通過  改寬度整條一起變、方向線和起收針跟著；動一點就變回一般平包針")


def real_check():
    full = dict(center=True, edge_base=True, zig_base=True)
    jobs = {"直線 4": (LINE, 4, False, {}), "S 形 4": (CURVE, 4, True, {}), "急彎 3": (BEND, 3, True, {}),
            "S 形 4 加底針": (CURVE, 4, True, full), "直線 14 分割": (LINE, 14, False, dict(split_mm=7))}

    def run(job):
        pts, width, smooth, params = job
        doc = make(pts, width, smooth, **params)
        if params.get("center"):
            doc = execute(doc, "rungs", lines=initial_rungs(doc["objects"][0]))
            doc = execute(doc, "commands", settings=dict(start=2, end=40))
        with tempfile.TemporaryDirectory() as tmp:
            parts, center = render_preview(doc, Path(tmp) / "out")
        needles = [(x+center[0], y+center[1]) for _, line in parts for x, y in line]
        return doc["objects"][0], needles

    with ThreadPoolExecutor(5) as pool:
        got = dict(zip(jobs, pool.map(run, jobs.values())))
    for name, (obj, needles) in got.items():
        pts, width, smooth, params = jobs[name]
        line = centerline.dense(pts, smooth)[0]
        far = [2*to_line(p, line) for p in needles]
        edge = [w for w in far if w > width*0.93] if width < 5 else [w for w in far if w > width-0.5]
        mean = sum(edge) / len(edge)
        print(f"      {name}：設定 {width} mm，{len(edge)} 個邊緣落針量到平均 {mean:.2f}、{min(edge):.2f}–{max(edge):.2f} mm")
        assert abs(mean-width) < 0.1 and max(far) < width+0.2 and len(edge) > len(needles)*(.3 if params else .8), name
        if "start" in obj.get("commands", {}):
            for p, key in ((needles[0], "start"), (needles[-1], "end")):
                assert math.dist(p, obj["points"][obj["commands"][key]]) < 0.15
    print("通過  真的匯出 DST：實際寬度和設定平均差不到 0.1 mm，底針、方向線、起收針、分割都能用")


def window_check(root):
    from studio import Studio

    app, errors = Studio(), []
    app.report_callback_exception = lambda *e: errors.append(e)
    panel = app.satin_input

    def click(p):
        x, y = app.screen(*p)
        app.press(SimpleNamespace(x=x, y=y))
        app.update()

    def drag(p, dx):
        x, y = app.screen(*p)
        app.c.event_generate("<Motion>", x=x, y=y)
        app.update()
        app.press(SimpleNamespace(x=x, y=y))
        app.release(SimpleNamespace(x=x+dx, y=y))
        app.update()

    try:
        app.update()
        app.start("satin")
        assert not panel.band.winfo_ismapped()
        panel.options["center"].invoke()
        app.update()
        assert panel.band.winfo_ismapped()
        for n, p in enumerate(BEND, 1):
            click(p)
            assert panel.message["text"] == "" and f"已點 {n} 點" in app.step_label["text"]
            assert bool(app.c.find_withtag("satin-band")) == (n > 1), "邊畫邊看到色帶"
            assert (app.guide_finish["state"] == "normal") == (n > 1)
        app.undo()
        assert panel.message["text"] == ""
        app.finish()
        assert "第 3 段彎太急" in panel.message["text"] and not app.doc["objects"], "最後一段按完成要檢查"
        click(BEND[-1])
        assert panel.message["text"] == ""
        before = app.c.coords("satin-band")
        panel.width.set("4")
        assert app.c.coords("satin-band") != before, "改寬度色帶要馬上變"
        panel.width.set("7")
        assert "第 2 段彎太急" in panel.message["text"] and "4.7 mm" in panel.message["text"]
        assert app.c.find_withtag("satin-trouble") and app.guide_finish["state"] == "disabled"
        app.finish()
        assert not app.doc["objects"]
        for bad in ("", "abc", "nan"):
            panel.width.set(bad)
            assert "寬度" in panel.message["text"] and app.guide_finish["state"] == "disabled", bad
        panel.width.set("3")
        panel.width_box.focus_force()
        app.update()
        panel.width_box.event_generate("<Return>")
        app.update()
        assert app.mode == "satin", "在寬度欄按 Enter 不能順便完成"
        app.reset()
        app.undo()
        app.update()
        assert app.draft == BEND and panel.order.get() == "center" and panel.band.winfo_ismapped()
        app.finish()
        obj = app.doc["objects"][0]
        assert obj == make(BEND, 3)["objects"][0] | {"color": obj["color"]}
        assert app.c.find_withtag("centerline")
        app.vars["band"].set("4.5")
        assert app.apply() and app.doc["objects"][0]["points"] == make(BEND, 4.5)["objects"][0]["points"]
        app.vars["band"].set("9")
        assert not app.apply() and app.errors["band"]["text"].endswith("降到 4.7 mm 以下。"), app.status["text"]
        app.refresh()
        path = root / "center.json"
        assert app.write(path)
        with patch("studio.filedialog.askopenfilename", return_value=str(path)):
            app.open()
        app.update()
        kept = app.doc
        assert "band" in app.vars and app.status["text"] == "已開啟"
        node = app.doc["objects"][0]["points"][10]
        app.use("節點")
        drag(node, 1)
        assert app.doc == kept, "只點一下節點不能算移動"
        drag(node, 8)
        assert "centerline" not in app.doc["objects"][0] and "band" not in app.vars
        assert app.status["text"].startswith("已變回一般平包針"), app.status["text"]
        app.undo()
        assert app.doc == kept and "band" in app.vars
        stale = json.loads(path.read_text(encoding="utf8"))
        stale["objects"][0]["points"][3][0] += 0.3
        path.write_text(json.dumps(stale), encoding="utf8")
        with patch("studio.filedialog.askopenfilename", return_value=str(path)):
            app.saved = app.doc
            app.open()
        assert "第 1 件的兩側和中心線對不上" in app.status["text"] and "centerline" not in app.doc["objects"][0]
        assert not errors, errors
    finally:
        app.draft, app.mode, app.saved = [], None, app.doc
        app.close()
    print("通過  畫面：邊畫邊看色帶、改寬度、急彎標紅、存檔重開、手動移點會告知")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    shape_check()
    refuse_check()
    edit_check()
    real_check()
    if "--no-gui" not in sys.argv:
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, APPDATA=tmp):
            window_check(Path(tmp))
    print("全部通過")
