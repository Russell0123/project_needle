"""F1 預覽對位、F2 儲存。真的開視窗（透明），從 repo 根目錄執行；加 --f2 可略過 Ink/Stitch。"""

import hashlib
import ruler
import json
import sys
import tempfile
import time
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from studio import Studio
from studio_core import blank, defaults, validate

RIDGE = Path("workstreams/05-windows/qa/QA/ridge.json")
MARK = "#010203"
PICK = "studio.filedialog.asksaveasfilename"
LOAD = "studio.filedialog.askopenfilename"


def load(path):
    return validate(json.loads(Path(path).read_text(encoding="utf8")))


def marked(doc, points):
    """加一件手動針點：落針一定等於節點，所以能當畫布位置的標準答案。"""
    doc = deepcopy(doc)
    doc["objects"].append(
        dict(kind="manual", color=MARK, points=points, params=defaults("manual"))
    )
    return validate(doc)


def shown(app, color):
    """從畫布讀回這個顏色的線，換算成設計座標。"""
    out = []
    for item in app.c.find_withtag("stitches"):
        if app.c.itemcget(item, "fill").lower() == color.lower():
            xy = app.c.coords(item)
            out += [
                (25 + (x - app.cx) / app.scale, 25 + (y - app.cy) / app.scale)
                for x, y in zip(xy[::2], xy[1::2])
            ]
    return out


def rulers(app):
    return [(app.c.coords(i), app.c.itemcget(i, "text")) for i in app.c.find_withtag("ruler")]


