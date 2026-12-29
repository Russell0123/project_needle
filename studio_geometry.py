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
    if any(a == b for a, b in lines):
        return False
    # 沿較長的方向排序，只比對範圍有重疊的邊；結果和逐對比對相同。
    axis = max((0, 1), key=lambda k: max(p[k] for p in ring) - min(p[k] for p in ring))
    spans = sorted((min(a[axis], b[axis]), max(a[axis], b[axis]), i)
                   for i, (a, b) in enumerate(lines))
    last = len(lines) - 1
    for n, (_, high, i) in enumerate(spans):
        for low, _, j in spans[n + 1:]:
            if low > high:
                break
            if abs(i - j) in (1, last):
                continue
            if intersects(*lines[i], *lines[j]):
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


def closed_band(a, b):
    if len(a) < 4 or a[0] != a[-1] or b[0] != b[-1]:
        return False
    x, y = a[:-1], b[:-1]
    return (simple(x) and simple(y) and area2(x)*area2(y) > 0
            and (inside(x[0], y) or inside(y[0], x))
            and not any(intersects(*s, *t) for s in edges(x) for t in edges(y)))


def holes(obj):
    if "holes" in obj:
        rings = obj["holes"]
        if "hole" in obj or not isinstance(rings, list) or len(rings) < 2:
            raise ValueError("單孔請用 hole，多孔只用 holes，兩者不能混用")
        if len(rings) > 20:
            raise ValueError("每件最多 20 個洞")
        return rings
    return [obj["hole"]] if obj.get("hole") else []


def hole_fields(rings):
    if len(rings) == 1:
        return {"hole": rings[0]}
    return {"holes": rings} if rings else {}


def project_version(objects):
    return 3 if any("holes" in o for o in objects) else 2


def fill_ratio(obj):
    outer = abs(area2(obj["points"]))
    return (outer - sum(abs(area2(h)) for h in holes(obj))) / outer


def edge_distance(pt, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    t = ((pt[0]-a[0])*dx + (pt[1]-a[1])*dy) / (dx*dx + dy*dy)
    t = max(0, min(1, t))
    return math.dist(pt, (a[0]+t*dx, a[1]+t*dy))


def sharp_hole(points):
    """A change of heading of at least 60 degrees, in either direction."""
    for i, (x,y) in enumerate(points):
        a,b = points[i-1],points[(i+1) % len(points)]
        u,v = (x-a[0],y-a[1]),(b[0]-x,b[1]-y)
        scale = math.hypot(*u)*math.hypot(*v)
        if scale and u[0]*v[0]+u[1]*v[1] <= (.5+1e-12)*scale:
            return True
    return False


def hole_spacing_tip(o):
    rings = holes(o)
    for i, ring in enumerate(rings):
        for j, other in enumerate(rings[:i]):
            if any(edge_distance(pt, a, b) < 1.5 - 1e-9
                   for x, y in ((ring, other), (other, ring))
                   for pt in x for a, b in edges(y)):
                return f"第 {j+1}、{i+1} 洞較近，建議間隔 1.5 mm 以上，請試繡確認。"
    return ""


def check_geometry(o):
    k, p = o["kind"], o["points"]
    rings = holes(o)
    for i, hole in enumerate(rings, 1):
        if not isinstance(hole, list) or any(
            not isinstance(pt, (list, tuple)) or len(pt) != 2 or
            not all(type(v) in (int, float) and 0 <= v <= 50 for v in pt)
            for pt in hole
        ):
            raise ValueError(f"第 {i} 個洞的座標無效")
        if (
            k not in ("fill", "contour", "circular")
            or not simple(p)
            or not simple(hole)
            or not inside(hole[0], p)
            or any(intersects(*a, *b) for a in edges(p) for b in edges(hole))
        ):
            raise ValueError(f"第 {i} 個洞須完整放在填針外框內，不能自交或碰邊")
        for j, other in enumerate(rings[:i-1], 1):
            pair = f"第 {j} 和第 {i} 個洞"
            if (inside(hole[0], other) or inside(other[0], hole)
                    or any(intersects(*a, *b) for a in edges(hole) for b in edges(other))):
                raise ValueError(pair + "不能相交、碰邊、重疊或互相包含")
            if any(edge_distance(pt, a, b) < 0.1 - 1e-9
                   for x, y in ((hole, other), (other, hole)) for pt in x for a, b in edges(y)):
                raise ValueError(pair + "太近，請至少隔開 0.1 mm")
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
            n > 2 and not simple(a + b[::-1]) and not closed_band(a, b)
        ):
            raise ValueError("兩軌應同向、不可交叉，對應寬度 0.4–20 mm")
        check_pull_width(o, max(widths))


