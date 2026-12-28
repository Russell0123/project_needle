"""Offline replay of the diagnostic CSV. The synthetic DST is test input only."""

import csv
import runpy
import shutil
import unittest
from pathlib import Path
from uuid import uuid4

from pn03.needle import record
from route_audit import audit
from sample_pack import package
from studio_core import execute, svg
from svg_import import parse


ROOT = Path(__file__).resolve().parent
DIAG = ROOT / "workstreams/03-routing/diagnostic"
reroute = runpy.run_path(str(DIAG / "hole_route.py"))["reroute"]


def replay(rows):
    # The CSV omits color changes. Restore them before the new block.
    body = bytearray()
    block = 1
    position = (0, 0)
    for row in rows:
        if int(row["block"]) != block:
            body.extend(b"\x00\x00\xc3")
            block += 1
        start, end = [
            tuple(round(float(row[f"{axis}{i}_mm"]) * 10) - 250 for axis in "xy")
            for i in (0, 1)
        ]
        if (int(row["block"]), int(row["record"]), start) != (
            block, len(body) // 3 + 1, position
        ) or row["kind"] not in ("jump", "stitch"):
            raise ValueError(f"Invalid CSV sequence at {row['record']}")
        body.extend(record(end[0] - start[0], end[1] - start[1], row["kind"] == "jump"))
        position = end
    # Only the ST field is needed by the diagnostic.
    header = f"{'':20}ST:{len(body) // 3 + 1:7}".encode().ljust(512)
    return header + body + b"\x00\x00\xf3"


class HoleRouteRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        doc = parse((DIAG / "tests/hole/input.svg").read_bytes())[0]
        cls.doc = execute(doc, "node", index=2, node=0, point=[7, 8])
        with (DIAG / "reports/hole-route.csv").open(encoding="utf8", newline="") as f:
            rows = list(csv.DictReader(f))
        cls.before = replay([r for r in rows if r["stage"] == "before"])
        cls.expected = replay([r for r in rows if r["stage"] == "after"])

    def test_route_and_preflight(self):
        after, edits = reroute(self.doc, self.before, extra_mm=0.2)
        self.assertEqual([e[0] for e in edits], [153, 227, 773])
        self.assertEqual(after, self.expected)
        self.assertEqual(reroute(self.doc, after, extra_mm=0.2), (after, []))
        colors = ["#18475B", "#CB8043", "#F0DBB4"]
        folder = ROOT / f"hole-test-{uuid4().hex}"
        folder.mkdir()
        try:
            (folder / "design.svg").write_bytes(svg(self.doc))
            (folder / "threads.txt").write_text("\n".join(colors), encoding="utf8")
            for stage, data, blue_count, crossings in (
                ("before", self.before, 1119, 3),
                ("after", after, 1122, 0),
            ):
                with self.subTest(stage=stage):
                    (folder / "design.dst").write_bytes(data)
                    report = audit(self.doc, folder)
                    self.assertEqual([b["count"] for b in report["blocks"]],
                                     [blue_count, 187, 21])
                    details = report["holes"][0]["details"]
                    for key, expected in (
                        ("interior_points", [0, 187, 0]),
                        ("stitch_segments", [crossings, 186, 0]),
                        ("jump_segments", [1, 1, 1]),
                    ):
                        hits = [d["rgb"] for d in details[key]]
                        self.assertEqual([hits.count(c) for c in colors], expected, key)
                    self.assertEqual(report["hole_preflight"], "blocked")
                    out = folder / f"{stage}.zip"
                    with self.assertRaisesRegex(ValueError, "停止打包"):
                        package(self.doc, folder, out)
                    self.assertFalse(out.exists())
        finally:
            shutil.rmtree(folder)

    def test_budget_rejections(self):
        for extra, cap, failure in ((0.1, 3, 153), (0.2, 2, 773)):
            with self.subTest(extra=extra, cap=cap):
                with self.assertRaisesRegex(ValueError, f"exhausted at {failure}$"):
                    reroute(self.doc, self.before, extra_mm=extra, max_edits=cap)
