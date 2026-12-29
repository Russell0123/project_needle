"""Bounded corner repairs in Studio DST coordinates (0.1 mm, Y down)."""

from fractions import Fraction
from itertools import product
from math import ceil, dist, floor

from dst_audit import records
from pn03.needle import record
from route_audit import interior, penetrates
from studio_geometry import holes, edges, intersects


def ring(points):
    return [tuple(Fraction(str(round(v, 6))) * 10 - 250 for v in p) for p in points]


def corner(obj, a, b, bounds):
    hole, outer = ring(holes(obj)[obj.get("repair_index", 0)]), ring(obj["points"])
    if interior(a, hole) or interior(b, hole):
        raise ValueError("原端點在孔內")
    limit = obj["params"].get("max")
    if not limit or dist(a, b) > limit * 10:
        raise ValueError("缺少針長上限或原針步超限")
    # Try lattice points bracketing each vertex, including sub-grid corners.
    candidates = set()
    for pt in hole:
        candidates.update(product(*[{floor(v), ceil(v)} for v in pt]))
    options = []
    for c in candidates:
        lengths = dist(a, c), dist(c, b)
        if min(lengths) < 1 or max(lengths) > limit * 10:
            continue
        if sum(lengths) > dist(a, b) + 2:
            continue
        if any(not lo <= v <= hi for v, (lo, hi) in zip(c, bounds)):
            continue
        if not interior(c, outer) or interior(c, hole):
            continue
        if any(penetrates(p, c, hole) or
               any(intersects(p, c, u, v) for u, v in edges(outer))
               for p in (a, b)):
            continue
        options.append((-min(3, *lengths), sum(lengths), c))
    if not options:
        raise ValueError("孔角附近無符合輪廓、針長與增長 0.2 mm 限制的轉點")
    return min(options)[2]


def local_path(obj, events, n, blocked, bounds):
    """Replace one crossing, optionally absorbing one stitch on either side."""
    _, _, a, b = events[n-1]
    tip = corner(obj, a, b, bounds)
    hole, outer = ring(holes(obj)[obj.get("repair_index", 0)]), ring(obj["points"])
    short = dist(a, b) < 6
    options = []

    def consider(left, right, c):
        start, end = events[left-1][2], events[right-1][3]
        lengths = dist(start, c), dist(c, end)
        original = sum(dist(p, q) for _, _, p, q in events[left-1:right])
        if min(lengths) < 1 or max(lengths) > obj["params"]["max"] * 10:
            return
        if sum(lengths) > original + 2:
            return
        moved = [p for used, p in ((left < n, a), (right > n, b)) if used]
        shift = sum(dist(p, c) for p in moved)
        if moved or c != tip:
            if any(dist(p, c) > 4 for p in moved):
                return
            if any(not lo <= v <= hi for v, (lo, hi) in zip(c, bounds)):
                return
            if not interior(c, outer) or interior(c, hole):
                return
            if any(penetrates(p, c, hole) or
                   any(intersects(p, c, u, v) for u, v in edges(outer))
                   for p in (start, end)):
                return
        score = (-min(3, *lengths), short and not moved, shift, sum(lengths))
        options.append((score, left, right, c, min(lengths)))

    consider(n, n, tip)
    if short or min(dist(a, tip), dist(b, tip)) < 3:
        for left, right in ((n-1, n), (n, n+1), (n-1, n+1), (n, n)):
            if left < 1 or right > len(events):
                continue
            if any(k != "stitch" or (i != n and i in blocked)
                   for i, k, _, _ in events[left-1:right]):
                continue
            for dx, dy in product(range(-3, 4), repeat=2):
                consider(left, right, (tip[0]+dx, tip[1]+dy))
    if not options:
        raise ValueError("無合格局部繞行")
    return min(options)[1:]


def repair(doc, raw, report):
    """All or nothing. Never touch shared blocks, jumps or other objects."""
    blockers = report["hole_blockers"]
    if not blockers:
        return raw, []
    for hit in blockers:
        if hit["category"] != "owner":
            raise ValueError(f"#{hit['record']} 非單一主人切角，保留原檔")
    if raw[20:23] != b"ST:" or not raw[23:30].strip().isdigit():
        raise ValueError("DST 缺少可更新的 ST 欄位")
    targets = {h["record"]: h for h in blockers}
    events = list(records(raw))
    plans = {}
    protected = set(targets)
    for n, hit in sorted(targets.items()):
        owner = hit["object"]
        obj = doc["objects"][owner-1]
        try:
            left, right, c, minimum = local_path(
                dict(obj, repair_index=hit.get("hole_index", 1)-1), events, n, protected, report["bounds_tenths_mm"]
            )
        except ValueError as exc:
            raise ValueError(f"#{n} {exc}") from exc
        protected.update(range(left, right+1))
        plans[left] = dict(original=n, object=owner, via_tenths=c,
                           replaced=[left, right], min_mm=round(minimum / 10, 6))
    count = int(raw[23:30]) + sum(1 + i - e["replaced"][1] for i, e in plans.items())
    if count > 9999999:
        raise ValueError("DST ST 欄位溢位")
    result = bytearray(raw[:512])
    result[23:30] = f"{count:7}".encode()
    cursor = 512
    for left, edit in plans.items():
        right = edit["replaced"][1]
        result.extend(raw[cursor:512+3*(left-1)])
        cursor = 512 + 3*right
        a, c, b = events[left-1][2], edit["via_tenths"], events[right-1][3]
        for p, q in ((a, c), (c, b)):
            result.extend(record(q[0]-p[0], q[1]-p[1]))
    return bytes(result) + raw[cursor:], list(plans.values())


def finish(doc, folder):
    from route_audit import audit

    report = audit(doc, folder)
    if not report["hole_blockers"]:
        return report
    path = folder / "design.dst"
    raw = path.read_bytes()
    try:
        data, edits = repair(doc, raw, report)
    except ValueError as exc:
        report["detour_error"] = str(exc)
        return report
    try:
        path.write_bytes(data)
        checked = audit(doc, folder)
        if not checked["hole_blockers"]:
            checked["detours"] = edits
            return checked
    except Exception:
        path.write_bytes(raw)
        raise
    path.write_bytes(raw)
    report["detour_error"] = "繞行後回讀仍有違規，保留原檔"
    return report
