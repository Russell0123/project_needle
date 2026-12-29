"""預覽把拆開的長針畫完整，真跳針仍斷線。從 repo 根目錄用 quiet.py 執行。"""

import math
import os
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from dst_audit import long_stitches, records
from short_stitch_check import fake
from studio_core import blank, execute, render_preview


def ladder(tilt):
    points = [[x, y] for x in (10, 18.2) for y in (5, 25, 45)]
    doc = execute(blank(), "add", kind="satin", color="#223344", points=points)
    return execute(doc, "rungs", lines=[[[9, 25-tilt/2], [19.2, 25+tilt/2]]])


def manual(points):
    return execute(blank(), "add", kind="manual", color="#223344", points=points)


def rules_check():
    J = "J"
    cases = {
        "拆兩筆": ([(5, 5), (70, 30, J), (70, 30)], {3}),
        "拆三筆，取整差一格": ([(5, 5), (100, 1, J), (101, 0, J), (100, 1)], {4}),
        "真跳針": ([(5, 5), (70, 30, J), (70, 30, J), (0, 0)], set()),
        "跳完又走一針": ([(5, 5), (120, 0, J), (30, 0)], set()),
        "短跳接同步一針": ([(5, 5), (40, 0, J), (40, 0)], set()),
        "剪線記號": ([(5, 5), (2, 2, J), (-4, -4, J), (2, 2, J), (120, 0, J), (0, 0)], set()),
        "開頭先跳": ([(100, 0, J), (100, 0)], set()),
        "換色後先跳": ([(5, 5), None, (100, 0, J), (100, 0)], set()),
    }
    with tempfile.TemporaryDirectory() as tmp:
        for name, (moves, want) in cases.items():
            fake(Path(tmp), moves)
            assert long_stitches((Path(tmp) / "design.dst").read_bytes()) == want, name
    print("通過  每筆一樣長才算一針；真跳針、剪線、換色、分不出來的都照舊斷線")


def real_check():
    zig = manual([[5, 5], [35, 5], [35, 20], [5, 20], [7, 22]])
    two = execute(ladder(18), "add", kind="run", color="#223344", points=[[32, 5], [32, 40]])
    trim = execute(two, "commands", index=0, settings=dict(trim=True))
    recolor = execute(zig, "add", kind="run", color="#010203", points=[[45, 5], [45, 40]])

    def run(doc):
        with tempfile.TemporaryDirectory() as tmp:
            parts, center = render_preview(doc, Path(tmp) / "out")
            raw = (Path(tmp) / "out/design.dst").read_bytes()
        return parts, center, [n for n, kind, *_ in records(raw) if kind == "stitch"], long_stitches(raw)

    with ThreadPoolExecutor(2) as pool:
        got = list(pool.map(run, (ladder(18), ladder(0), zig, two, trim, recolor)))
    for (parts, center, needles, long), segments in zip(got, (1, 1, 1, 2, 2, 2)):
        assert len(parts) == segments and center, (len(parts), segments)
        assert sum(len(line) for _, line in parts) == len(needles), "點數不能變"
    spans = [[math.dist(p, q) for _, line in g[0] for p, q in zip(line, line[1:])] for g in got]
    assert max(spans[0]) > 16 and len(got[0][3]) > 10 and max(spans[1]) < 8.3 and not got[1][3]
    assert sorted(spans[2])[-2:] == [30, 30] and len(got[2][3]) == 3
    print(f"通過  真的匯出：最長 {max(spans[0]):.1f} mm 與 30 mm 都連成一針；同色兩件、剪線、換色仍斷開")


def window_check():
    from studio import Studio

    app, errors = Studio(), []
    app.report_callback_exception = lambda *e: errors.append(e)
    try:
        app.update()
        app.update_doc(manual([[5, 5], [35, 5], [35, 20], [5, 20], [7, 22]]), 0)
        app.buttons["重算預覽"].invoke()
        end = time.time() + 90
        while app.busy and time.time() < end:
            app.update()
            time.sleep(0.03)
        app.update()
        line, = app.c.find_withtag("stitches")
        xy = app.c.coords(line)
        width = max(math.dist(xy[k:k+2], xy[k+2:k+4]) for k in range(0, len(xy)-2, 2))
        assert abs(width/app.scale - 30) < 0.2, "畫布上要有完整 30 mm 的一針"
        assert not errors, errors
    finally:
        app.saved = app.doc
        app.close()
    print("通過  畫布上是完整的一條線")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    rules_check()
    real_check()
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, APPDATA=tmp):
        window_check()
    print("全部通過")
