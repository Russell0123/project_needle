"""Offline verification of both sample packs, without Ink/Stitch or Tk."""

from pathlib import Path
import csv, io, json, zipfile
from dst_audit import records
from studio_geometry import segments

base = Path(__file__).parent / "example/commands"


def read(stage):
    return json.loads((base / stage / "project.json").read_text())["objects"]


a, b = read("before"), read("after")
assert a[0] == b[0] and a[2] == b[2]
assert b[1].pop("commands") == dict(start=1, end=5, trim=True) and a[1] == b[1]
assert list(segments(a[3]["points"])) == [
    s[::-1] for s in reversed(list(segments(b[3]["points"])))
]
print(
    "PASS identical first three objects excluding commands and exact reversed cubic segments"
)
for stage in ("before", "after"):
    with zipfile.ZipFile(base / stage / "sample.zip") as z:
        data = z.read("design.dst")
        report = json.loads(z.read("audit.json"))
        rows = list(csv.reader(io.StringIO(z.read("threads.csv").decode("utf-8-sig"))))[
            1:
        ]
        assert [x[1] for x in rows] == [o["color"] for o in a]
        assert [int(x[2]) for x in rows] == [x["count"] for x in report["blocks"]]
        assert all(x[-2:] == ["未知", "未驗"] for x in rows)
        assert z.read("preview.png").startswith(b"\x89PNG") and z.read("trial.csv")
        assert data == (base / stage / "design.dst").read_bytes()
        assert report["trim"] == "unknown"
        print(
            "PASS",
            stage,
            "thread sheet, preview, trial form, DST",
            len(list(records(data))),
            "records before END",
        )


def stream(stage):
    return [
        (k, a, b) for n, k, a, b in records((base / stage / "design.dst").read_bytes())
    ]


after = stream("after")
assert after[:642] + after[645:] == stream("routed")
assert [k for k, a, b in after[642:645]] == ["jump"] * 3
assert after[642][1] == after[644][2]
print("PASS only added records 643–645", after[642:645], "actual trim unknown")
