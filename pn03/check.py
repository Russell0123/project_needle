import csv
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
from importlib.metadata import version
import pyembroidery as emb
from needle import plan

if not __debug__:
    raise RuntimeError("enable assertions")
here = Path(__file__).resolve().parent
print(sys.version.split()[0], "pyembroidery", version("pyembroidery"))
ids = ["frame", "sun", "ridge"]
colors = ["#143A52", "#F4A137", "#168578"]


def inspect(folder, source, *options):
    subprocess.run(
        [sys.executable, here / "needle.py", source, folder, *options], check=True
    )
    for f in folder.iterdir():
        assert (
            f.read_bytes()
            == (here.parent / "example" / "pn03" / folder.name / f.name).read_bytes()
        )
    data = json.loads((folder / "design.json").read_text())
    expected, _ = plan(data)
    svg = ET.parse(folder / "design.svg").getroot()
    assert [n.get("id") for n in svg] == ids
    assert svg.get("width") == svg.get("height") == "50mm"
    with (folder / "threads.csv").open() as f:
        rows = list(csv.reader(f))[1:]
    file = folder / "design.dst"
    raw = file.read_bytes()
    p = emb.read_dst(str(file))
    assert raw[124] == 26 and raw.endswith(bytes.fromhex("0000f3"))
    assert int(p.extras["ST"]) * 3 + 515 == len(raw)
    assert p.bounds() == (-250, -250, 250, 250) and p.extras["CO"] == "2"
    blocks = [[]]
    for x, y, cmd in p.stitches:
        if cmd == emb.COLOR_CHANGE:
            blocks.append([])
        elif cmd == emb.STITCH:
            blocks[-1].append((x, y))
    assert len(blocks) == len(rows) == 3
    assert [b[0] for b in blocks] == [(-250, -250), (50, -180), (-210, 140)]
    for i, b in enumerate(blocks):
        assert b == expected[i][2]
        assert rows[i] == [str(i + 1), ids[i], colors[i], str(len(b))]
    print(
        folder.name,
        "50x50 mm",
        list(map(len, blocks)),
        colors,
        hashlib.sha256(raw).hexdigest(),
    )
    return data, blocks


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    a, b = inspect(root / "before", here / "demo.json")
    c, d = inspect(
        root / "after", root / "before" / "design.json", "--edit", "sun", "pitch", "1"
    )
    assert b[::2] == d[::2] and len(b[1]) == 115 and len(d[1]) == 60
    a["objects"][1]["pitch"] = 1
    assert a == c
    a["objects"][1]["holes"] = [[32, 9, 34, 12]]
    try:
        plan(a)
    except ValueError as exc:
        assert "holes" in str(exc)
    else:
        raise AssertionError("hole accepted")
    print(
        "PASS: golden files, edit isolation, all stitch coordinates, order, holes rejected"
    )
