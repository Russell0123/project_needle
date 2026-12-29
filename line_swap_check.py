"""畫好的線直接換針法：形狀不變、設定換得回來、做不出來會說原因、真的匯出 DST。

    python -B -X utf8 line_swap_check.py

不開視窗。--no-dst 可略過 Ink/Stitch。
"""

import hashlib
import itertools
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from centerline import dense
from satin_center_check import to_line
from satin_point_check import SVG_BEFORE
from studio_core import blank, execute, render_preview, svg, validate
from studio_geometry import initial_rungs

RED = "#cc3344"
OPEN = [[8, 12], [20, 8], [30, 20], [42, 24]]
CLOSED = [[10, 10], [40, 10], [25, 38], [10, 10]]
KINDS = ("run", "bean", "zigzag", "satin")
WIDTH = 3


def line(kind, points=OPEN, smooth=True, **params):
    doc = execute(blank(), "add", kind=kind, color=RED, points=points, params=params,
                  thread=dict(brand="M", code="1147"))
    doc = execute(doc, "smooth", enabled=smooth)
    return execute(doc, "commands", settings=dict(trim=True))


def swap(doc, kind, **more):
    """換針法；順便確認傳入的專案沒被改到，復原才回得去。"""
    raw = json.dumps(doc)
    new = execute(doc, "method", kind=kind, **more)
    assert json.dumps(doc) == raw, "換針法改到原本的專案，復原會回不去"
    assert validate(json.loads(json.dumps(new))) == new, "存檔重開不一樣"
    return new


def item(doc):
    return doc["objects"][0]


def refused(call, *words):
    try:
        call()
    except ValueError as exc:
        assert all(w in str(exc) for w in words), f"要有 {words}：{exc}"
        return str(exc)
    raise AssertionError(f"應該擋下：{words}")


def keep_check():
    for points, smooth in itertools.product((OPEN, CLOSED), (True, False)):
        for a, b in itertools.permutations(KINDS[:3], 2):
            old, new = item(line(a, points, smooth)), item(swap(line(a, points, smooth), b))
            assert new["kind"] == b
            assert {k: v for k, v in new.items() if k not in ("kind", "params", "saved_params")} == {
                k: v for k, v in old.items() if k not in ("kind", "params")}, (a, b)
    print("通過  平針、三次繡、鋸齒互換：開放和封閉的線，點、曲線、顏色、線材、剪線都不變")


def params_check():
    doc = line("run", step=3.1)
    zig = swap(doc, "zigzag")
    assert item(zig)["params"] == dict(width=2, peak=1.6, tie_in=True, tie_out=True)
    zig = execute(zig, "set", params=dict(width=4, tie_out=False))
    bean = swap(zig, "bean")
    assert item(bean)["params"] == {"step": 3.1}, "中間換過鋸齒，針距也要留著"
    bean = execute(bean, "set", params=dict(step=1.7))
    assert item(swap(bean, "run"))["params"] == {"step": 1.7}, "共有的設定用最近改的"
    again = item(swap(swap(bean, "run"), "zigzag"))
    assert again["params"] == dict(width=4, peak=1.6, tie_in=True, tie_out=False), "鋸齒的設定要換得回來"
    satin = swap(zig, "satin", width=WIDTH, params=dict(spacing=0.5, center=True))
    assert item(satin)["params"]["spacing"] == 0.5 and item(satin)["centerline"]["width"] == WIDTH
    back = swap(swap(satin, "run"), "satin")
    assert item(back)["params"] == item(satin)["params"] and item(back)["points"] == item(satin)["points"]
    assert item(back)["centerline"] == item(satin)["centerline"], "沒給寬度就用上次的"
    assert item(swap(satin, "zigzag"))["params"]["width"] == 4, "鋸齒寬度不能被平包針寬度蓋掉"
    bad = json.loads(json.dumps(back))
    item(bad)["saved_params"]["run"]["step"] = 99
    refused(lambda: validate(bad), "針距")
    print("通過  共有的設定沿用，其他的換回來會恢復，存檔重開也在")


