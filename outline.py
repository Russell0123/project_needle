"""替一件平包針或填針描出貼邊外框，做成平針或三次繡。

產生後就是一般物件，不記來源，原件之後怎麼改都不會連動。
"""

import math

from studio_geometry import closed_band, inside, rails_for

KINDS = ("run", "bean")
SOURCES = ("satin", "fill", "contour", "circular")
TOLERANCE = 0.02  # mm；曲線取樣後省略多餘的點，離原曲線不超過這麼多（DST 一格是 0.1）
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


def near(line, start):
    """從離外框起點最近、中間又不隔著洞的角開始，兩圈之間的跳針才不會橫越洞。"""
    def cost(p):
        path = ([a + (b-a)*k/20 for a, b in zip(start, p)] for k in range(1, 20))
        return any(inside(q, line) for q in path), math.dist(start, p)

    k = min(range(len(line)), key=lambda i: cost(line[i]))
    return line[k:] + line[:k]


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
    for line in [obj["points"]] + ([obj["hole"]] if hole and obj.get("hole") else []):
        line = line[:-1] if line[0] == line[-1] else line
        if found:
            line = near(line, found[0][0])
        found.append(tidy(line + line[:1]))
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
