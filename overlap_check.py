"""平包針整件疊在同色填滿的底上，太長、太短照樣提醒；分不出來就說無法判斷。

從 repo 根目錄用 quiet.py 執行。
"""

import json
import os
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import short_stitch
from short_stitch_check import column, satin
from studio_core import blank, execute, render_preview, validate

COLOR = "#223344"


def base(kind="fill"):
    return execute(blank(), "add", kind=kind, color=COLOR, points=[[1, 3], [45, 3], [45, 47], [1, 47]])


def tilted(doc, x=20):
    doc = execute(doc, "add", kind="satin", color=COLOR, points=[[u, y] for u in (x, x+8) for y in (10, 25, 40)])
    return execute(doc, "rungs", index=len(doc["objects"])-1, lines=[[[x-1, 19.5], [x+9, 30.5]]])


def shorted(doc):
    """有一針太短的平包針，和 short_stitch_check 用的同一種。"""
    return validate(dict(doc, objects=doc["objects"] + [dict(satin(column(2, (10, 20, 25, 30, 40)), 2, 9), color=COLOR)]))


def match_check():
    alone = [[(k, 0) for k in range(100)], [(k, 5) for k in range(100)]]
    whole = alone[0] + alone[1]
    assert short_stitch.matched(whole, alone, [0, 1]) == [(0,)]*100 + [(1,)]*100
    extra = [alone[0] + [(98, 0), (99, 0)], [(0, 5), (1, 5)] + alone[1]]  # 對照的交界多了固定針
    assert short_stitch.matched(whole, extra, [0, 1]) == [(0,)]*100 + [(1,)]*100
    moved = [[(k, 0) if k < 90 else (k, 1) for k in range(100)], alone[1]]
    assert short_stitch.matched(whole, moved, [0, 1]) is None, "針路因換色而不同就不能猜"
    assert short_stitch.matched(alone[0], [alone[0], []], [0, 1]) is None
    print("通過  對照逐針對得上才分件，差太多就不猜")


def find(doc, **kw):
    with tempfile.TemporaryDirectory() as tmp:
        _, center = render_preview(doc, Path(tmp) / "out")
        before = {p.name: p.read_bytes() for p in (Path(tmp) / "out").iterdir()}
        with patch("short_stitch.solo", **(kw or dict(side_effect=short_stitch.solo))) as solo:
            result = short_stitch.find(doc, Path(tmp) / "out", center)
        assert before == {p.name: p.read_bytes() for p in (Path(tmp) / "out").iterdir()}
    return result, solo.call_count


def real_check():
    for kind in ("fill", "contour"):
        result, _ = find(shorted(tilted(base(kind))))
        long, = result["long"]
        short, = result["warnings"]
        assert long["objects"] == [2] and 11 < long["longest_mm"] < 12.5 and "unclear" not in result, result
        assert short["objects"] == [3] and short["count"] == 1, result
    result, _ = find(execute(tilted(base()), "rungs", index=1, lines=[]))
    assert not result["warnings"] and "long" not in result and "unclear" not in result, "沒問題的不能亂叫"
    apart = execute(execute(blank(), "add", kind="fill", color=COLOR, points=[[2, 2], [12, 2], [12, 40], [2, 40]]),
                    "add", kind="satin", color=COLOR, points=[[x, y] for x in (30, 38) for y in (5, 40)])
    assert find(apart)[1] == 0, "沒疊在一起就不必多算一份"
    # 首尾相接只共用交界幾針，不算疊在一起
    touch = blank()
    for y in (5, 25):
        touch = execute(touch, "add", kind="satin", color=COLOR, points=[[x, v] for x in (20, 26) for v in (y, y+20.5)])
    result, count = find(touch)
    assert count == 0 and "unclear" not in result, (count, result)
    for kw in (dict(side_effect=OSError("壞了")), dict(return_value=[[(0, 0)], [(9, 9)]])):
        result, _ = find(tilted(base()), **kw)
        assert result["unclear"] == [[1, 2]], result
    assert short_stitch.unclear([1, 2]) == "第 1、2 件疊在一起，無法判斷有沒有太長或太短的針"
    print("通過  真的匯出：疊在填針底、輪廓底上都說得出第幾件；沒問題不叫，分不出來不硬猜")


def window_check():
    from studio import Studio

    app, errors = Studio(), []
    app.report_callback_exception = lambda *e: errors.append(e)

    def preview(doc):
        app.update_doc(doc, 0)
        app.buttons["重算預覽"].invoke()
        end = time.time() + 90
        while app.busy and time.time() < end:
            app.update()
            time.sleep(0.03)
        app.update()
        assert app.parts, app.status["text"]

    try:
        app.update()
        preview(tilted(base()))
        assert app.warning["text"].startswith("第 2 件最長一針"), app.warning["text"]
        app.warning.invoke()
        assert app.index == 1 and app.parts and app.c.find_withtag("spot")
        with patch("short_stitch.solo", side_effect=OSError("壞了")):
            preview(tilted(base()))
        assert app.warning.winfo_ismapped() and app.warning["text"] == short_stitch.unclear([1, 2])
        app.show_audit()
        app.update()
        text = next(w for w in app.audit_window.winfo_children() if w.winfo_class() == "Text")
        assert "無法判斷" in text.get("1.0", "end")
        app.audit_window.destroy()
        assert "無法判斷" not in json.dumps(json.loads((app.cache / "audit.json").read_text("utf8")), ensure_ascii=False)
        assert not errors, errors
    finally:
        app.saved = app.doc
        app.close()
    print("通過  畫面：圈得出疊在底上的長針；分不出來用一句話說")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    match_check()
    real_check()
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, APPDATA=tmp):
        window_check()
    print("全部通過")