def satin_check():
    for kind, smooth in itertools.product(KINDS[:3], (True, False)):
        doc = line(kind, smooth=smooth)
        satin = swap(doc, "satin", width=WIDTH)
        direct = execute(blank(), "add", kind="satin", color=RED, smooth=smooth,
                         centerline=dict(points=OPEN, width=WIDTH))
        assert item(satin)["points"] == item(direct)["points"], "要和直接畫中心線一樣"
        assert item(satin)["thread"] == item(doc)["thread"] and item(satin)["commands"] == {"trim": True}
        # 方向線和起收針節點屬於色帶，換成線就沒有了，剪線留著
        full = execute(satin, "rungs", lines=initial_rungs(item(satin)))
        full = execute(full, "commands", settings=dict(start=1, end=4, trim=True))
        full = execute(full, "set", cycles=60)
        back = item(swap(full, kind))
        assert {k: v for k, v in back.items() if k != "saved_params"} == item(doc)
    moved = execute(satin, "node", node=1, point=[item(satin)["points"][1][0] + 0.3, item(satin)["points"][1][1]])
    refused(lambda: swap(moved, "run"), "沒有中心線")

    bend = [[10, 10], [30, 10], [34, 14], [30, 18], [10, 18]]
    print("      太彎：", refused(lambda: swap(line("run", bend), "satin", width=7), "彎太急", "4.7 mm"))
    print("      太短：", refused(lambda: swap(line("run", [[10, 10], [10.6, 10]], False), "satin", width=2), "0.60 mm", "太短"))
    print("      交叉：", refused(lambda: swap(line("run", [[10, 10], [40, 40], [40, 10], [10, 40]]), "satin", width=2), "交叉"))
    print("      封閉：", refused(lambda: swap(line("run", CLOSED), "satin", width=2), "起點和終點接在一起"))
    refused(lambda: swap(line("run", [[10, 10], [10.05, 10], [30, 10]], False), "satin", width=2), "先刪掉其中一點")
    refused(lambda: swap(line("run"), "satin"), "寬度")
    for width in ("3", True, 0.1, 30, float("nan")):
        refused(lambda: swap(line("run"), "satin", width=width), "")
    straight = line("run", [[8, 25], [42, 25]], False)
    refused(lambda: swap(straight, "satin", width=12), "長針分割")
    swap(straight, "satin", width=12, params=dict(split_mm=7))
    for a, b in (("run", "fill"), ("manual", "run"), ("run", "manual")):
        doc = execute(blank(), "add", kind=a, color=RED, points=OPEN)
        refused(lambda: swap(doc, b, width=2), "只能換成")
    print("通過  線換平包針和直接畫中心線一樣，換得回來；做不出來會說原因")


def old_check():
    for name, want in SVG_BEFORE.items():
        doc = json.loads(Path(name).read_text(encoding="utf8"))
        assert validate(doc) == doc, f"{name} 存檔變了"
        assert hashlib.sha256(svg(doc)).hexdigest() == want, f"{name} 的 SVG 變了"
    print(f"通過  {len(SVG_BEFORE)} 份舊專案存檔與 SVG 不變")


def dst_check():
    jobs = [(a, b, OPEN) for a, b in itertools.permutations(KINDS, 2)]
    jobs += [(a, b, CLOSED) for a, b in itertools.permutations(KINDS[:3], 2)]

    def run(job):
        a, b, points = job
        doc = swap(line("run", points), a, width=WIDTH) if a != "run" else line("run", points)
        doc = swap(doc, b, width=WIDTH)
        with tempfile.TemporaryDirectory() as tmp:
            parts, center = render_preview(doc, Path(tmp) / "out")
        return [(x + center[0], y + center[1]) for _, part in parts for x, y in part]

    with ThreadPoolExecutor(8) as pool:
        found = list(pool.map(run, jobs))
    counts = {}
    for (a, b, points), needles in zip(jobs, found):
        path = dense(points, True)[0]
        far = max(to_line(p, path) for p in needles)
        half = {"run": 0, "bean": 0, "zigzag": 1, "satin": WIDTH / 2}[b]  # 鋸齒預設寬 2 mm
        assert abs(far - half) < 0.25, (a, b, far)
        counts.setdefault((b, points is OPEN), set()).add(len(needles))
        print(f"      {a:>6} → {b:<6} {'開放' if points is OPEN else '封閉'}：{len(needles)} 針，離線最遠 {far:.2f} mm")
    # 從哪一種換來都要一樣
    assert all(len(v) == 1 for v in counts.values()), counts
    for shape in (True, False):
        assert min(counts["bean", shape]) > 2 * min(counts["run", shape]), "三次繡要來回走"
    print(f"通過  {len(jobs)} 種互換各匯出一次 DST，寬度和針數都對")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    keep_check()
    params_check()
    satin_check()
    old_check()
    if "--no-dst" not in sys.argv:
        dst_check()
    print("PASS line_swap")
