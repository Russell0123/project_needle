"""太短的針：分類規則、既有範例不亂叫、同色分件、按鈕與檢查視窗、匯出檔不變。

從 repo 根目錄執行。會開視窗，請用 quiet.py 包起來；--no-gui 可略過視窗。
"""

import json
import sys
import tempfile
import time
import tkinter as tk
from pathlib import Path
from unittest.mock import patch

import short_stitch
from pn03.needle import record
from satin_point_check import column, design, run, satin
from studio_core import blank, defaults, render_preview, validate

# 已附 DST 的範例：(填針換行, 固定針)，除了 badge/plain 都不該提醒
EXAMPLES = {
    "example/badge/before": (8, 0),
    "example/commands/after": (19, 0),
    "example/rungs/movement": (26, 0),
    "example/advanced/ring": (1, 2),
    "example/advanced/fill": (8, 0),
    "example/svg/after": (5, 0),
}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def fake(folder, moves):
    """用 0.1 mm 的位移寫一個 DST；None 是換色，(dx, dy, "J") 是跳針。"""
    body = b""
    for m in moves:
        raw = bytes((0, 0, 195)) if m is None else record(m[0], m[1])
        if m and len(m) == 3:
            raw = raw[:2] + bytes((raw[2] | 128,))
        body += raw
    (folder / "design.dst").write_bytes(b" " * 512 + body + b"\x00\x00\xf3")


def rules_check():
    line = lambda color: dict(run((5, 5), (45, 5)), color=color)
    fill = dict(kind="fill", color="#112233", points=[[5, 10], [45, 10], [45, 40]], params=defaults("fill"))
    long, short = (20, 0), (2, 0)
    tie = [(2, 0), (2, 0), (-2, 0), (-2, 0)]
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)

        def found(objects, moves):
            fake(folder, moves)
            return short_stitch.find(dict(blank(), objects=objects), folder)

        r = found([line("#112233")], [(0, 0), *tie, *[long] * 6, *tie])
        assert not r["warnings"] and r["lock"] == 8, r
        r = found([line("#112233")], [(0, 0), *tie, long, short, (1, 0), long, long, long, long, *tie])
        assert [(w["objects"], w["count"], w["shortest_mm"], w["records"]) for w in r["warnings"]] == [([1], 2, 0.1, [7, 8])], r
        assert short_stitch.text(r["warnings"][0]) == "第 1 件有 2 針太短，最短 0.1 mm"
        assert not found([line("#112233")], [(0, 0), long, (3, 0), long])["warnings"], "剛好 0.3 mm 不算"
        two = [line("#112233"), line("#445566")]
        r = found(two, [(0, 0), long, long, None, short, long, (50, 0, "J"), short, long])
        assert not r["warnings"], "換色、跳針後的第一針不算"
        r = found(two, [(0, 0), long, long, None, short, long, short, long])
        assert [w["objects"] for w in r["warnings"]] == [[2]], r
        assert found([fill], [*[long] * 18, short, short]) == dict(warnings=[], fill=2, lock=0)
        assert found([fill], [*[long] * 17, short, short, short])["warnings"][0]["count"] == 3
    print("通過  規則：0.3 mm 界線、固定針、換色與跳針後第一針、填針一成")


def examples_check():
    for path, (rows, lock) in EXAMPLES.items():
        r = short_stitch.find(load(path + "/project.json"), Path(path), (25, 25))
        assert r == dict(warnings=[], fill=rows, lock=lock), (path, r)
    plain = "example/badge/plain"
    r = short_stitch.find(load(plain + "/project.json"), Path(plain), (25, 25))
    assert [short_stitch.text(w) for w in r["warnings"]] == ["第 3 件有 1 針太短，最短 0.1 mm"], r
    print(f"通過  {len(EXAMPLES)} 份既有範例都不提醒，badge/plain 的平包針提醒 1 針")


