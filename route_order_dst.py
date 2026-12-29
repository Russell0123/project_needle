"""順序建議的 DST 實測：改前改後各匯出一次，比移動、針數，並確認沒有把上面的蓋到下面。

    python -B -X utf8 route_order_dst.py [專案.json ...] [--jobs 1]

不給專案就跑自製圖形。不開視窗。列出每一份，變差的標「變差」。
"""

import json
import math
import random
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path

from PIL import Image, ImageDraw

from dst_audit import records
from hole_jump_audit import trim_candidate
from ink.export import export
from outline import SOURCES, rings
from route_order import JUMP, Plan, along, apply, closest, suggest
from studio_core import find_cli, render, svg, validate
from studio_geometry import holes

SCALE = 10  # 每 mm 幾格
THREAD = 4  # 格；線寬 0.4 mm
BARE = 12  # 格；範圍內離線超過 0.6 mm 才算露底，線列錯開不算


def moves(raw):
    """物件間的移動：連續跳針算一次，扣掉要求剪線的小來回。開頭定位另計，不列入。"""
    found = dict(jumps=0, cuts=0, jump_mm=0.0, color_changes=0, trims=0, stitches=0, records=0)
    trail, change, sewn = [], False, False
    for event in [*records(raw), None]:
        if event and event[1] == "jump":
            trail.append(event)
            continue
        if event and event[1] == "change":
            found["color_changes"] += 1
            change = True
            continue
        if sewn and trail:
            far = math.dist(trail[0][2], trail[-1][3]) / 10
            found["records"] += len(trail)
            if trim_candidate(trail[:3]) == "short_return":
                found["trims"] += 1
            if event and far > 0.05:
                found["jumps"] += 1
                found["jump_mm"] += far
                found["cuts"] += not change  # 同色中間的線頭，要剪
        if event:
            found["stitches"] += 1
            sewn = True
        trail, change = [], False
    found["jump_mm"] = round(found["jump_mm"], 1)
    return found


def official(doc):
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "out"
        render(doc, out)
        audit = json.loads((out / "audit.json").read_text(encoding="utf8"))
        found = moves((out / "design.dst").read_bytes())
    # 換色時線一定會剪，所以要剪的總數是換色加同色中間
    return dict(found, ends=found["cuts"] + found["color_changes"],
                hole=audit["hole_preflight"], hole_hits=len(audit["hole_blockers"]))


def separate(doc, order):
    """每件給不同顏色、原點固定，回傳 {原本的編號: 落針}，順序就是繡的順序。"""
    doc = deepcopy(doc)
    for x, obj in zip(order, doc["objects"]):
        obj["color"] = f"#{x+1:06x}"
        obj.pop("thread", None)
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "design.svg"
        source.write_bytes(svg(validate(doc), origin=True))
        export(source, Path(tmp) / "out", find_cli())
        listed = (Path(tmp) / "out/threads.txt").read_text(encoding="utf8").split("Thread Used")[0]
        events = list(records((Path(tmp) / "out/design.dst").read_bytes()))
    ids = [int(c, 16) - 1 for c in re.findall("#([0-9a-fA-F]{6})", listed)]
    assert ids == list(order), f"DST 的順序 {ids} 和建議 {order} 不同"
    parts, block = {x: [] for x in ids}, 0
    for _, kind, _, spot in events:
        block += kind == "change"
        if kind == "stitch":
            parts[ids[block]].append(spot)
    return parts


def bridges():
    """短連接線真的會繡出來：兩件紅色疊在藍色上，量空隙裡有沒有紅線。"""
    from route_order_check import pair

    def sewn(doc, order, gap):
        doc = dict(deepcopy(doc), objects=[doc["objects"][x] for x in order])
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "design.svg"
            source.write_bytes(svg(validate(doc), origin=True))
            export(source, Path(tmp) / "out", find_cli())
            events = list(records((Path(tmp) / "out/design.dst").read_bytes()))
        block, found = 0, False
        for _, kind, (x, y), (u, v) in events:
            block += kind == "change"
            middle = 12 + gap / 2
            found |= (block == 1 and kind == "stitch" and min(x, u) / 10 + 25 < middle < max(x, u) / 10 + 25
                      and 7 < (y + v) / 20 + 25 < 14)
        return found

    result = [sewn(pair(), (0, 1, 2, 3), 2), sewn(pair(), (0, 1, 3, 2), 2), sewn(pair(3.5), (0, 1, 3, 2), 3.5)]
    print(f"空隙裡的紅線：中間隔著別件 {result[0]}、相距 2 mm 接著繡 {result[1]}、相距 3.5 mm 接著繡 {result[2]}")
    return result == [False, True, False]


