"""物件順序建議：該省的有省、疊放順序不變、使用者設過的不動。

    python -B -X utf8 route_order_check.py

只檢查估算，不產 DST。
"""

import itertools
import json
import math
import random
from copy import deepcopy

from route_order import NUMBERS, Plan, apply, explain, moved, rank, suggest
from studio_core import blank, execute, validate

RED, BLUE = "#cc3344", "#2244aa"


def box(x, y, w=5, h=5):
    return [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]


def design(*items):
    doc = blank()
    for kind, color, points, *more in items:
        doc = execute(doc, "add", kind=kind, color=color, points=points)
        if more:
            doc["objects"][-1].update(deepcopy(more[0]))
    return validate(doc)


def check(name, doc):
    """每份都要成立的事。"""
    raw = json.dumps(doc)
    plan = suggest(doc)
    assert json.dumps(doc) == raw, f"{name}：原檔被改了"
    assert suggest(doc) == plan, f"{name}：同樣輸入結果不同"
    assert sorted(plan["order"]) == list(range(len(doc["objects"]))), f"{name}：物件有缺漏"
    assert all(plan["after"][k] <= plan["before"][k] for k in NUMBERS), f"{name}：有數字變差"
    new = apply(doc, plan)
    for step, obj in zip(plan["objects"], new["objects"]):
        old = deepcopy(doc["objects"][step["object"]])
        if step["reverse"]:
            assert not old.get("commands"), f"{name}：反轉了使用者設過的物件"
            old["points"].reverse()
        assert obj == old, f"{name}：除了順序和方向，物件內容變了"
    if not plan["changed"]:
        assert new == doc, f"{name}：說不改卻不同"
    print(f"{name}：換色 {plan['before']['color_changes']}→{plan['after']['color_changes']}，"
          f"跳針 {plan['before']['jumps']}→{plan['after']['jumps']}，"
          f"總長 {plan['before']['jump_mm']:.1f}→{plan['after']['jump_mm']:.1f} mm")
    return plan


def keeps(plan, *pairs):
    place = {x: k for k, x in enumerate(plan["order"])}
    return all(place[a] < place[b] for a, b in pairs)


# 1 分散小件：同色五格，原順序來回跑
scattered = design(*[("fill", RED, box(x, 20)) for x in (2, 38, 11, 29, 20)])
plan = check("分散小件", scattered)
assert plan["order"] in ([0, 2, 4, 3, 1], [1, 3, 4, 2, 0]) and plan["after"]["jump_mm"] == 16, plan
# 五件可以全部試一遍，建議必須就是最短的
spots = [2, 38, 11, 29, 20]
shortest = min(sum(abs(spots[a] - spots[b]) - 5 for a, b in zip(p, p[1:])) for p in itertools.permutations(range(5)))
assert plan["after"]["jump_mm"] == shortest

# 2 重疊疊色：紅、藍、紅疊在一起，旁邊另有紅、藍。合併同色很誘人，但疊放不可動
stack = design(
    ("fill", RED, box(5, 5, 12, 12)),
    ("fill", BLUE, box(7, 7, 8, 8)),
    ("fill", RED, box(9, 9, 4, 4)),
    ("run", RED, box(5, 5, 12, 12) + [[5, 5]]),  # 最底層的外框
    ("fill", BLUE, box(35, 5)),
    ("fill", RED, box(35, 20)),
)
plan = check("重疊疊色", stack)
assert plan["locked"] == [list(p) for p in itertools.combinations(range(4), 2)], plan["locked"]
assert keeps(plan, *itertools.combinations(range(4), 2)), plan["order"]
assert plan["changed"], "旁邊的兩件應該有得省"

# 3 同色分兩群：紅藍交錯，合併後只換一次色
groups = design(*[("fill", c, box(x, y)) for c, x, y in (
    (RED, 2, 2), (BLUE, 40, 40), (RED, 10, 2), (BLUE, 32, 40))])
plan = check("同色分兩群", groups)
assert plan["before"]["color_changes"] == 3 and plan["after"]["color_changes"] == 1

