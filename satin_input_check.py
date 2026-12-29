"""Windows GUI regression. Run through ../../control/quiet.py only."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from satin_input import SatinInput
from studio import Studio
from studio_core import blank, svg


def check(app):
    app.update()
    panel = app.satin_input
    assert panel.preferred == "pairs"

    def begin(order):
        app.update_doc(blank(), -1)
        app.start("satin")
        panel.options[order].invoke()
        app.update()
        assert panel.order.get() == order

    def click(point):
        x, y = app.screen(*point)
        app.press(SimpleNamespace(x=x, y=y))
        assert app.draft[-1] == point

    def ready(expected):
        for button in (app.guide_finish, app.buttons["完成"]):
            assert (button["state"] == "normal") == expected, panel.error

    for name, shape in [
        ("fold", [(8,12,16), (16,12,16), (24,17,21), (32,17,21)]),
        ("wave", [(8,14,18), (15,10,14), (22,14,18), (29,18,22), (36,14,18)]),
        ("leaf", [(8,14,15), (16,11,18), (24,11,18), (32,14,15)]),
    ]:
        left = [[x, y] for x, y, _ in shape]
        right = [[x, y] for x, _, y in shape]
        paired = [p for pair in zip(left, right) for p in pair]
        results = []
        for order, points in [("pairs", paired), ("rails", left + right)]:
            begin(order)
            ready(False)
            for n, point in enumerate(points, 1):
                click(point)
                if order == "pairs":
                    ready(n >= 4 and n % 2 == 0)
                    assert ("右側" if n % 2 else "左側") in app.step_label["text"]
                    lines = app.c.find_withtag("satin-pair")
                    assert len(lines) == n // 2
                    for line, a, b in zip(lines, left, right):
                        assert app.c.coords(line) == [*app.screen(*a), *app.screen(*b)]
                    assert bool(app.c.find_withtag("satin-band")) == (n >= 4)
            ready(True)
            app.guide_finish.invoke()
            assert app.doc["objects"][0]["points"] == left + right
            results.append((json.dumps(app.doc, ensure_ascii=False).encode(), svg(app.doc)))
        assert results[0] == results[1]
        print("PASS", name, "JSON + SVG")
    restored = SatinInput(app.guide, app)
    assert restored.preferred == "rails"
    restored.destroy()
    begin("pairs")
    for p in paired[:5]:
        click(p)
    app.undo()
    assert app.draft == paired[:4]
    app.redo()
    app.reset()
    app.undo()
    assert app.draft == paired[:5] and panel.order.get() == "pairs"
    assert len(app.c.find_withtag("satin-pair")) == 2
    print("PASS preference, undo, redo, cancel")
    for points, reason in [
        (paired[:2], "第 2 對"),
        (paired[:3], "第 2 對還缺右點"),
        (paired[:2] + paired[2:4][::-1], "第 1、2 對之間左右交叉"),
        (paired[:2] + [[16,10], [16,10.3]], "第 2 對太窄"),
        (paired[:2] + [[16,10], [16,21]], "第 2 對太寬"),
    ]:
        begin("pairs")
        for point in points:
            click(point)
        ready(False)
        waiting = "還缺" in panel.error or "請補" in panel.error  # 正常進度只寫在上方，不當成錯誤
        assert reason in panel.error and (panel.message["text"] == "") == waiting, panel.error
        if "太寬" in reason:
            assert "開啟長針分割即可" in panel.message["text"]
        app.finish()
        assert not app.doc["objects"] and app.draft == points
    print("PASS five invalid drafts")
    if hasattr(app, "split_toggle"):
        begin("pairs")
        for point in [[5, 0], [5, 15], [20, 0], [20, 15]]:
            click(point)
        ready(False)
        app.split_toggle.invoke()
        ready(True)
        app.split_toggle.invoke()
        ready(False)
        app.split_toggle.invoke()
        app.finish()
        assert app.doc["objects"][0]["params"]["split_mm"] == 7
        print("PASS integrated wide draft")


if __name__ == "__main__":
    out = Path("output") / ("satin-input-" + uuid4().hex)
    out.mkdir(parents=True)
    with patch.dict(os.environ, APPDATA=str(out.absolute())), patch("studio.tempfile.TemporaryDirectory") as tmp:
        tmp.return_value.name = str(out)
        app = Studio()
        try:
            check(app)
        finally:
            app.pool.shutdown()
            app.destroy()
