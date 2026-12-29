"""多個洞的外框：圈與圈之間的跳針不橫越洞。新增、刪除、改點在 hole_ops_check.py。

    python -B -X utf8 holes_check.py

不開視窗。--no-dst 可略過 Ink/Stitch。
"""

import hashlib
import itertools
import json
import math
import random
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path

import outline
from dst_audit import records
from satin_point_check import SVG_BEFORE
from studio_core import blank, execute, render, svg, validate
from studio_geometry import holes, inside


def box(x, y, w=6, h=6):
    return [[x, y], [x+w, y], [x+w, y+h], [x, y+h]]


A, B, C = box(6, 6), box(22, 6), box(38, 6)


def fill(*rings, kind="fill"):
    doc = execute(blank(), "add", kind=kind, color="#336699", points=box(2, 2, 46, 46))
    for ring in rings:
        doc = edit(doc, "add_hole", points=ring)
    return doc


def edit(doc, op, **args):
    """改一步；確認傳入的沒被動到（復原才回得去），存檔重開也一樣。"""
    raw = json.dumps(doc)
    new = execute(doc, op, **args)
    assert json.dumps(doc) == raw, f"{op} 動到原本的專案，復原會回不去"
    assert validate(json.loads(json.dumps(new))) == new, f"{op} 存檔重開不一樣"
    return new


def format_check():
    for name, want in SVG_BEFORE.items():
        doc = json.loads(Path(name).read_text(encoding="utf8"))
        assert validate(doc) == doc and hashlib.sha256(svg(doc)).hexdigest() == want, name
    old = edit(fill(), "hole", points=B)
    left = edit(edit(fill(A, B, C), "delete_hole", hole=3), "delete_hole", hole=1)
    assert left == old and svg(left) == svg(old) and left["version"] == 2, "剩一個洞要和原本的單洞檔一樣"
    print(f"通過  {len(SVG_BEFORE)} 份舊專案不變；刪到剩一個洞，和單洞檔相同")


GRID = [box(6 + 14*x, 6 + 14*y, 8, 8) for y in range(3) for x in range(3)]
TURNED = [ring[i % 4:] + ring[:i % 4] for i, ring in enumerate(GRID)]
ROW = [box(8, 6, 6, 12), box(20, 10, 6, 34), box(34, 20, 6, 12)]  # 每次只挑最近的角會卡在中間那個洞左邊
STUCK = [box(8, 20, 6, 12), box(20, 4, 6, 40), box(34, 20, 6, 12)]  # 中間太高，怎麼走都得穿過一次


def through(a, b, rings):
    """a 到 b 有沒有從洞裡面經過（獨立算法：密集取點，離邊 0.05 mm 內不算）。"""
    n = max(2, round(math.dist(a, b) * 20))
    for ring in rings:
        lo = [min(p[k] for p in ring) + 0.05 for k in (0, 1)]
        hi = [max(p[k] for p in ring) - 0.05 for k in (0, 1)]
        if any(all(lo[j] < a[j] + (b[j]-a[j])*k/n < hi[j] for j in (0, 1)) for k in range(n+1)):
            return True
    return False


def passes(spots, shape):
    walls = [outline.wall(r) for r in shape]
    return sum(outline.crossed(a, b, walls) for a, b in zip(spots, spots[1:]))


def fewest(start, shape):
    """試完所有先後和起點，最少要穿過幾次。"""
    best = 99
    for order in itertools.permutations(shape):
        for spots in itertools.product(*order):
            best = min(best, passes([start, *spots], shape))
            if not best:
                return 0
    return best


