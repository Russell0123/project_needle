"""多個洞的底層：新增、刪除、改點、存檔格式、外框跳針不橫越洞。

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

import nodes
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
        doc = edit(doc, "hole", points=ring, add=True)
    return doc


def edit(doc, op, **args):
    """改一步；確認傳入的沒被動到（復原才回得去），存檔重開也一樣。"""
    raw = json.dumps(doc)
    new = execute(doc, op, **args)
    assert json.dumps(doc) == raw, f"{op} 動到原本的專案，復原會回不去"
    assert validate(json.loads(json.dumps(new))) == new, f"{op} 存檔重開不一樣"
    return new


def rings(doc):
    return holes(doc["objects"][0])


def refused(call, *words):
    try:
        call()
    except ValueError as exc:
        assert all(w in str(exc) for w in words), f"要有 {words}：{exc}"
        return
    raise AssertionError(f"應該擋下：{words}")


def add_check():
    for kind in ("fill", "contour", "circular"):
        doc = fill(A, B, C, kind=kind)
        assert rings(doc) == [A, B, C] and doc["version"] == 3
        less = edit(doc, "hole", hole=2, points=[])
        assert rings(less) == [A, C], "只能少掉中間那個"
        assert rings(doc) == [A, B, C], "復原就是拿回上一份，三個都要在"
        assert rings(edit(less, "hole", points=B, add=True)) == [A, C, B], "新的排最後"
        moved = edit(doc, "hole", hole=2, points=box(22, 20))
        assert rings(moved) == [A, box(22, 20), C]
        assert rings(edit(doc, "hole", hole=3, points=[])) == [A, B]
    # 舊用法：取代唯一的洞、清除
    one = fill(A)
    assert one["version"] == 2 and one["objects"][0]["hole"] == A and "holes" not in one["objects"][0]
    assert rings(edit(one, "hole", points=B)) == [B] and rings(edit(one, "hole", points=[])) == []
    assert rings(edit(one, "hole", hole=1, points=[])) == []
    refused(lambda: edit(doc, "hole", points=B), "請指定要修改的洞")
    refused(lambda: edit(doc, "hole", points=[]), "請指定要修改的洞")
    print("通過  加三個、刪中間那個、復原，其餘不變；舊的單洞用法照舊")


def refuse_check():
    doc = fill(A, B)
    refused(lambda: edit(doc, "hole", points=box(8, 8), add=True), "第 1 和第 3 個洞", "重疊")
    refused(lambda: edit(doc, "hole", points=box(12.05, 6), add=True), "太近")
    refused(lambda: edit(doc, "hole", points=box(45, 20, 4), add=True), "第 3 個洞", "外框內")
    refused(lambda: edit(doc, "hole", points=box(45, 20), add=True), "超出畫布")
    refused(lambda: edit(doc, "hole", points=[[20, 20], [30, 30], [30, 20], [20, 30]], add=True), "自交")
    for points in ([[20, 20]], [[20, 20], [30, 20]]):
        refused(lambda: edit(doc, "hole", points=points, add=True), "至少要點 3 點")
    refused(lambda: edit(doc, "hole", points=[], add=True), "要給形狀")
    for k in (3, -1):
        refused(lambda: edit(doc, "hole", hole=k, points=[]), f"沒有第 {k} 個洞", "有 2 個")
        refused(lambda: edit(doc, "node", hole=k, node=0, point=[20, 20]), f"沒有第 {k} 個洞")
        refused(lambda: edit(doc, "insert", hole=k, pos=0.5), f"沒有第 {k} 個洞")
        refused(lambda: edit(doc, "remove", hole=k, node=0), f"沒有第 {k} 個洞")
    full = fill(*[box(4 + i % 5*9, 4 + i//5*11, 5, 5) for i in range(20)])
    assert len(rings(full)) == 20
    refused(lambda: edit(full, "hole", points=box(4, 47, .5, .5), add=True), "最多 20 個洞")
    for kind in ("run", "satin", "ripple"):
        other = execute(blank(), "add", kind=kind, color="#336699", points=[[5, 5], [5, 40], [9, 5], [9, 40]]
                        if kind == "satin" else box(5, 5, 30, 30))
        refused(lambda: edit(other, "hole", points=A, add=True), "可以挖洞")
    print("通過  重疊、太近、超出外框、自交、點太少、第 21 個、沒有那個洞，都會說明")


def node_check():
    doc = fill(A, B, C)
    outer = doc["objects"][0]["points"]
    for k in (1, 2, 3):
        rest = [r for i, r in enumerate((A, B, C), 1) if i != k]
        old = rings(doc)[k-1]
        spot = [old[0][0] - 1, old[0][1] - 1]
        steps = [("node", dict(node=0, point=spot), [spot, *old[1:]]),
                 ("insert", dict(pos=0.5), [old[0], [old[0][0] + 3, old[0][1]], *old[1:]]),
                 ("remove", dict(node=1), [old[0], *old[2:]])]
        for op, args, want in steps:
            new = edit(doc, op, hole=k, **args)
            assert rings(new)[k-1] == want, (op, k, rings(new))
            assert [r for i, r in enumerate(rings(new), 1) if i != k] == rest, f"{op} 動到別的洞"
            assert new["objects"][0]["points"] == outer, f"{op} 動到外框"
        # 畫面上白點的編號：外框 4 點，之後每洞 4 點
        assert nodes.split(doc["objects"][0], 4*k + 2) == (k, 2)
    assert edit(doc, "node", node=0, point=[3, 3])["objects"][0]["points"][0] == [3, 3]
    one = fill(A)
    assert rings(edit(one, "node", hole=True, node=0, point=[5, 5]))[0][0] == [5, 5], "舊的 hole=True 照用"
    print("通過  拖點、加點、刪點只動指定的洞，外框和其他洞不變")


def format_check():
    for name, want in SVG_BEFORE.items():
        doc = json.loads(Path(name).read_text(encoding="utf8"))
        assert validate(doc) == doc and hashlib.sha256(svg(doc)).hexdigest() == want, name
    old = execute(execute(blank(), "add", kind="fill", color="#336699", points=box(2, 2, 46, 46)), "hole", points=B)
    left = fill(A, B, C)
    left = edit(left, "hole", hole=3, points=[])
    left = edit(left, "hole", hole=1, points=[])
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
    found = outline.rings(fill(*STUCK)["objects"][0], True)
    assert sum(through(a[-1], b[0], STUCK) for a, b in zip(found, found[1:])) == 1, "無解時也只能穿過一次"
    # 隨機四個洞，穿過洞的次數要和逐一試完所有先後與角的最佳結果相同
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
        assert passes(found, shape) == fewest([2, 2], shape), f"第 {turn} 組還有更好的路"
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
    left = edit(edit(fill(A, B, C), "hole", hole=3, points=[]), "hole", hole=1, points=[])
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
    add_check()
    refuse_check()
    node_check()
    format_check()
    outline_check()
    if "--no-dst" not in sys.argv:
        dst_check()
    print("PASS holes")
