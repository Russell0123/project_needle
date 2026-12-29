"""Self-made multi-hole fixtures. Windows: run via quiet.py."""
import json
import sys
from pathlib import Path
from uuid import uuid4
from dst_audit import records

from studio_core import execute, render, svg, validate
from studio_geometry import holes, fill_ratio
from svg_import import parse
from wilcom_handoff import outline, row


def box(x, y, size=5):
    return f"M{x} {y}H{x+size}V{y+size}H{x}Z"


def design(paths):
    d = " ".join(paths + [box(2, 2, 36)])
    return parse(f'<svg xmlns="http://www.w3.org/2000/svg" width="40mm" height="40mm" viewBox="0 0 40 40"><path fill="#abc" fill-rule="evenodd" d="{d}"/></svg>'.encode())[0]


def check():
    for bad, reason in [
        ([box(4, 4), box(6, 6)], "第 1 和第 2"),
        ([box(4, 4), box(5, 5, 2)], "包含"),
        ([box(4, 4), box(9.05, 4)], "太近"),
        ([box(4, 4), box(1, 1)], "第 2"),
        ([box(4, 4)] * 21, "20"),
    ]:
        try:
            design(bad)
        except ValueError as exc:
            assert reason in str(exc), exc
        else:
            raise AssertionError(bad)
    grid = [box(4 + i % 3 * 11, 4 + i // 3 * 11) for i in range(20)]
    assert len(holes(design([box(4+i%5*6, 4+i//5*7) for i in range(20)])["objects"][0])) == 20
    cases = {}
    for n in (2, 3, 7, 4):
        paths = grid[:n] if n != 4 else [box(x, y, 13) for x in (5, 22) for y in (5, 22)]
        doc = design(paths)
        obj, = doc["objects"]
        assert doc["version"] == 3 and len(holes(obj)) == n and "hole" not in obj
        assert validate(json.loads(json.dumps(doc))) == doc
        assert abs(fill_ratio(obj) - (1 - n*(13 if n == 4 else 5)**2/1296)) < 1e-9
        assert svg(doc).count(b" Z") == n+1
        assert outline(obj)[0].count(" Z") == n+1
        assert row(1, obj)["孔數"] == str(n)
        single = execute(doc, "holes", holes=holes(obj)[:1])
        assert single["version"] == 2 and "hole" in single["objects"][0]
        assert "hole" not in execute(single, "holes", holes=[])["objects"][0]
        cases[n] = doc
    print("PASS SVG, geometry, version, Wilcom", flush=True)
    return cases


if __name__ == "__main__":
    cases = check()
    if "--offline" not in sys.argv:
        replay = "--replay" in sys.argv
        root = Path(sys.argv[-1]) if replay else Path("output") / ("multi-" + uuid4().hex)
        if not replay:
            root.mkdir(parents=True)
        print(root, flush=True)
        for n, doc in cases.items():
            folder = root / str(n)
            if not replay:
                render(doc, folder)
            report = json.loads((folder/"audit.json").read_text("utf8"))
            counts = [(len(h["interior_points"]), len(h["stitch_segments"]), len(h["jump_segments"]))
                      for h in report["holes"]]
            print(n, counts, report.get("detour_error"), flush=True)
            assert len(counts) == n and all(not (p or s) for p, s, j in counts)
            assert not report["hole_blockers"]
            assert all(d["jump_status"] == "initial" for h in report["holes"]
                       for d in h["details"]["jump_segments"])
            # Independent open-rectangle clipping on actual DST tenths.
            for ring in holes(doc["objects"][0]):
                limits = [(min(axis)*10-250, max(axis)*10-250) for axis in zip(*ring)]
                for number, kind, a, b in records((folder/"design.dst").read_bytes()):
                    if kind != "stitch":
                        continue
                    low, high = 0, 1
                    for x, y, (lo, hi) in zip(a, b, limits):
                        if x == y:
                            if not lo < x < hi:
                                break
                            continue
                        u, v = sorted(((lo-x)/(y-x), (hi-x)/(y-x)))
                        low, high = max(low, u), min(high, v)
                    else:
                        assert high <= low, (number, a, b, limits)