ENDS = ("fill", "contour", "circular", "satin", "ripple", "manual", "zigzag", "run", "bean")


def scatter(rnd):
    """四個角落各放兩件靠得很近的同色物件，針法、形狀、角度都隨機。"""
    from route_order_check import RED, box, design

    def turn(points, x, y):
        a = rnd.uniform(0, math.tau)
        return [[round(x + u*math.cos(a) - v*math.sin(a), 2), round(y + u*math.sin(a) + v*math.cos(a), 2)] for u, v in points]

    def shape(kind, x, y):
        if kind in ("fill", "contour", "circular"):
            n, r = rnd.choice((3, 4, 5, 6)), rnd.uniform(2.8, 4.5)
            return turn([(r*math.cos(k*math.tau/n), r*math.sin(k*math.tau/n)) for k in range(n)], x, y)
        w = rnd.uniform(1, 2.5)
        return turn({"satin": [(-w, -4), (-w, 4), (w, -4), (w, 4)], "ripple": box(-3, -3, 2*w + 2, 6),
                     "manual": [(-3, 0), (-1, 2), (1, 0), (3, 2)]}.get(kind, [(-3, -2), (1, -1), (3, 3)]), x, y)

    items = []
    for x, y in ((12, 12), (38, 12), (12, 38), (38, 38)):
        a, d = rnd.uniform(0, math.tau), rnd.uniform(3, 5.2)
        for side in (-1, 1):
            kind = rnd.choice(ENDS)
            items.append((kind, RED, shape(kind, *(min(44, max(6, c + side*d*f(a))) for c, f in ((x, math.cos), (y, math.sin))))))
    doc = design(*items)
    for obj in doc["objects"]:
        if obj["kind"] == "zigzag":
            obj["params"]["width"] = rnd.choice((1, 2, 3, 5))
    return validate(doc)


def ends(count, seed=1):
    """真 DST 的末針到下一件首針，會露出來的，模型是不是都有算到。"""
    from route_order_check import BLUE, box, design

    rnd = random.Random(seed)
    base = design(("fill", BLUE, box(0, 0, 50, 50)))["objects"]
    found, missed = dict(露出且算到=0, 沒露出=0, 沒露出但保守算到=0, 跳過=0), []
    for _ in range(count):
        try:
            doc = scatter(rnd)
            real = separate(doc, range(8))
        except (ValueError, RuntimeError):  # 隨機形狀不合格
            found["跳過"] += 1
            continue
        for i in range(0, 8, 2):
            p, q = ((x/10 + 25, y/10 + 25) for x, y in (real[i][-1], real[i+1][0]))
            pair = Plan(dict(doc, objects=base + doc["objects"][i:i+2]))
            both = pair.shapes[1:]
            shown = 0.1 < math.dist(p, q) < JUMP - 0.05 and any(  # 離兩件都超過 0.3 mm 才算露出
                not any(x.under(s, True) or min(math.dist(s, closest(s, *e)) for e in x.lines) <= 0.3 for x in both)
                for s in along(p, q, 0.1))
            said = pair.exposed([0, 1, 2]) == [(1, 2)]
            if shown and not said:
                missed.append(([o["kind"] for o in doc["objects"][i:i+2]], p, q))
            else:
                found["露出且算到" if shown else "沒露出但保守算到" if said else "沒露出"] += 1
    print(f"首末針實測：{found}，漏掉 {len(missed)}", *missed, sep="\n")
    return not missed and found["露出且算到"] > 0


def cover(needles, width=THREAD):
    """這件的線蓋到哪些格。"""
    image = Image.new("1", (50*SCALE, 50*SCALE))
    spots = [((x+250) * SCALE/10, (y+250) * SCALE/10) for x, y in needles]
    ImageDraw.Draw(image).line(spots, fill=1, width=width)
    return {i for i, on in enumerate(image.getdata()) if on}


def inner(obj):
    """這件應該蓋滿的範圍；線條和波紋沒有要蓋滿，回傳空的。"""
    image = Image.new("1", (50*SCALE, 50*SCALE))
    if obj["kind"] in SOURCES:
        draw = ImageDraw.Draw(image)
        loops = rings(obj)
        if len(loops) > 1:  # 一整圈的平包針，中間是空的
            loops.sort(key=lambda r: max(x for x, _ in r) - min(x for x, _ in r), reverse=True)
        for k, ring in enumerate([*loops, *holes(obj)]):
            draw.polygon([(x*SCALE, y*SCALE) for x, y in ring], fill=int(not k))
    return {i for i, on in enumerate(image.getdata()) if on}


