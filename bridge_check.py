"""Black-box JSON command bridge, synthetic badge only."""

from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import subprocess, sys, json
from studio_dst_check import decode
from sample_pack import package

with TemporaryDirectory() as t:
    root = Path(t)
    source = Path("sample-badge.json")
    initial = json.loads(source.read_text())

    def run(name, kind, reason=None):
        dest = root / name
        ops = root / "commands.json"
        ops.write_text(json.dumps([dict(op="method", index=1, kind=kind)]))
        result = subprocess.run(
            [
                sys.executable,
                "studio_core.py",
                str(source),
                str(dest),
                "--commands",
                str(ops),
            ],
            capture_output=True,
            text=True,
        )
        if reason:
            assert (
                result.returncode and reason in result.stderr and not dest.exists()
            ), result
            print("PASS refused before export", name, reason)
            return
        assert not result.returncode, result.stderr
        doc = json.loads((dest / "project.json").read_text())
        obj = doc["objects"][1]
        assert obj["kind"] == kind and obj["hole"] == initial["objects"][1]["hole"]
        p = ET.parse(dest / "design.svg").findall("{*}path")[1]
        assert p.get("d").count(" Z") == 2 and "fill-rule:evenodd" in p.get("style")
        blocks = decode(dest / "design.dst")
        audit = json.loads((dest / "audit.json").read_text())
        assert list(map(len, blocks)) == [b["count"] for b in audit["blocks"]]
        hits = [(x, y) for b in blocks for x, y in b if -60 < x < 60 and -50 < y < 50]
        hole = audit["hole"]
        assert len(hits) == len(hole["interior_points"])
        pack = root / "pack.zip"
        assert (
            not hits and not hole["stitch_segments"] and len(hole["jump_segments"]) == 1
        )
        if kind == "circular":
            package(doc, dest, pack)
            assert pack.exists()
            pack.unlink()
            print("PASS circular pack")
        else:
            try:
                package(doc, dest, pack)
            except ValueError as e:
                assert "超過" in str(e) and not pack.exists()
                print("PASS rejected over-limit contour pack")
            else:
                raise AssertionError("unsafe pack")
        print(
            "PASS",
            kind,
            list(map(len, blocks)),
            "hole points",
            len(hits),
            "sewn crossings",
            len(hole["stitch_segments"]),
            "jump crossings",
            len(hole["jump_segments"]),
            audit["fill_limits"],
        )

    run("bad-method", "ripple", "無法保留孔洞")
    run("ring", "circular")
    run("outline", "contour")
    source = root / "invalid.json"
    obj = initial["objects"][1]
    del obj["hole"]
    obj["points"] = [[4, 4], [26, 24], [4, 24], [20, 4]]
    source.write_text(json.dumps(initial))
    run("bowtie", "contour", "自交")
