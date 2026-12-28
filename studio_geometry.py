"""Interpolating Catmull-Rom splines as cubic Beziers. Coordinates in mm."""

import math


def segments(points):
    extended = [points[0], *points, points[-1]]
    for a, b, c, d in zip(extended, extended[1:], extended[2:], extended[3:]):
        one = [b[i] + (c[i] - a[i]) / 6 for i in (0, 1)]
        two = [c[i] - (d[i] - b[i]) / 6 for i in (0, 1)]
        yield b, one, two, c


def sample(points, smooth):
    if not smooth or len(points) < 3:
        return points
    result = [points[0]]
    for a, b, c, d in segments(points):
        for j in range(1, 25):
            t = j / 24
            q = 1 - t
            result.append(
                [
                    q**3 * a[i]
                    + 3 * q * q * t * b[i]
                    + 3 * q * t * t * c[i]
                    + t**3 * d[i]
                    for i in (0, 1)
                ]
            )
    return result


def path(points, smooth=False):
    def pair(p):
        return ",".join(str(round(x, 6)) for x in p)

    if not smooth or len(points) < 3:
        return "M " + " L ".join(map(pair, points))
    return (
        "M "
        + pair(points[0])
        + "".join(
            " C " + " ".join(map(pair, (b, c, d))) for _, b, c, d in segments(points)
        )
    )


def area2(ring):
    return sum(x * v - y * u for (x, y), (u, v) in edges(ring))


def edges(ring):
    return list(zip(ring, ring[1:] + ring[:1]))


def intersects(a, b, c, d):
    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    return (
        all(
            max(min(a[i], b[i]), min(c[i], d[i]))
            <= min(max(a[i], b[i]), max(c[i], d[i]))
            for i in (0, 1)
        )
        and side(a, b, c) * side(a, b, d) <= 0
        and side(c, d, a) * side(c, d, b) <= 0
    )


def simple(ring):
    if len(ring) < 3 or abs(area2(ring)) < 0.1:
        return False
    lines = edges(ring)
    for i, (a, b) in enumerate(lines):
        if a == b:
            return False
        for j in range(i + 2, len(lines)):
            if i == 0 and j == len(lines) - 1:
                continue
            if intersects(a, b, *lines[j]):
                return False
    return True


def inside(point, ring):
    x, y = point
    return (
        sum(
            (v > y) != (b > y) and x < (a - u) * (y - v) / (b - v) + u
            for (u, v), (a, b) in edges(ring)
        )
        % 2
        == 1
    )


def check_geometry(o):
    k, p = o["kind"], o["points"]
    hole = o.get("hole", [])
    if hole:
        if (
            k not in ("fill", "contour", "circular")
            or not simple(p)
            or not simple(hole)
            or not inside(hole[0], p)
            or any(intersects(*a, *b) for a in edges(p) for b in edges(hole))
        ):
            raise ValueError("孔洞需完整位於簡單填針區內，不可相交或碰邊")
    smooth = o.get("smooth", False)
    if type(smooth) != bool or (
        smooth
        and (
            k in ("fill", "contour", "circular", "ripple")
            or len(p) < (6 if k == "satin" else 3)
        )
    ):
        raise ValueError("平針、三次繡或包針每軌至少三點才可平滑")
    n = len(p) // 2
    rails = [p[:n], p[n:]] if k == "satin" else [p]
    if smooth and any(
        not 0 <= v <= 50
        for rail in rails
        for seg in segments(rail)
        for pt in seg
        for v in pt
    ):
        raise ValueError("曲線控制點超出畫布")
    if k == "satin":
        a, b = [sample(r, smooth) for r in rails]
        widths = [round(math.dist(u, v), 12) for u, v in zip(a, b)]
        if not all(0.4 <= w <= 20 for w in widths) or (
            n > 2 and not simple(a + b[::-1])
        ):
            raise ValueError("兩軌應同向、不可交叉，對應寬度 0.4–20 mm")
        if max(widths) > 10 and not o.get("params", {}).get("split_mm"):
            raise ValueError("平包針超過 10 mm，開啟長針分割即可（上限 20 mm）")


def rails_for(obj):
    pts = obj["points"]
    n = len(pts) // 2
    return [sample(part, obj.get("smooth", False)) for part in (pts[:n], pts[n:])]


def center_length(obj):
    a, b = rails_for(obj)
    mids = [[(x + y) / 2 for x, y in zip(u, v)] for u, v in zip(a, b)]
    return sum(math.dist(u, v) for u, v in zip(mids, mids[1:]))


def spacing_mm(obj):
    if obj.get("cycles"):
        return round(center_length(obj) / obj["cycles"], 6)
    return obj["params"]["spacing"]


def initial_rungs(obj):
    rails = rails_for(obj)

    def at(line, f):
        x = (len(line) - 1) * f
        i = int(x)
        return [a + (b - a) * (x - i) for a, b in zip(line[i], line[i + 1])]

    result = []
    for f in (0.25, 0.5, 0.75):
        u, v = [at(r, f) for r in rails]
        result.append(
            [
                [round(a + 0.35 * (a - b), 5) for a, b in zip(p, q)]
                for p, q in [(u, v), (v, u)]
            ]
        )
    return result


def check_rungs(obj):
    if "cycles" in obj:
        n = obj["cycles"]
        if (
            obj["kind"] != "satin"
            or type(n) != int
            or n < 1
            or not 0.2 <= spacing_mm(obj) <= 3
        ):
            raise ValueError("請調整目標週期數，換算間距須在編輯器 0.2–3 mm 範圍")
    lines = obj.get("rungs", [])
    if not lines:
        return
    if obj["kind"] != "satin" or len(lines) != 3:
        raise ValueError("需三條平包針方向線")
    rails = rails_for(obj)
    for i, (u, v) in enumerate(lines):
        if any(not 0 <= x <= 50 for pt in (u, v) for x in pt) or any(
            intersects(u, v, *line) for line in lines[:i]
        ):
            raise ValueError("方向線不可互交或超界")
        for rail in rails:
            sides = [
                (v[0] - u[0]) * (p[1] - u[1]) - (v[1] - u[1]) * (p[0] - u[0])
                for p in rail
            ]
            signs = [x > 0 for x in sides if abs(x) > 1e-9]
            if (
                sum(a != b for a, b in zip(signs, signs[1:])) != 1
                or not any(intersects(u, v, a, b) for a, b in zip(rail, rail[1:]))
                or inside(u, rails[0] + rails[1][::-1])
                or inside(v, rails[0] + rails[1][::-1])
            ):
                raise ValueError("方向線需伸出雙軌，且只穿越各軌一次")
