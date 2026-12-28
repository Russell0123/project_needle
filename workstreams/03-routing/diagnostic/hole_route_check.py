"""Recreate the three-color case. Keep machine files only in temporary storage."""

import argparse, csv, os, shutil, sys
from pathlib import Path
from uuid import uuid4

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

import pyembroidery as pe
from studio_core import execute, svg
from ink.export import export
from svg_import import parse
from dst_audit import records
from route_audit import audit
from sample_pack import package
from hole_route import reroute


def verify(folder, raw, doc, writer, stage):
    (folder / "design.dst").write_bytes(raw)
    report = audit(doc, folder)
    decoded = pe.read_dst(
        str(folder / "design.dst"), settings={"trim_at": 9999, "clipping": False}
    )
    kinds = {pe.STITCH: "stitch", pe.JUMP: "jump", pe.COLOR_CHANGE: "change"}
    events = list(records(raw))
    assert (
        len(events) + 1 == len(decoded.stitches) and decoded.stitches[-1][2] == pe.END
    )
    blocks = [[]]
    counts = [[0, 0, 0] for _ in report["blocks"]]
    for (n, k, a, b), (x, y, c) in zip(events, decoded.stitches):
        assert (k, b) == (kinds[c], (x, y))
        if k == "change":
            blocks.append([])
            continue
        i = len(blocks) - 1
        blocks[i].append((k, a, b))
        # Independent exact open-rectangle test: endpoints and all boundary intervals.
        from fractions import Fraction as F

        cuts = {F(0), F(1)}
        for u, v, edges in zip(a, b, [(-130, 50), (-150, 10)]):
            if u != v:
                cuts.update(t for e in edges if 0 < (t := F(e - u, v - u)) < 1)
        cuts = sorted(cuts)

        def inside(t):
            px, py = [u + t * (v - u) for u, v in zip(a, b)]
            return -130 < px < 50 and -150 < py < 10

        hit = a != b and any(inside((s + t) / 2) for s, t in zip(cuts, cuts[1:]))
        point = k == "stitch" and inside(1)
        assert hit == (n in report["hole"][k + "_segments"])
        assert point == (n in report["hole"]["interior_points"])
        counts[i][0] += point
        counts[i][1 if k == "stitch" else 2] += hit
        writer.writerow(
            [
                stage,
                n,
                i + 1,
                report["blocks"][i]["rgb"],
                k,
                *[(v + 250) / 10 for v in (*a, *b)],
                int(point),
                int(hit),
            ]
        )
    assert [b["rgb"] for b in report["blocks"]] == ["#18475B", "#CB8043", "#F0DBB4"]
    print(
        stage,
        [
            (b["rgb"], b["count"], b["max_mm"], hits)
            for b, hits in zip(report["blocks"], counts)
        ],
    )
    if stage == "after":
        assert report["hole_preflight"] == "review_jumps"
        assert len(report["holes"][0]["categories"]["overlay"]) == 187
        assert all(d["jump_status"] == "initial"
                   for d in report["holes"][0]["details"]["jump_segments"])
        package(doc, folder, folder / "after.zip")
        return blocks, counts
    assert report["hole_preflight"] == "blocked"
    out = folder / "blocked.zip"
    try:
        package(doc, folder, out)
    except ValueError as e:
        assert "停止打包" in str(e) and not out.exists()
        print(e)
    else:
        raise AssertionError("unsafe package")
    return blocks, counts


def run(tmp, out, offline=False):
    doc = execute(
        parse((HERE / "tests/hole/input.svg").read_bytes())[0],
        "node",
        index=2,
        node=0,
        point=[7, 8],
    )
    folder = tmp / "engine"
    # The diagnostic needs the raw CLI stream before Studio repairs it.
    source = tmp / "design.svg"
    source.write_bytes(svg(doc))
    if offline:
        from hole_route_regression_check import replay

        folder.mkdir()
        (folder / "design.svg").write_bytes(source.read_bytes())
        (folder / "threads.txt").write_text("\n".join(o["color"] for o in doc["objects"]))
        with (HERE / "reports/hole-route.csv").open(newline="") as f:
            raw = replay([r for r in csv.DictReader(f) if r["stage"] == "before"])
    else:
        export(source, folder, os.environ["INKSTITCH_CLI"])
        raw = (folder / "design.dst").read_bytes()
    new, edits = reroute(doc, raw, extra_mm=0.2)
    assert [n for n, *_ in edits] == [153, 227, 773]
    assert reroute(doc, new, extra_mm=0.2) == (new, [])
    for n, m, a, c, b in edits:
        print(n, "=>", m, m + 1, [(x / 10 + 25, y / 10 + 25) for x, y in (a, c, b)])
    for budget, cap in [(0.1, 3), (0.2, 2)]:
        try:
            reroute(doc, raw, extra_mm=budget, max_edits=cap)
        except ValueError as e:
            print("expected rejection", budget, cap, e)
        else:
            raise AssertionError("budget")
    with out.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "stage record block rgb kind x0_mm y0_mm x1_mm y1_mm landing_inside enters".split()
        )
        before, h = verify(folder, raw, doc, w, "before")
        after, j = verify(folder, new, doc, w, "after")
    assert h[0] == [0, 3, 1] and j[0] == [0, 0, 1] and h[1:] == j[1:]
    assert before[1:] == after[1:]
    assert [v for v in before[0] if v[0] == "jump"] == [
        v for v in after[0] if v[0] == "jump"
    ]
    assert [sum(k == "stitch" for k, *_ in block) for block in before] == [
        1119,
        187,
        21,
    ]
    assert len(after[0]) == len(before[0]) + 3
    print(
        "PASS independent records, exact clipping, unchanged overlays and jumps, blocked before"
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path, nargs="?", default=ROOT / "output/routes.csv")
    parser.add_argument("--offline", action="store_true", help="Replay the recorded before rows")
    args = parser.parse_args()
    reference = HERE / "reports/hole-route.csv"
    if args.out.resolve() == reference.resolve():
        parser.error("Choose a different output path from the reference CSV")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.out.parent / uuid4().hex
    tmp.mkdir()
    try:
        run(tmp, args.out, args.offline)
        if args.out.read_text() != reference.read_text():
            raise AssertionError("CSV differs from reference")
        print("PASS CSV", args.out)
    finally:
        shutil.rmtree(tmp)
