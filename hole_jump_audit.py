"""Report only. Coordinates in mm from the DST start, positive Y down.

python hole_jump_audit.py design.dst "[[-2,-2],[2,-2],[2,2],[-2,2]]" --allow 2
"""

import argparse
import json
from fractions import Fraction
from math import dist
from pathlib import Path

from dst_audit import records
from route_audit import interior, penetrates
from studio_geometry import simple


def trim_candidate(events):
    """Require an adjacent three-jump marker, never infer from distance alone."""
    if len(events) != 3 or any(k != "jump" for _, k, _, _ in events):
        return None
    vectors = [(x-u, y-v) for _, _, (u, v), (x, y) in events]
    x, y = vectors[0]
    if vectors == [(0, 0)] * 3:
        return "three_zero_jumps"
    if max(abs(x), abs(y)) == 2 and vectors[1:] == [(-2*x, -2*y), (x, y)]:
        return "short_return"
    return None


def coverage(a, b, ring, later):
    """Union collinear overlaps, testing uncovered gaps against the open hole."""
    x, y = a
    dx, dy = b[0]-x, b[1]-y
    axis = int(dx == 0)
    lo, hi = sorted((a[axis], b[axis]))
    spans = []
    for n, c, d in later:
        if any((u-x)*dy != (v-y)*dx for u, v in (c, d)):
            continue
        p, q = sorted((c, d), key=lambda pt: pt[axis])
        if p[axis] >= hi or q[axis] <= lo:
            continue
        p, q = sorted((a, b, p, q), key=lambda pt: pt[axis])[1:3]
        if penetrates(p, q, ring):
            spans.append((p, q, n))
    if not spans:
        return "none", []
    cursor, end = sorted((a, b), key=lambda pt: pt[axis])
    gap = False
    for p, q, _ in sorted(spans, key=lambda s: s[0][axis]):
        if cursor[axis] < p[axis] and penetrates(cursor, p, ring):
            gap = True
        if q[axis] > cursor[axis]:
            cursor = q
    partial = gap or penetrates(cursor, end, ring)
    return ("partial" if partial else "full"), [n for _, _, n in spans]


def audit_jumps(raw, polygon_mm, allowed_blocks):
    ring = [(Fraction(str(x))*10, Fraction(str(y))*10) for x, y in polygon_mm]
    if not simple(ring):
        raise ValueError("Expected a simple polygon without a repeated closing point")
    events = list(records(raw))
    allowed = set(allowed_blocks)
    blocks = 1 + sum(k == "change" for _, k, _, _ in events)
    if any(type(i) is not int or not 1 <= i <= blocks for i in allowed):
        raise ValueError("Invalid 1-based color block")
    stitches = [(n, a, b) for n, k, a, b in events if k == "stitch"]
    jumps, violations = [], []
    block = 1
    anchored = False
    for i, (n, k, a, b) in enumerate(events):
        if k == "change":
            block += 1
            anchored = False
            continue
        crosses = penetrates(a, b, ring)
        if k == "stitch":
            anchored = True
            point = interior(b, ring)
            if point or crosses:
                violations.append(dict(record=n, block=block, point=point, segment=crosses))
        elif crosses:
            cover, ids = coverage(a, b, ring, (s for s in stitches if s[0] > n))
            jumps.append(dict(
                record=n, block=block, from_mm=[v/10 for v in a], to_mm=[v/10 for v in b],
                length_mm=dist(a, b)/10, starts_inside=interior(a, ring),
                trim_before=trim_candidate(events[max(0, i-3):i]),
                trim_after=trim_candidate(events[i+1:i+4]),
                float_if_uncut="risk" if anchored else "unknown_anchor",
                later_coverage=cover, covering_records=ids,
            ))

    def counts(rows):
        return dict(commands=len(rows), points=sum(r["point"] for r in rows),
                    segments=sum(r["segment"] for r in rows))

    return dict(
        report_only=True, jumps=jumps, stitch_hits=violations,
        all_forbidden=counts(violations), allowed_blocks=sorted(allowed),
        specified_overlay=counts([r for r in violations if r["block"] not in allowed]),
        notes=[
            "DST 起點為原點，mm、Y 向下。指定色按從 1 起的色段辨認，非 RGB。",
            "DST 無明確剪線碼。前後緊鄰三次零跳或短折返（最大軸 0.2 mm，向量 v,-2v,v）僅為候選，null 也不能證明未剪。",
            "同色段已有落針時按不剪且線仍連接估算單跳浮線風險，否則錨點未知。連跳實際張線路徑未驗。",
            "覆蓋只計後續縫線在孔內共線重疊的聯集，單點交叉不算，實際遮蔽未驗。",
            "僅計嚴格孔內落針或穿孔普通針步，每指令去重一次。跳針另列，兩案均不放行。",
        ],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dst", type=Path)
    parser.add_argument("polygon_mm", type=json.loads)
    parser.add_argument("--allow", type=int, nargs="+", required=True)
    args = parser.parse_args()
    print(json.dumps(audit_jumps(args.dst.read_bytes(), args.polygon_mm, args.allow),
                     ensure_ascii=False, indent=2))