def preview(app, doc):
    app.saved = doc
    app.update_doc(doc, 0)
    app.update()
    edit = rulers(app)
    assert len(edit) == 2 * (50 // ruler.step(app.scale, app.dpi_factor) + 1), "編輯時要有尺規"
    app.preview()
    end = time.time() + 90
    while app.busy and time.time() < end:
        app.update()
        time.sleep(0.03)
    assert app.parts, app.status["text"]
    assert rulers(app) == edit, "預覽後尺規位置要一樣"


def off(points, stitches):
    return max(
        min(max(abs(x - a), abs(y - b)) for a, b in stitches) for x, y in points
    )


def f1(app):
    ridge = load(RIDGE)
    preview(app, ridge)
    digest = hashlib.sha256((app.cache / "design.dst").read_bytes()).hexdigest()
    assert digest.startswith("794aaa7c468b"), digest
    bean = ridge["objects"][2]
    gap = off(bean["points"][::len(bean["points"]) - 1], shown(app, bean["color"]))
    assert gap <= 0.1, f"ridge 偏 {gap:.2f} mm"
    print(f"PASS ridge 對位差 {gap:.3f} mm，DST 不變")

    wide = blank()
    wide["objects"] = [
        dict(kind="zigzag", color="#148678", points=[[8, 9], [30, 9]],
             params=dict(defaults("zigzag"), width=6)),
        dict(kind="run", color="#E79924", points=[[8, 9], [12, 20]], params=defaults("run")),
    ]
    detour = load("example/rungs/crossing/project.json")
    cases = [
        ("ridge", ridge, [[20, 28], [23, 30], [25, 27]], False),
        ("離中心、有寬度", wide, [[10, 10], [13, 12], [15, 17]], False),
        ("孔邊繞行", detour, [[4, 4], [7, 5], [6, 8]], True),
    ]
    for name, doc, mark, hole in cases:
        preview(app, marked(doc, mark))
        audit = json.loads((app.cache / "audit.json").read_text(encoding="utf8"))
        assert bool(audit.get("detours")) == hole, (name, "繞行與預期不同")
        got = shown(app, MARK)
        gap = max(off(mark, got), off(got, mark))
        assert gap <= 0.1, f"{name} 偏 {gap:.2f} mm"
        assert hole or max(abs(v - 25) for v in app.stitch_center) > 1, "測資要離開中心"
        print(f"PASS {name} 對位差 {gap:.3f} mm")

    with patch("studio_core.needles", side_effect=OSError("壞掉")):
        app.reset()
        app.cache = None
        preview(app, ridge)
        assert "沒對準" in app.status["text"] and app.cache
    print("PASS 對位失敗只提醒，不擋匯出")


def f2(app, root):
    def edit(color):
        doc = deepcopy(app.doc)
        doc["objects"][0]["color"] = color
        app.history.append((app.doc, app.index))
        app.update_doc(validate(doc), 0)

    def key(name):
        app.focus_force()
        app.event_generate(name)
        app.update()

    def color(path):
        return load(path)["objects"][0]["color"]

    path = root / "山稜.json"
    app.saved = app.doc = load(RIDGE)
    app.path = None
    app.update_doc(app.doc, 0)
    assert app.title().startswith("未命名 -"), app.title()
    edit("#112233")
    assert app.title().startswith("未命名 ●"), app.title()

    with patch(PICK, return_value="") as ask:
        assert not app.save() and ask.call_count == 1 and app.path is None
    with patch(PICK, return_value=str(path)) as ask:
        key("<Control-s>")
        assert ask.call_count == 1
    assert color(path) == "#112233" and app.title().startswith("山稜.json -")
    edit("#223344")
    assert app.title().startswith("山稜.json ●")
    with patch(PICK) as ask:
        key("<Control-s>")
        assert not ask.called, "開過的檔不可再問位置"
    assert color(path) == "#223344"
    other = root / "copy.json"
    with patch(PICK, return_value=str(other)) as ask:
        key("<Control-Shift-S>")
        assert ask.call_args.kwargs["initialfile"] == "山稜.json"
        assert Path(ask.call_args.kwargs["initialdir"]) == root
    assert app.path == other and color(other) == "#223344"
    with patch(LOAD, return_value=str(path)):
        app.open()
    edit("#334455")
    with patch(PICK) as ask:
        assert app.save() and not ask.called
    assert color(path) == "#334455" and color(other) == "#223344"
    print("PASS 直接存回、另存預填檔名、標題與未存記號")

    # 寫到一半或替換時失敗：原檔、內容、未存記號都要在，也不能留下暫存檔。
    before = path.read_bytes()
    edit("#445566")
    kept = app.doc

    def half(doc, f, **kw):
        f.write("{")
        raise OSError("磁碟滿了")

    closed = []
    for target, fault in (("studio.json.dump", half), ("studio.os.replace", OSError("鎖住"))):
        with patch(target, side_effect=fault), patch.object(
            app, "ask_save", return_value="儲存"
        ), patch.object(app, "destroy", side_effect=lambda: closed.append(1)):
            app.close()
            with patch(LOAD, return_value=str(other)) as ask:
                app.open()
                assert not ask.called
        assert not closed and app.doc is kept and app.title().startswith("山稜.json ●")
        assert path.read_bytes() == before and "沒有存成" in app.status["text"]
        assert sorted(p.name for p in root.iterdir()) == ["copy.json", "山稜.json"]
    print("PASS 存檔失敗不關、不丟內容、不毀原檔")

    # 真的按一次提問視窗的三個答案。
    def answer(label):
        def press():
            box = next(w for w in app.winfo_children() if w.winfo_class() == "Toplevel")
            if label is None:
                box.destroy()
                return
            row = box.winfo_children()[-1]
            assert [b["text"] for b in row.winfo_children()] == ["儲存", "不儲存", "取消"]
            next(b for b in row.winfo_children() if b["text"] == label).invoke()

        app.after(150, press)

    for label in ("取消", None):
        answer(label)
        assert not app.discard() and app.doc is kept
    answer("不儲存")
    assert app.discard() and path.read_bytes() == before
    app.path = None
    answer("儲存")
    with patch(PICK, return_value=""):
        assert not app.discard() and app.doc is kept, "取消選檔不可離開"
    app.path = path
    answer("儲存")
    assert app.discard() and color(path) == "#445566"
    with patch.object(app, "ask_save") as ask:
        assert app.discard() and not ask.called, "沒有變更不用問"
    print("PASS 儲存／不儲存／取消")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    app = Studio()
    app.attributes("-alpha", 0)
    errors = []
    app.report_callback_exception = lambda *e: errors.append(e)
    app.geometry("1256x924")
    app.update()
    with tempfile.TemporaryDirectory() as tmp:
        f2(app, Path(tmp))
        if "--f2" not in sys.argv:
            f1(app)
    assert not errors, errors
    app.saved = app.doc
    app.close()