# 同一個紅色但指定不同色號，是兩卷線，不可排在一起
two_spools = deepcopy(groups)
for i, code in ((0, "A1"), (2, "B2")):
    two_spools["objects"][i]["thread"] = {"code": code}
plan = check("同色不同卷", validate(two_spools))
order = plan["order"]
assert abs(order.index(0) - order.index(2)) > 1

# 4 邊緣：貼邊、圍住、在洞裡
near = design(("fill", RED, box(5, 5)), ("fill", BLUE, box(10.4, 5)), ("fill", RED, box(10.4, 11)))
assert suggest(near)["locked"] == [[0, 1]], "0.4 mm 算貼邊，0.6 mm 不算"
frame = design(("fill", BLUE, box(20, 20)), ("run", RED, box(10, 10, 25, 25) + [[10, 10]]))
assert suggest(frame)["locked"] == [[0, 1]], "外框圍住裡面的物件，順序要保留"
ring = design(("fill", RED, box(5, 5, 30, 30)), ("fill", BLUE, box(18, 18, 4, 4)))
assert suggest(ring)["locked"] == [[0, 1]]
ring = execute(ring, "holes", index=0, holes=[box(12, 12, 16, 16)])
assert suggest(ring)["locked"] == [], "完全在洞裡就沒有疊到"
wide = design(("zigzag", RED, [[5, 10], [20, 10]]), ("run", BLUE, [[5, 11.4], [20, 11.4]]))
assert suggest(wide)["locked"] == [[0, 1]], "鋸齒要算寬度"

# 5 使用者設過的起收點與剪線：不反轉、不改
pinned = design(
    ("run", RED, [[5, 5], [15, 5]]),
    ("run", RED, [[30, 5], [18, 5]], {"commands": {"trim": True}}),
    ("fill", RED, box(33, 5), {"commands": {"start": 2, "end": 0, "trim": True}}),
)
plan = check("使用者設過", pinned)
step = next(s for s in plan["objects"] if s["object"] == 2)
assert step["start"] == [38, 10] and step["end"] == [33, 5] and step["fixed"] == ["start", "end"]
TRIM = {"commands": {"trim": True}}
line = design(
    ("run", RED, [[2, 5], [10, 5]], TRIM),
    ("run", RED, [[30, 5], [12, 5]], TRIM),  # 畫反了，但使用者設過剪線
    ("run", RED, [[32, 5], [45, 5]], TRIM),
)
plan = check("反向但設過剪線", line)
assert not any(s["reverse"] for s in plan["objects"])
del line["objects"][1]["commands"]
plan = check("反向且沒設過", line)
assert [s["object"] for s in plan["objects"] if s["reverse"]] == [1] and plan["after"]["jumps"] == 0

# 6 不用改的
for name, doc in (
    ("空白", blank()),
    ("單件", design(("fill", RED, box(5, 5)))),
    ("已經最好", design(*[("fill", RED, box(x, 20)) for x in (2, 11, 20, 29, 38)])),
):
    assert not check(name, doc)["changed"], name

# 7 隨機六件，和逐一試過 720 種順序的最佳結果相同（這幾組只靠「就近接」找不到）
for seed in (1, 5, 11, 12):
    rnd = random.Random(seed)
    doc = design(*[
        ("fill", color, box(x, y, 4, 4))
        for x, y, color in ((rnd.randrange(44), rnd.randrange(44), rnd.choice([RED, BLUE])) for _ in range(6))
    ])
    plan = check(f"隨機 {seed}", doc)
    every = Plan(doc)
    best = min(rank(every.report(list(o))[0], plan["before"])
               for o in itertools.permutations(range(6)) if every.allowed(o))
    assert rank(plan["after"], plan["before"]) == best, f"隨機 {seed}：還有更好的順序"

# 8 有洞：洞裡、洞外都有小件，移動不可多跨洞
holed = design(
    ("fill", RED, box(12, 12, 24, 24)), ("fill", BLUE, box(40, 20)), ("fill", BLUE, box(21, 21)),
    ("fill", RED, box(3, 20)), ("fill", BLUE, box(40, 30)),
)
holed = execute(holed, "holes", index=0, holes=[box(17, 17, 14, 14)])
plan = check("有洞", holed)
assert plan["changed"] and plan["locked"] == []