def outline_check():
    for name, shape in (("九宮格", TURNED), ("一排三個", ROW)):
        obj = fill(*shape)["objects"][0]
        found = outline.rings(obj, True)
        assert len(found) == len(shape) + 1 and all(r[0] == r[-1] for r in found)
        assert sorted(sorted(map(tuple, r[:-1])) for r in found[1:]) == sorted(
            sorted(map(tuple, r)) for r in shape), "每個洞都要描到一次"
        bad = [k for k, (a, b) in enumerate(zip(found, found[1:]), 1) if through(a[-1], b[0], shape)]
        assert not bad, f"{name}：第 {bad} 段跳針橫越洞"
        assert outline.rings(obj, True) == found
        far = sum(math.dist(a[-1], b[0]) for a, b in zip(found, found[1:]))
        print(f"      {name}：{len(shape)} 個洞，圈與圈之間共 {far:.1f} mm，都不橫越洞")
    # 照編號描就不橫越的，先後不變
    apart = [box(6, 38), box(6, 22), box(6, 6)]
    found = outline.rings(fill(*apart)["objects"][0], True)
    assert [min(r) for r in found[1:]] == [min(r) for r in apart], "不橫越就照編號，不重排"
    found = outline.rings(fill(*STUCK)["objects"][0], True)
    assert [min(r) for r in found[1:]] == [min(r) for r in STUCK], "怎麼走都會橫越，就照編號"
    # 隨機四個洞，逐一試完所有先後與角；只要有不橫越的路就要找到
    rnd = random.Random(1)
    for turn in range(12):
        shape = []
        while len(shape) < 4:
            x, y, w, h = rnd.uniform(3, 38), rnd.uniform(3, 38), rnd.uniform(3, 18), rnd.uniform(3, 18)
            if x+w < 47 and y+h < 47 and all(
                    x+w+1 < q[0][0] or q[2][0]+1 < x or y+h+1 < q[0][1] or q[2][1]+1 < y for q in shape):
                shape.append(box(x, y, w, h))
            elif rnd.random() < .02:
                shape = []
        found = [r[0] for r in outline.rings(fill(*shape)["objects"][0], True)]
        assert not passes(found, shape) or fewest([2, 2], shape), f"第 {turn} 組有不橫越的路卻沒找到"
    # 最多 20 個洞、每個都是細密曲線，也不能讓畫面卡住
    many = [[[7 + i % 5*9 + 3*math.cos(t/60*math.tau), 7 + i//5*11 + 3*math.sin(t/60*math.tau)] for t in range(60)]
            for i in range(20)]
    doc = execute(fill(), "holes", holes=many)
    begin = time.perf_counter()
    assert len(outline.rings(doc["objects"][0], True)) == 21
    took = time.perf_counter() - begin
    assert took < 5, f"20 個圓洞花了 {took:.1f} 秒"
    print(f"      20 個圓洞：{took:.1f} 秒")
    print("通過  多洞外框每一圈都從看得到的最近角開始")


def dst_check():
    old = fill(B)
    left = edit(edit(fill(A, B, C), "delete_hole", hole=3), "delete_hole", hole=1)
    jobs = {"單洞": old, "刪到剩一個": left}
    for name, shape in (("九宮格", TURNED), ("一排三個", ROW)):
        jobs[name] = execute(fill(*shape), "outline", kind="run", step=2, color="#c0392b", hole=True)

    def run(doc):
        with tempfile.TemporaryDirectory() as tmp:
            render(doc, Path(tmp) / "out")
            return (Path(tmp) / "out/design.dst").read_bytes()

    with ThreadPoolExecutor(2) as pool:
        raw = dict(zip(jobs, pool.map(run, jobs.values())))
    assert raw["單洞"] == raw["刪到剩一個"], "剩一個洞的 DST 要逐位元組相同"
    for name, shape in (("九宮格", TURNED), ("一排三個", ROW)):
        block, start, moves = 0, None, []
        for _, kind, a, b in records(raw[name]):
            block += kind == "change"
            if kind == "jump" and block:
                start = start or a
                end = b
            elif kind == "stitch" and start:
                moves.append([[v/10 + 25 for v in p] for p in (start, end)])
                start = None
        assert len(moves) >= len(shape), (name, len(moves))
        # 第一筆是換色後從填針走到外框起點，由 Ink/Stitch 決定
        bad = [m for m in moves[1:] if through(*m, shape)]
        assert not bad, f"{name}：{len(bad)} 筆跳針橫越洞 {bad[:2]}"
        print(f"      {name}：DST 圈與圈之間 {len(moves)-1} 筆移動，橫越洞 0 筆")
    print("通過  真的匯出 DST：剩一個洞和單洞檔相同，外框跳針不橫越洞")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    format_check()
    outline_check()
    if "--no-dst" not in sys.argv:
        dst_check()
    print("PASS holes")