def real_check():
    i, l = column(12, (20, 25, 30)), column(17, (10, 20, 25, 30, 40))
    leaf = [[24.75, 11], [23.5, 16], [22, 22], [21.5, 30], [25.25, 11], [26.5, 16], [28, 22], [28.5, 30]]
    for name, doc, want in (
        ("兩件自動", design(satin(i), satin(l)), []),
        ("後一件側邊起針", design(satin(i, 0, 4), satin(l, 2, 9)), [[2]]),
        ("平針接尖葉", design(run((25, 40), (25, 10)), satin(leaf, 0)), [[2]]),
    ):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            _, center = render_preview(doc, out)
            before = {f.name: f.read_bytes() for f in out.iterdir()}
            r = short_stitch.find(doc, out, center)
            assert {f.name: f.read_bytes() for f in out.iterdir()} == before, "檢查不能改匯出檔"
            assert [w["objects"] for w in r["warnings"]] == want, (name, r)
            if want:
                assert short_stitch.find(doc, out)["warnings"][0]["objects"] == [1, 2], "沒有位置就不硬分"
    print("通過  真的匯出：同色相連也說得出是第幾件，匯出檔逐位元組不變")


def window_check(root):
    from studio import Studio
    from windows_dpi_check import clipped_controls

    app, errors = Studio(), []
    app.report_callback_exception = lambda *e: errors.append(e)

    def preview():
        app.reset()
        app.buttons["重算預覽"].invoke()
        end = time.time() + 90
        while app.busy and time.time() < end:
            app.update()
            time.sleep(0.03)
        app.update()
        assert app.parts and not errors, (app.status["text"], errors)

    try:
        app.geometry("%dx%d" % app.minsize())
        doc = load(next(Path("workstreams/05-windows/qa/QA").glob("ridge-*/edited.json")))
        doc["objects"].append(dict(satin(column(2, (10, 20, 25, 30, 40)), 2, 9), color="#010203"))
        app.update_doc(validate(doc), 0)
        app.update()
        height = app.status.master.winfo_height()
        preview()
        both = "1 件太長、1 件太短"
        assert app.warning.winfo_ismapped() and app.warning["text"] == both + "，先看第 2 件", app.warning["text"]
        assert app.status.master.winfo_height() == height
        clipped = list(clipped_controls(app, app.winfo_screenwidth(), app.winfo_screenheight()))
        assert not clipped, clipped
        for index, message, after in ((1, "第 2 件最長", 4), (3, "第 4 件有 1 針太短，最短 0.2 mm", 2), (1, "第 2 件最長", 4)):
            app.warning.invoke()
            app.update()
            assert app.index == index and app.rows.selection() == (str(index),)
            assert app.status["text"].startswith(message), app.status["text"]
            assert app.warning["text"] == f"{both}，下一件：第 {after} 件"
        app.show_audit()
        app.update()
        text = next(w for w in app.audit_window.winfo_children() if isinstance(w, tk.Text))
        body = text.get("1.0", "end")
        assert "第 2 件最長" in body and "首尾固定針 4 針" in body and "填針換行 8 針" in body, body
        pos = text.search("第 4 件有 1 針太短", "1.0")
        text.see(pos)
        app.update()
        x, y, _, _ = text.bbox(pos)
        for event in ("<Motion>", "<Button-1>"):
            text.event_generate(event, x=x + 2, y=y + 2)
        app.update()
        assert app.index == 3 and not app.audit_window.winfo_exists()
        with patch("studio.filedialog.askdirectory", return_value=str(root)):
            app.output()
        folder = next(root.glob("Studio-*"))
        assert (folder / "design.dst").read_bytes() == (app.cache / "design.dst").read_bytes()
        assert "太短" not in (folder / "audit.json").read_text(encoding="utf8")
        doc["objects"] = doc["objects"][3:]
        app.update_doc(validate(doc), 0)
        app.update()
        assert not app.warning.winfo_ismapped(), "改了設計，舊提醒要收起來"
        preview()
        assert app.warning["text"] == "第 1 件有 1 針太短，最短 0.2 mm" and app.warning.winfo_ismapped()
        with patch("short_stitch.find", side_effect=OSError("壞了")):
            preview()
        assert app.shorts is None and not app.warning.winfo_ismapped(), "檢查失敗不能擋預覽"
        assert not errors, errors
    finally:
        app.saved = app.doc
        app.close()
    print("通過  畫面：太長太短一起顯示、輪流選中、檢查視窗可點、匯出不擋")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    rules_check()
    examples_check()
    real_check()
    if "--no-gui" not in sys.argv:
        with tempfile.TemporaryDirectory() as tmp:
            window_check(Path(tmp))
    print("全部通過")
