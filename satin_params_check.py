"""Probe local Ink/Stitch with a synthetic 30 x 15 mm satin strip."""

import io
import argparse
import json
import hashlib
from xml.etree import ElementTree as ET
import subprocess
import zipfile
from math import dist
from pathlib import Path
from uuid import uuid4

from dst_audit import records
from studio_core import blank, execute, find_cli, svg


def probe(cli, path, source):
    path.write_bytes(source)
    data = subprocess.check_output([cli, "--extension=zip", "--format-dst=True",
                                    "--format-threadlist=True", str(path)], timeout=90)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        dst, = [name for name in z.namelist() if name.endswith(".dst")]
        raw = z.read(dst)
    path.with_suffix(".dst").write_bytes(raw)

def inspect(path):
    steps = [(a, b) for _, k, a, b in records(path.read_bytes()) if k == "stitch"]
    assert steps
    print(path.stem, len(steps), round(max(dist(a, b) for a, b in steps)/10, 4),
          "mm", flush=True)
    return steps


def main(replay=None):
    root = Path(__file__).resolve().parent
    files = sorted((root / "example").rglob("project.json")) + [root / "sample-badge.json"]
    legacy = b"".join(svg(json.loads(p.read_bytes())) for p in files)
    # e917d0d, all 26 existing projects, in path order.
    assert hashlib.sha256(legacy).hexdigest() == "5f11a1787f35beef6b109d99bdad34bbefe06145c4c9d2e1248d49883f910341"
    print("PASS legacy SVG", len(files))
    def strip(width, params):
        y = 17.5
        return execute(blank(), "add", kind="satin", color="#123456",
                       points=[[10,y],[40,y],[10,y+width],[40,y+width]], params=params)

    for width, split, ok in ((0.38, 7, False), (0.4, 0, True), (10, 0, True),
                             (10.1, 0, False), (15, 0, False), (20, 7, True), (20.1, 7, False)):
        try:
            strip(width, {"split_mm": split})
        except ValueError as exc:
            assert not ok, exc
            if width == 15:
                assert "開啟長針分割即可" in str(exc)
        else:
            assert ok, width
    cli = None if replay else find_cli()
    folder = replay or root / "output" / ("satin-" + uuid4().hex)
    if not replay:
        folder.mkdir(parents=True)
    print(folder, flush=True)
    flags = ["center_walk_underlay", "contour_underlay", "zigzag_underlay"]
    cases = {"plain": {}, **{k: {k: "true"} for k in flags},
             "split": {"max_stitch_length_mm": 7},
             "both": {"contour_underlay": "true", "zigzag_underlay": "true",
                      "max_stitch_length_mm": 7, "zigzag_underlay_max_stitch_length_mm": 7}}
    results = {}
    for name, options in cases.items():
        split = options.get("max_stitch_length_mm", 0)
        doc = strip(15 if split else 10, dict(center=flags[0] in options,
                    edge_base=flags[1] in options, zig_base=flags[2] in options, split_mm=split))
        source = svg(doc)
        if not split:
            # Backend-only control. Studio must reject 15 mm without splitting.
            assert source.count(b",27.5") == 2
            source = source.replace(b",27.5", b",32.5")
        path = folder / (name + ".svg")
        attrs = ET.fromstring(source).find("{*}path").attrib
        expected = {flags[0]: "false", **options}
        for key in flags + ["max_stitch_length_mm", "zigzag_underlay_max_stitch_length_mm"]:
            want = str(expected[key]) if key in expected else None
            assert attrs.get("{http://inkstitch.org/namespace}" + key) == want, (name, key)
        if not replay:
            probe(cli, path, source)
        results[name] = inspect(path.with_suffix(".dst"))
    for flag in flags:
        assert results[flag] != results["plain"], flag
    for name in ("split", "both"):
        assert max(dist(a, b) for a, b in results[name]) <= 70, name
    assert len(results["plain"]) == 160 and len(results["both"]) == 628
    face = results["both"][171:624]
    assert len(face) == 453 and all(50 <= dist(a, b) <= 50.05 for a, b in face)
    for name, inset in [(flags[1], 4), (flags[2], 2), ("both", 2)]:
        points = [b for _, b in results[name]]
        assert all(abs(x) <= 150 and abs(y) <= 75 for x, y in points)
        prefix = points[:next(i for i, (_, y) in enumerate(points) if abs(y) == 75)]
        assert max(abs(y) for _, y in prefix) == 75 - inset
        print(name, len(prefix), "before first rail contact, inset mm", inset / 10)
    if not replay:
        for name in ("fixed", "auto", "tilted", "wide"):
            src = root / "example/rungs" / name
            source = svg(json.loads((src / "project.json").read_bytes()))
            assert source == (src / "design.svg").read_bytes()
            probe(cli, folder / (name + ".svg"), source)
            assert (folder / (name + ".dst")).read_bytes() == (src / "design.dst").read_bytes(), name
            print("PASS legacy DST", name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", type=Path)
    main(parser.parse_args().replay)
