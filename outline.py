"""替一件平包針或填針描出貼邊外框，做成平針或三次繡。

產生後就是一般物件，不記來源，原件之後怎麼改都不會連動。
"""

import math

from studio_geometry import closed_band, edge_distance, edges, holes, inside, rails_for

KINDS = ("run", "bean")
SOURCES = ("satin", "fill", "contour", "circular")
TOLERANCE = 0.02  # mm；曲線取樣後省略多餘的點，離原曲線不超過這麼多（DST 一格是 0.1）
WAYS, CLOSEST, CORNERS = 8, 4, 8  # 找路時同時留幾條、各看最近幾個洞、每個洞試幾個角
TOUCH = 0.005  # mm；離洞邊這麼近只算碰到，不算穿過
SEAM = 0.5  # mm；圓環接縫差在這以內就算接上，手點很難剛好重合


def tidy(line):
    """去掉重複點和幾乎在直線上的點，轉角與曲線都留著。"""
    pts = [[round(x, 4), round(y, 4)] for x, y in line]
    pts = [p for i, p in enumerate(pts) if not i or p != pts[i - 1]]
    keep, stack = {0, len(pts) - 1}, [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        (x, y), (u, v) = pts[i], pts[j]
        size = (u - x) ** 2 + (v - y) ** 2
        worst, at = TOLERANCE, None
        for k in range(i + 1, j):
            a, b = pts[k][0] - x, pts[k][1] - y
            t = min(1, max(0, (a * (u - x) + b * (v - y)) / size)) if size else 0
            far = math.hypot(a - t * (u - x), b - t * (v - y))
            if far > worst:
                worst, at = far, k
        if at is not None:
            keep.add(at)
            stack += [(i, at), (at, j)]
    return [pts[i] for i in sorted(keep)]


def wall(line):
    """一個洞：(點列, 左, 上, 右, 下)。先比範圍，大多不必細算。"""
    xs, ys = zip(*line)
    return line, min(xs), min(ys), max(xs), max(ys)


def through(a, b, hole):
    """a 到 b 的直線有沒有從洞裡面穿過；碰到角、沿著邊走不算。"""
    line, left, top, right, bottom = hole
    (x, y), (u, v) = a, b
    if max(x, u) <= left or min(x, u) >= right or max(y, v) <= top or min(y, v) >= bottom:
        return False
    dx, dy = u-x, v-y
    cuts = [0, 1]
    for (p, q), (r, s) in edges(line):
        det = dx*(s-q) - dy*(r-p)
        if det:
            t = ((p-x)*(s-q) - (q-y)*(r-p)) / det
            if 0 < t < 1 and -1e-9 <= ((p-x)*dy - (q-y)*dx) / det <= 1 + 1e-9:
                cuts.append(t)
    cuts.sort()
    for t, w in zip(cuts, cuts[1:]):
        middle = x + dx*(t+w)/2, y + dy*(t+w)/2
        if inside(middle, line) and all(edge_distance(middle, *e) > TOUCH for e in edges(line)):
            return True
    return False


def crossed(a, b, walls):
    """a 到 b 的直線穿過幾個洞。"""
    return sum(through(a, b, hole) for hole in walls)


def nearest(lines, start, walls):
    """(第幾圈, 第幾角)：跳針穿過的洞最少，一樣少就挑最近的。"""
    spots = sorted((math.dist(start, p), i, k) for i, line in enumerate(lines) for k, p in enumerate(line))
    best = None
    for far, i, k in spots:
        count = crossed(start, lines[i][k], walls)
        if best is None or count < best[0]:
            best = count, i, k
        if not count:
            break
    return best[1:]


def near(line, start):
    """從離外框起點最近、中間又不隔著洞的角開始，兩圈之間的跳針才不會橫越洞。"""
    def cost(p):
        path = ([a + (b-a)*k/20 for a, b in zip(start, p)] for k in range(1, 20))
        return any(inside(q, line) for q in path), math.dist(start, p)

    k = min(range(len(line)), key=lambda i: cost(line[i]))
    return line[k:] + line[:k]


def route(lines, start):
    """[(第幾圈, 第幾角)]：從 start 出發描完每一圈的先後。每圈繡完會回到自己的起點。"""
    walls = [wall(line) for line in lines]
    plan, total, spot, left = [], 0, start, list(range(len(lines)))
    while left:
        i, k = nearest([lines[i] for i in left], spot, walls)
        i = left.pop(i)
        total += crossed(spot, lines[i][k], walls)
        spot = lines[i][k]
        plan.append((i, k))
    if not total or len(lines) < 2:
        return plan
    # 每次都挑最近的，可能把自己逼到洞的另一側；同時留幾條路往下試，再挑最好的
    ways, seen = [(0, 0.0, [], start)], {}
    for _ in lines:
        more = []
        for count, far, done, spot in ways:
            rest = [i for i in range(len(lines)) if i not in {j for j, _ in done}]
            rest.sort(key=lambda i: min(math.dist(spot, p) for p in lines[i]))
            for i in rest[:CLOSEST]:
                line = lines[i]
                for k in range(0, len(line), max(1, math.ceil(len(line) / CORNERS))):
                    key = tuple(spot), i, k
                    if key not in seen:
                        seen[key] = crossed(spot, line[k], walls)
                    more.append((count + seen[key], far + math.dist(spot, line[k]), done + [(i, k)], line[k]))
        # 描過同樣幾個洞、停在同一點的，只留最好的一條
        best = {}
        for way in sorted(more):
            best.setdefault((frozenset(j for j, _ in way[2]), tuple(way[3])), way)
        ways = list(best.values())[:WAYS]
    return ways[0][2] if ways[0][0] < total else plan


def rings(obj, hole=False):
    """外框的每一圈；都是閉合的，最後一點等於第一點。"""
    if obj["kind"] not in SOURCES:
        raise ValueError("外框只能從平包針或填針產生")
    if obj["kind"] == "satin":
        a, b = rails_for(obj)
        loop = [r[:-1] + r[:1] for r in (a, b)]
        if all(math.dist(r[0], r[-1]) <= SEAM for r in (a, b)) and closed_band(*loop):
            return [tidy(r) for r in loop]
        return [tidy(a + b[::-1] + a[:1])]  # 左側、尾端、右側反向、頭端
    found = []
    for line in [obj["points"]] + (holes(obj) if hole else []):
        line = line[:-1] if line[0] == line[-1] else line
        if found:
            line = near(line, found[-1][-1])
        found.append(tidy(line + line[:1]))
    lines = holes(obj) if hole else []
    walls = [wall(line) for line in lines]
    if any(crossed(a[-1], b[0], walls) for a, b in zip(found, found[1:])):
        # 照洞的編號描會橫越別的洞，才改照遠近重排
        better = [found[0]] + [tidy(lines[i][k:] + lines[i][:k+1]) for i, k in route(lines, found[0][0])]
        if not any(crossed(a[-1], b[0], walls) for a, b in zip(better, better[1:])):
            found = better  # 找不到完全不橫越的路，就維持原本的先後
    return found


def build(obj, kind, step, color, hole=False):
    """要排在原件後面的新物件。"""
    from studio_core import defaults

    if kind not in KINDS:
        raise ValueError("外框只能用平針或三次繡")
    made = []
    for ring in rings(obj, hole):
        new = dict(kind=kind, color=color, points=ring, params={**defaults(kind), "step": step})
        if color.upper() == obj["color"].upper() and obj.get("thread"):
            new["thread"] = dict(obj["thread"])  # 同色就是同一卷線
        if obj.get("svg_layer"):
            new["svg_layer"] = obj["svg_layer"]
        made.append(new)
    return made
