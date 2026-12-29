"""Read Studio's Ink/Stitch DST stream directly, without pyembroidery.
Positions are integer tenths of mm, positive Y down. Record numbers are 1-based.
"""

import hashlib, math, re
from fractions import Fraction


def records(data):
    if len(data) < 518 or (len(data) - 512) % 3 or data[-3:] != b"\x00\x00\xf3":
        raise ValueError("DST 長度或結尾異常")
    x = y = 0
    for number, j in enumerate(range(512, len(data) - 3, 3), 1):
        a, b, c = data[j : j + 3]
        if c == 195 and not a and not b:
            yield number, "change", (x, y), (x, y)
            continue
        if (c & 195) not in (3, 131):
            raise ValueError(f"不支援的 DST 指令 {number}")
        start = x, y
        for byte, w in ((a, 1), (b, 3), (c & 60, 9)):
            if byte & (byte >> 1) & 0x55:
                raise ValueError("DST 位元衝突")
            x += w * sum(n for i, n in enumerate((1, -1, 9, -9)) if byte & (1 << i))
            y += w * sum(n for i, n in enumerate((9, -9, 1, -1), 4) if byte & (1 << i))
        yield number, "jump" if c & 128 else "stitch", start, (x, y)


def long_stitches(data):
    """被拆成跳針加落針的長針，回傳最後那筆落針的指令編號。

    DST 單軸一筆最多 12.1 mm，再長就平分成幾筆：前面是跳針，最後一筆是落針，每筆位移相同。
    真的跳針不一樣：先跳到位才下針，所以接著那筆落針的位移是 0。兩個特徵都符合才算長針，
    其餘一律當跳針。
    """
    found, jumps, needle = set(), [], False
    for number, kind, a, b in records(data):
        step = b[0] - a[0], b[1] - a[1]
        if kind == "jump":
            jumps.append(step)
            continue
        if kind == "stitch" and jumps and needle:
            total = [sum(s[k] for s in jumps) + step[k] for k in (0, 1)]
            even = all(abs(s[k] - step[k]) <= 1 for s in jumps for k in (0, 1))
            if even and max(map(abs, total)) > 121:
                found.add(number)
        needle, jumps = kind == "stitch", []
    return found


def crosses(start, end, half=(60, 50)):
    """Nonzero segment intersects open rectangle. Exact rational clipping."""
    if start == end:
        return False
    lo, hi = 0, 1
    for a, b, r in zip(start, end, half):
        if a == b:
            if abs(a) >= r:
                return False
        else:
            l, h = sorted((Fraction(-r - a, b - a), Fraction(r - a, b - a)))
            lo, hi = max(lo, l), min(hi, h)
    return lo < hi


def inspect_dst(data, threadlist, badge=False):
    colors = re.findall(r"#[0-9a-fA-F]{6}", threadlist.split("Thread Used")[0])
    events = list(records(data))
    changes = [i for i, k, _, _ in events if k == "change"]
    if len(colors) != len(changes) + 1:
        raise ValueError("色段與線表不一致")
    blocks = [dict(rgb=c.upper(), count=0, max_mm=0, max_record=None) for c in colors]
    jumps = []
    points = []
    hole = (
        dict(interior_points=[], stitch_segments=[], jump_segments=[])
        if badge
        else None
    )
    index = 0
    for i, k, a, b in events:
        if k == "change":
            index += 1
            continue
        length = round(math.dist(a, b) / 10, 6)
        if badge and crosses(a, b):
            hole[k + "_segments"].append(i)
        if k == "jump":
            jumps.append(dict(record=i, start=a, end=b, mm=length))
            continue
        if badge and abs(b[0]) < 60 and abs(b[1]) < 50:
            hole["interior_points"].append(i)
        points.append(b)
        block = blocks[index]
        block["count"] += 1
        if length > block["max_mm"]:
            block.update(max_mm=length, max_record=i)
    if any(not b["count"] for b in blocks):
        raise ValueError("空色段")
    bounds = [(min(v), max(v)) for v in zip(*points)]
    if badge and bounds != [(-220, 220), (-220, 220)]:
        raise ValueError("布章定位與預期不符")
    return dict(
        sha256=hashlib.sha256(data).hexdigest(),
        bounds_tenths_mm=bounds,
        dimensions_mm=[(b - a) / 10 for a, b in bounds],
        max_stitch_mm=max(b["max_mm"] for b in blocks),
        blocks=blocks,
        change_records=changes,
        jumps=jumps,
        hole=hole,
        trim="unknown",
        physical_sewout="untested",
    )