# 8b 兩件紅色疊在藍色上、相距 2 mm，中間不會跳針，直接接著繡就會露出一條紅線
def pair(gap=2, base=BLUE, *more):
    return design(("fill", base, box(5, 5, 20, 12)), ("fill", RED, box(7, 8)),
                  ("fill", RED, box(40, 40)), ("fill", RED, box(12 + gap, 8)), *more)


plan = check("會露出連接線", pair())
assert not plan["changed"] and plan["exposed"] == 1 and plan["after"] == plan["before"], plan
assert "多出 1 條連接線" in explain(pair(), plan)
assert Plan(pair()).exposed([0, 1, 3, 2]) == [(1, 3)] and Plan(pair()).exposed([0, 1, 2, 3]) == []
for name, doc in (
    ("相距 3 mm 會跳針", pair(3)),
    ("底下是布", design(*[("fill", RED, box(*at)) for at in ((7, 8), (40, 40), (14, 8))])),
    ("底下同色", pair(base=RED)),
    ("後來被蓋住", pair(2, BLUE, ("fill", BLUE, box(11, 7, 4, 7)))),
):
    plan = check(name, doc)
    assert plan["changed"] and plan["exposed"] == 0, (name, plan)
    one, two = (plan["order"].index(next(i for i, o in enumerate(doc["objects"])
                                         if o["color"] == RED and o["points"][0] == [x, 8])) for x in (7, 15 if "3 mm" in name else 14))
    assert abs(one - two) == 1, name
# 壓過一條藍色細線也算
thin = design(("run", BLUE, [[13, 2], [13, 20]]), ("fill", RED, box(7, 8)), ("fill", RED, box(40, 40)), ("fill", RED, box(14, 8)))
assert Plan(thin).exposed([0, 1, 3, 2]) == [(1, 3)] and Plan(thin).exposed([1, 3, 2, 0]) == []
# 藍底上先墊一塊紅的，紅線壓在紅上看不到：要看最上面那一件
padded = design(("fill", BLUE, box(5, 5, 20, 12)), ("fill", RED, box(11, 7, 4, 7)), ("fill", RED, box(7, 8)), ("fill", RED, box(14, 8)))
assert Plan(padded).exposed([0, 1, 2, 3]) == []
# 鋸齒的寬度只在兩側，頭尾外面沒有線：從末端接出去的線看得到
for width, gap in ((3, 1.5), (2, 1.1), (6, 2.8)):
    tail = design(("fill", BLUE, box(3, 3, 44, 44)), ("zigzag", RED, [[14, 8], [14, 18]]),
                  ("fill", "#22aa44", box(34, 30, 8, 8)), ("fill", RED, box(11, 18 + gap, 6, 8)))
    tail["objects"][1]["params"]["width"] = width
    plan = check(f"鋸齒寬 {width} 相距 {gap}", validate(tail))
    assert not plan["changed"] and plan["exposed"] == 1, plan
    assert Plan(tail).exposed([0, 1, 3, 2]) == [(1, 3)]
# 鋸齒的針在兩側，不在中線：中線算起來超過 3 mm 會跳針，側邊其實只有 1.8 mm
aside = design(("fill", BLUE, box(3, 3, 44, 44)), ("zigzag", RED, [[14, 8], [14, 18]]), ("fill", RED, box(18, 19.5, 6, 8)))
aside["objects"][1]["params"]["width"] = 6
assert Plan(aside).link(1, False, 2, False)[0][1] == 1 and Plan(aside).exposed([0, 1, 2]) == [(1, 2)]
# 自動收針不一定停在最近的地方：最近處有紅色墊著，別處沒有，還是可能露出來
for kind in ("contour", "circular", "fill", "satin"):
    points = [[7, 8], [7, 28], [12, 8], [12, 28]] if kind == "satin" else [[7, 8], [12, 8], [12, 28], [7, 28]]
    part = design(("fill", BLUE, box(3, 3, 44, 44)), ("fill", RED, box(11, 7, 4, 14)),
                  (kind, RED, points), ("fill", RED, box(14, 8, 5, 20)))
    assert (2, 3) in Plan(part).exposed([0, 1, 2, 3]), kind
