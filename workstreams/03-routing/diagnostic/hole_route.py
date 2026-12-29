"""Optional diagnostic post-pass for one isolated first-color rectangular fill."""

from fractions import Fraction
from math import dist, isfinite
from dst_audit import records
from pn03.needle import record
from studio_geometry import holes
from route_audit import penetrates, interior


def reroute(doc, raw, *, extra_mm, max_edits=3):
    objects = doc["objects"]
    obj = objects[0]
    if (
        obj["kind"] != "fill"
        or not holes(obj)
        or sum(len(holes(o)) for o in objects) != 1
        or any(o["color"].upper() == obj["color"].upper() for o in objects[1:])
    ):
        raise ValueError("require isolated first fill with one hole")
    if not isfinite(extra_mm) or not 0 <= extra_mm <= 0.2 or not 1 <= max_edits <= 3:
        raise ValueError("budget")
    ring = [
        tuple(Fraction(str(v)) * 10 - 250 for v in pt) for pt in holes(obj)[0]
    ]
    if (
        len(set(ring)) != 4
        or len(ring) != 4
        or any(v.denominator != 1 for p in ring for v in p)
        or any(len(set(axis)) != 2 for axis in zip(*ring))
        or any(a[0] != b[0] and a[1] != b[1] for a, b in zip(ring, ring[1:] + ring[:1]))
    ):
        raise ValueError("require grid rectangle")
    limit = obj["params"]["max"] * 10
    events = list(records(raw))
    if raw[20:23] != b"ST:" or int(raw[23:30]) != len(events) + 1:
        raise ValueError("unexpected Ink/Stitch header")
    result = bytearray(raw[:512])
    changes = []
    block = 1
    for n, k, a, b in events:
        if k == "change":
            block += 1
        pos = 512 + 3 * (n - 1)
        if block != 1 or k != "stitch":
            result.extend(raw[pos : pos + 3])
            continue
        if interior(a, ring) or interior(b, ring) or dist(a, b) > limit:
            raise ValueError("interior endpoint or excessive length")
        if not penetrates(a, b, ring):
            result.extend(raw[pos : pos + 3])
            continue
        options = []
        for corner in ring:
            c = tuple(map(int, corner))
            lengths = [dist(a, c), dist(c, b)]
            if (
                min(lengths) >= 1
                and max(lengths) <= limit
                and sum(lengths) - dist(a, b) <= extra_mm * 10
                and not penetrates(a, c, ring)
                and not penetrates(c, b, ring)
            ):
                options.append(c)
        if len(options) != 1 or len(changes) >= max_edits:
            raise ValueError(
                f"no unique bounded corner or edit budget exhausted at {n}"
            )
        c = options[0]
        changes.append((n, n + len(changes), a, c, b))
        for u, v in [(a, c), (c, b)]:
            result.extend(record(v[0] - u[0], v[1] - u[1]))
    result[23:30] = f"{len(events)+1+len(changes):7}".encode()
    return bytes(result) + raw[-3:], changes
