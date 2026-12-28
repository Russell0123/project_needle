"""Additional generated cases, no built-in design files."""

from pathlib import Path
from tempfile import TemporaryDirectory
import json
from studio_core import blank, execute, render
from studio_geometry import initial_rungs, spacing_mm
from studio_dst_check import decode

with TemporaryDirectory() as tmp:

    def run(doc, name):
        out = Path(tmp) / name
        render(doc, out)
        report = json.loads((out / "audit.json").read_text())
        b = decode(out / "design.dst")
        assert [len(g) for g in b] == [v["count"] for v in report["blocks"]]
        return report, b

    d = execute(
        blank(),
        "add",
        kind="satin",
        color="#a64459",
        points=[[4, 10], [44, 10], [4, 13], [44, 13]],
    )
    d = execute(d, "rungs", lines=initial_rungs(d["objects"][0]))
    a, x = run(d, "straight")
    wide = execute(d, "set", params={"spacing": 0.8})
    b, y = run(wide, "wide")
    assert len(x[0]) > len(y[0])
    print("PASS straight 0.4 / 0.8 mm", len(x[0]), len(y[0]))
    auto = execute(d, "set", cycles=50)
    assert spacing_mm(auto["objects"][0]) == 0.8
    for j in [1, 3]:
        auto = execute(
            auto, "node", node=j, point=[42, auto["objects"][0]["points"][j][1]]
        )
    assert spacing_mm(auto["objects"][0]) == 0.76
    for op, args in [
        ("set", dict(cycles=0)),
        ("rungs", dict(lines=[[[2, 3], [40, 30]]] * 3)),
    ]:
        try:
            execute(d, op, **args)
        except ValueError:
            pass
        else:
            raise AssertionError(op)
    print("PASS auto spacing follows length and rejects invalid rungs / cycles")
    d = blank()
    for dx in (0, 22):
        d = execute(
            d,
            "add",
            kind="fill",
            color="#268579",
            points=[[x + dx, y] for x, y in [(3, 7), (21, 7), (21, 29), (3, 29)]],
        )
        d = execute(
            d,
            "hole",
            index=len(d["objects"]) - 1,
            points=[[x + dx, y] for x, y in [(12, 11), (18, 18), (12, 25), (6, 18)]],
        )
    d = execute(
        d,
        "add",
        kind="manual",
        color="#872240",
        points=[[5, 18], [15, 18], [24, 18], [34, 18], [44, 18]],
    )
    r, b = run(d, "diamonds")
    assert (
        len(r["holes"]) == 2
        and len(b) == 2
        and all(x["status"] == "shared" for x in r["fill_limits"])
    )
    assert all(h["interior_points"] and h["stitch_segments"] for h in r["holes"])
    print("PASS off-center diamonds and shared fill block", r["holes"])