# 起針：填針固定從離上一針最近的邊開始，平包針不一定
for kind, points, want in (("fill", [[16, 8], [21, 8], [21, 28], [16, 28]], []),
                           ("satin", [[16, 8], [16, 28], [21, 8], [21, 28]], [(2, 3)])):
    begin = design(("fill", BLUE, box(3, 3, 44, 44)), ("fill", RED, box(12, 16.5, 5, 3)),
                   ("run", RED, [[14, 17], [14, 18]]), (kind, RED, points))
    assert Plan(begin).exposed([0, 1, 2, 3])[-1:] == want, kind
# 差一點點才 3 mm 也要算到，不受每 0.5 mm 取一點影響
close = design(("fill", BLUE, box(3, 3, 44, 44)), ("fill", RED, box(7, 8, 5, 20)), ("run", RED, [[14.995, 18.25], [20, 18.25]]))
assert Plan(close).exposed([0, 1, 2]) == [(1, 2)]
# 收縮補償往外繡，實際更近
pulled = design(("fill", BLUE, box(3, 3, 44, 44)), ("satin", RED, [[7, 8], [7, 28], [12, 8], [12, 28]]), ("run", RED, [[15.3, 8], [15.3, 28]]))
assert Plan(pulled).exposed([0, 1, 2]) == []
pulled["objects"][1]["params"]["pull_mm"] = 0.5
assert Plan(pulled).exposed([0, 1, 2]) == [(1, 2)]
# 波紋停在最裡面那一圈，離中心有一點距離
spiral = Plan(design(("ripple", RED, [[12, 14], [28, 14], [28, 20], [18, 20], [18, 30], [12, 30]]))).shapes[0]
assert max(math.dist(spiral.end[0][0], p) for p in spiral.last) > 0.61, "真 DST 量到差 0.61 mm"
# 只是圍成一圈、中間空的，蓋不住裡面的連接線
RINGS = {
    "平針圈": ("run", box(8, 8, 20, 20) + [[8, 8]]),
    "逐針圈": ("manual", box(8, 8, 20, 20)),
    "平包針圈": ("satin", [[8, 8], [28, 8], [28, 28], [8, 28], [8, 8], [10, 10], [26, 10], [26, 26], [10, 26], [10, 10]]),
}
for name, (kind, points) in RINGS.items():
    hoop = design(("fill", BLUE, box(3, 3, 44, 44)), (kind, RED, points),
                  ("fill", RED, box(12, 12)), ("fill", RED, box(19, 12)))
    assert Plan(hoop).exposed([0, 1, 2, 3])[-1:] == [(2, 3)], (name, Plan(hoop).exposed([0, 1, 2, 3]))
# 鋸齒兩側蓋得到的地方，線還是看不到；轉角外側不保證蓋得到
zig = Plan(design(("zigzag", RED, [[10, 10], [20, 10], [20, 20]]))).shapes[0]
side = zig.reach
assert zig.under((15, 10 - side), True) and zig.under((10, 10 - side), True)
assert not zig.under((10 - side, 10), False) and not zig.under((20, 20 + side), False)
corner = (20 + side * .6, 10 - side * .6)
assert zig.under(corner, False) and not zig.under(corner, True)
# 原本就露出一條，新順序沒有更多，就可以建議
already = pair(2, BLUE, ("fill", RED, box(2, 40)), ("fill", RED, box(30, 40)))
already = execute(already, "order", index=3, to=2)
plan = check("原本就露出", already)
assert len(Plan(already).exposed(list(range(6)))) == 1 and plan["changed"] and plan["exposed"] == 0, plan

# 原本就相鄰，但其中一件反過來繡，接點就換了位置，算新露出的（督導用真 DST 量到露線 0→1.6 mm）
GREEN = "#229955"
flipped = design(
    ("contour", RED, box(16.7, 11.6, 5.7, 21)), ("fill", BLUE, box(8.6, 24.4, 9.3, 16.8)),
    ("run", GREEN, [[31.9, 36], [37.1, 48]]), ("zigzag", BLUE, [[38.4, 31.5], [48, 32.1]]),
    ("run", RED, [[36.5, 22.8], [48, 24.9]]), ("fill", GREEN, box(16.2, 2.7, 14.4, 20.8)),
    ("run", GREEN, [[15, 24.8], [21.7, 26.3]]), ("fill", RED, box(30.9, 13.5, 14.5, 18.4)),
    ("fill", RED, box(8.2, 8.2, 7.6, 17.4)))