def check_pull_width(o, width):
    params = o.get("params", {})
    adjusted = round(width + 2 * params.get("pull_mm", 0), 12)
    if adjusted > 20:
        raise ValueError(f"收縮補償後寬度 {adjusted:g} mm 超過 20 mm 上限")
    if adjusted > 10 and not params.get("split_mm"):
        if params.get("pull_mm"):
            raise ValueError("收縮補償後超過 10 mm，開啟長針分割即可")
        raise ValueError("平包針超過 10 mm，開啟長針分割即可，請設為 7（上限 20 mm）")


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


def crossing(u, v, rail, number):
    """Return position on the finite rung, counting a shared vertex once."""
    dx, dy = v[0]-u[0], v[1]-u[1]
    sides = [dx*(y-u[1])-dy*(x-u[0]) for x,y in rail]
    sides = [0 if abs(s)<1e-8 else s for s in sides]
    hits = []
    for i, (a,b) in enumerate(zip(rail,rail[1:])):
        p, q = sides[i:i+2]
        if p*q > 0:
            continue
        if not p and not q:
            if intersects(u,v,a,b):
                raise ValueError(f"第 {number} 條方向線與軌道重疊")
            continue
        if not q and i+1 < len(rail)-1:
            continue
        point = [x+(y-x)*p/(p-q) for x,y in zip(a,b)]
        t = ((point[0]-u[0])*dx+(point[1]-u[1])*dy)/(dx*dx+dy*dy)
        if not 0 <= t <= 1:
            continue
        if not p and i == 0 and rail[0] == rail[-1]:
            continue
        if not p or not q:
            j = i if not p else i+1
            if j in (0,len(rail)-1):
                proper = rail[0] == rail[-1] and sides[-2]*sides[1] < 0
            else:
                proper = sides[j-1]*sides[j+1] < 0
            if not proper:
                raise ValueError(f"第 {number} 條方向線只碰到軌道，沒有跨過兩側")
        hits.append(t)
    if len(hits) != 1 or not 0 < hits[0] < 1:
        raise ValueError(f"第 {number} 條方向線須跨過兩側，各穿越一次")
    return hits[0]


def rung_at(rails, f):
    def point(r):
        t = (len(r)-1)*f
        i = min(int(t), len(r)-2)
        return [x+(y-x)*(t-i) for x,y in zip(r[i],r[i+1])]
    a,b = map(point, rails)
    return [[round(x+.35*(x-y),5) for x,y in zip(p,q)] for p,q in ((a,b),(b,a))]


def pair_rungs(obj):
    rails = rails_for(obj)
    n = len(obj["points"])//2
    closed = closed_band(*rails)
    # Open ends need a small inset so both rails are crossed, not touched.
    return [rung_at(rails, (i if closed else min(n-1-.05,max(.05,i)))/(n-1))
            for i in range(n-int(closed))]


def add_rung(obj):
    rails = rails_for(obj)
    lines = obj.get("rungs", [])
    if len(lines) >= 20:
        raise ValueError("第 21 條超出上限，請先刪除方向線")
    candidates = [rung_at(rails, i/64) for i in sorted(range(1,64), key=lambda i: abs(i-32))]
    def clearance(line):
        return min((math.dist(p,q) for old in lines for p,q in zip(line,old)), default=0)
    candidates.sort(key=clearance, reverse=True)
    for line in candidates:
        try:
            check_rungs(dict(obj, rungs=lines+[line]))
            return lines+[line]
        except ValueError:
            continue
    raise ValueError(f"第 {len(lines)+1} 條找不到可跨過兩側的空位，請先移動方向線")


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
    if obj["kind"] != "satin" or len(lines) > 20:
        raise ValueError("平包針最多 20 條方向線，第 21 條超出上限")
    rails = rails_for(obj)
    for i, line in enumerate(lines, 1):
        if len(line) != 2 or line[0] == line[1] or any(
                len(pt) != 2 or any(not 0 <= x <= 50 for x in pt) for pt in line):
            raise ValueError(f"第 {i} 條方向線端點重合、缺失或超界")
        u,v = line
        for j, other in enumerate(lines[:i-1], 1):
            if intersects(u,v,*other):
                raise ValueError(f"第 {i} 條方向線與第 {j} 條交叉")
        left, right = (crossing(u,v,rail,i) for rail in rails)
        if left >= right:
            raise ValueError(f"第 {i} 條方向線方向顛倒，請從左軌指向右軌")
        if obj.get("params", {}).get("pull_mm"):
            check_pull_width(obj, (right-left)*math.dist(u,v))