def compare(before, after, objects):
    """(每件變化, 上下翻轉)。兩件前後都蓋到同一格，誰在上面不能變。"""
    one = {x: cover(p) for x, p in before.items()}
    two = {x: cover(p) for x, p in after.items()}
    parts = []
    for x in sorted(before):
        shape = inner(objects[x])
        bare = [round(len(shape - cover(p[x], BARE)) / SCALE**2, 2) for p in (before, after)]
        same = len(one[x] & two[x]) / max(1, len(one[x] | two[x]))
        exact = before[x] == after[x] or before[x] == after[x][::-1]
        parts.append(dict(object=x + 1, stitches=(len(before[x]), len(after[x])), exact=exact, cover=round(same, 4),
                          bare=bare))
    rank_one, rank_two = ({x: k for k, x in enumerate(p)} for p in (before, after))
    flips = []
    for a in one:
        for b in one:
            if rank_one[a] < rank_one[b] and rank_two[a] > rank_two[b]:
                shared = one[a] & one[b] & two[a] & two[b]
                if shared:
                    flips.append((a + 1, b + 1, len(shared) / SCALE**2))
    return parts, flips


def worse(old, new):
    names = dict(jumps="跳針", ends="剪線總數", jump_mm="移動距離", color_changes="換色", trims="剪線要求", hole="孔洞檢查", hole_hits="孔洞問題")
    slack = dict(jump_mm=0.5)  # DST 一格 0.1 mm，加上置中取整
    ranks = ["not_applicable", "no_crossings_detected", "overlay_only", "review_jumps", "blocked"]
    return [name for key, name in names.items()
            if (ranks.index(new[key]) > ranks.index(old[key]) if key == "hole" else new[key] > old[key] + slack.get(key, 0))]


def test(name, doc):
    doc = validate(doc)
    plan = suggest(doc)
    old = official(doc)
    if not plan["changed"]:
        return dict(name=name, changed=False, before=old, after=old, worse=[], parts=[], flips=[], plan=plan)
    changed = apply(doc, plan)
    new = official(changed)
    parts, flips = compare(
        separate(doc, range(len(doc["objects"]))), separate(changed, plan["order"]), doc["objects"])
    return dict(name=name, changed=True, before=old, after=new, worse=worse(old, new) + [f"第 {p['object']} 件露底" for p in parts if p["bare"][1] > p["bare"][0] + 0.05],
                parts=parts, flips=flips, plan=plan)


def show(r):
    old, new = r["before"], r["after"]
    guess = f"（估 {r['plan']['before']['jump_mm']:.1f}→{r['plan']['after']['jump_mm']:.1f}）"
    print(f"{r['name']}：{'改' if r['changed'] else '維持'}｜移動 {old['jump_mm']}→{new['jump_mm']} mm{guess}"
          f"｜跳針 {old['jumps']}→{new['jumps']}｜剪線總數 {old['ends']}→{new['ends']}（同色中間 {old['cuts']}→{new['cuts']}）"
          f"｜剪線要求 {old['trims']}→{new['trims']}｜換色 {old['color_changes']}→{new['color_changes']}"
          f"｜針數 {old['stitches']}→{new['stitches']}｜孔洞 {old['hole']} {old['hole_hits']}→{new['hole']} {new['hole_hits']}"
          + (f"｜變差：{'、'.join(r['worse'])}" if r["worse"] else ""))
    for p in r["parts"]:
        if not p["exact"]:
            print(f"    第 {p['object']} 件走法不同：{p['stitches'][0]}→{p['stitches'][1]} 針，覆蓋相同 {p['cover']:.1%}，"
                  f"露底 {p['bare'][0]}→{p['bare'][1]} mm²")
    for a, b, area in r["flips"]:
        print(f"    上下翻轉：第 {a}、{b} 件，{area:.2f} mm²")
    sys.stdout.flush()


def main():
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("projects", nargs="*", type=Path)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--ends", type=int, metavar="份數", help="只量隨機圖形的首末針，每份四對")
    parser.add_argument("--seed", type=int, default=1)
    opt = parser.parse_args()
    if opt.ends:
        return not ends(opt.ends, opt.seed)
    if opt.projects:
        jobs = [(str(p), json.loads(p.read_text(encoding="utf8"))) for p in opt.projects]
    else:
        from route_order_check import frames

        jobs = frames()
    bad = []
    with ThreadPoolExecutor(opt.jobs) as pool:
        for r in pool.map(lambda job: test(*job), jobs):
            show(r)
            if r["worse"] or r["flips"]:
                bad.append(r["name"])
    if not opt.projects and not bridges():
        bad.append("短連接線")
    print(f"{len(jobs)} 份，變差或翻轉 {len(bad)} 份：{'、'.join(bad) or '無'}")
    return bool(bad)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