plan = check("相鄰但反過來繡", flipped)
assert not plan["changed"] and plan["exposed"] == 1, plan

# 接法完全沒變才算原本就有：方向、前一件、附近物件的先後，變一項就不算
joints = Plan(design(("run", RED, [[2, 2], [6, 2]]), ("contour", RED, box(10, 10)), ("contour", RED, box(17, 10)),
                     ("run", RED, [[24, 10], [24, 15]]), ("run", BLUE, [[16, 5], [16, 20]]), ("fill", BLUE, box(40, 40))))
same = joints.joint([0, 1, 2, 3, 4, 5], (1, 2))
assert joints.joint([0, 1, 2, 3, 5, 4], (1, 2)) == same and joints.joint([5, 0, 1, 2, 3, 4], (1, 2)) == same
assert joints.joint([3, 1, 2, 0, 4, 5], (1, 2)) != same, "自動收針跟著前一件走"
assert joints.joint([0, 1, 2, 3, 4, 5], (1, 2), {0}) != same, "前一件反轉"
assert joints.joint([4, 0, 1, 2, 3, 5], (1, 2)) != same, "附近的藍線改到前面"
assert joints.joint([0, 1, 2, 3, 4, 5], (2, 3)) != joints.joint([0, 1, 2, 3, 4, 5], (2, 3), {3}), "後一件反轉"
assert joints.joint([0, 1, 2, 3, 4, 5], (2, 3)) != joints.joint([3, 1, 2, 0, 4, 5], (2, 0))
assert joints.joint([0, 1, 2, 3, 4, 5], (2, 3)) != joints.joint([1, 0, 2, 3, 4, 5], (2, 3)), "隔著自動起收點往前看"

# 8c 給使用者看的說明
plan = suggest(scattered)
words = explain(scattered, plan)
assert f"少 {plan['before']['jump_mm'] - plan['after']['jump_mm']:.1f} mm" in words and "Ctrl+Z" in words, words
place = {x: k for k, x in enumerate(plan["order"])}
stay = [x for x in plan["order"] if x not in moved(plan)]
assert stay == sorted(stay) and moved(plan)
assert all(f"第 {x+1} 件改成第 {place[x]+1} 件" in words for x in moved(plan)), words
assert "從另一頭開始繡" in explain(line, suggest(line))
assert explain(blank(), suggest(blank())).startswith("沒有更好的順序")

# 9 實測工具本身：蓋錯上下、露底都要認得出來（假針路，不產 DST）
from route_order_dst import compare

rows = {x: [p for y in range(lo, hi, 4) for p in ((lo, y), (hi, y))] for x, lo, hi in ((0, -100, 0), (1, -50, 50))}
flat = [dict(kind="fill", points=box(15, 15, 10, 10)), dict(kind="fill", points=box(20, 20, 10, 10))]
assert compare(rows, rows, flat)[1] == []
turned = compare(rows, {1: rows[1], 0: rows[0]}, flat)[1]
assert [f[:2] for f in turned] == [(1, 2)] and 20 < turned[0][2] < 30, turned
half = compare(rows, {0: rows[0][:len(rows[0]) // 2], 1: rows[1]}, flat)[0]
assert half[0]["bare"][0] < 1 and half[0]["bare"][1] > 30 and half[1]["bare"][1] < 1, half


def frames():
    """給 route_order_dst.py 真的匯出來量。"""
    return [("分散小件", scattered), ("重疊疊色", stack), ("同色分兩群", groups), ("有洞", holed),
            ("單件", design(("fill", RED, box(5, 5)))),
            ("已經最好", design(*[("fill", RED, box(x, 20)) for x in (2, 11, 20, 29, 38)])),
            ("使用者設過", pinned)]


print("PASS route_order")
