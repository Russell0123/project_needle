"""Replay raw exports without requiring an Ink/Stitch installation."""

import json
from math import dist
from dst_audit import records
import shutil
import unittest
from copy import deepcopy
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
from contextlib import nullcontext
from importlib.util import find_spec

import hole_detour
import hole_route_regression_check as fixture
from pn03.needle import record
from sample_pack import package
from studio_core import render, svg
from studio_dst_check import decode


class DetourTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.HoleRouteRegression.setUpClass()
        cls.case = fixture.HoleRouteRegression

    def setUp(self):
        self.folder = Path(__file__).resolve().parent / uuid4().hex
        self.folder.mkdir()
        self.addCleanup(shutil.rmtree, self.folder)
        self.path = self.folder / "design.dst"

    def run_case(self, doc, raw):
        self.path.write_bytes(raw)
        (self.folder / "design.svg").write_bytes(svg(doc))
        (self.folder / "threads.txt").write_text(
            "\n".join(o["color"] for o in doc["objects"]), encoding="utf8")
        return hole_detour.finish(doc, self.folder)

    def test_three_colors(self):
        result = self.run_case(self.case.doc, self.case.before)
        self.assertEqual([e["original"] for e in result["detours"]], [153, 227, 773])
        self.check_edits(self.case.before, result)
        self.assertFalse(result["hole_blockers"])
        package(self.case.doc, self.folder, BytesIO())

    def check_edits(self, raw, result, path=None):
        new = (path or self.path).read_bytes()
        events = list(records(new))
        self.assertTrue(result["detours"])
        old_offset = new_offset = 512
        for edit in result["detours"]:
            left, right = edit["replaced"]
            start = 512 + (left-1)*3
            length = start - old_offset
            self.assertEqual(raw[old_offset:start], new[new_offset:new_offset+length])
            i = (new_offset + length - 512)//3
            lengths = [dist(a, b)/10 for _, k, a, b in events[i:i+2] if k == "stitch"]
            self.assertEqual(len(lengths), 2)
            self.assertGreaterEqual(min(lengths), 0.3)
            self.assertAlmostEqual(min(lengths), edit["min_mm"], places=6)
            old_offset = 512 + right*3
            new_offset += length + 6
        self.assertEqual(raw[old_offset:], new[new_offset:])
        self.assertEqual(int(new[23:30])-int(raw[23:30]), (len(new)-len(raw))//3)

    def test_legacy_badge_stream(self):
        src = Path(__file__).resolve().parent / "example/badge/before"
        doc = json.loads((src / "project.json").read_bytes())
        raw = (src / "design.dst").read_bytes()
        result = self.run_case(doc, raw)
        self.assertEqual([e["original"] for e in result["detours"]], [436, 455])
        self.check_edits(raw, result)

    @unittest.skipUnless(find_spec("pyembroidery"), "requires Studio dependencies")
    def test_render_replay(self):
        for name in ("svg/after", "commands/unsafe", "rungs/crossing", "rungs/movement"):
            src = Path(__file__).resolve().parent / "example" / name
            doc = json.loads((src / "project.json").read_bytes())
            dest = self.folder / src.name

            def replay(source, folder, cli):
                self.assertEqual(source.read_bytes(), (src / "design.svg").read_bytes())
                folder.mkdir()
                for f in ("design.svg", "design.dst", "threads.txt"):
                    shutil.copyfile(src / f, folder / f)

            with patch("studio_core.export", replay), patch(
                "studio_core.tempfile.TemporaryDirectory", return_value=nullcontext(self.folder)
            ):
                render(doc, dest)
            report = json.loads((dest / "audit.json").read_bytes())
            self.assertEqual(json.loads(json.dumps(package(doc, dest, BytesIO()))), report)
            if name == "svg/after":
                self.assertEqual((dest / "design.dst").read_bytes(), (src / "design.dst").read_bytes())
                continue
            before, after = decode(src / "design.dst"), decode(dest / "design.dst")
            owner = 1 if name == "commands/unsafe" else 0
            for i, block in enumerate(before):
                if i != owner:
                    self.assertEqual(block, after[i])
            self.check_edits((src / "design.dst").read_bytes(), report, dest / "design.dst")
            self.assertFalse(report["hole_blockers"])

    def test_no_hole(self):
        doc = deepcopy(self.case.doc)
        del doc["objects"][0]["hole"]
        result = self.run_case(doc, self.case.before)
        self.assertEqual(result["hole_preflight"], "not_applicable")
        self.assertEqual(self.path.read_bytes(), self.case.before)

    def diamond(self, first=True, deep=False):
        doc = deepcopy(self.case.doc)
        obj = doc["objects"][0]
        obj["hole"] = [[25, 24], [26, 25], [25, 26], [24, 25]]
        other = deepcopy(obj)
        other["color"] = "#AA4400"
        # Concave, off-grid tip. The first block may legally cover this hole.
        other["hole"] = [[25, 23.99], [26, 25], [25, 24.7], [24, 25]]
        doc["objects"] = [obj, other]
        if not first:
            del obj["hole"]
        y = 0 if deep else -9
        body = record(-12, -16, True) + record(0, 1) + record(0, 15+y) + record(24, 0)
        body += b"\x00\x00\xc3" + record(0, -15-y, True) + record(0, 15+y) + record(-24, 0)
        raw = b" "*20 + b"ST:      9".ljust(492) + body + b"\x00\x00\xf3"
        return doc, raw

    def test_two_holes_and_second_color(self):
        for first in (True, False):
            doc, raw = self.diamond(first)
            result = self.run_case(doc, raw)
            self.assertFalse(result["hole_blockers"], result.get("detour_error"))
            self.assertEqual([e["object"] for e in result["detours"]],
                             [1, 2] if first else [2])
            self.assertLessEqual(result["max_stitch_mm"], 3)
            if not first:
                self.assertEqual(raw[512:527], self.path.read_bytes()[512:527])
            package(doc, self.folder, BytesIO())

    def test_deep_cut_stays_blocked(self):
        doc, raw = self.diamond(deep=True)
        result = self.run_case(doc, raw)
        self.assertIn("detour_error", result)
        self.assertEqual(raw, self.path.read_bytes())
        with self.assertRaisesRegex(ValueError, "停止打包"):
            package(doc, self.folder, BytesIO())

    def test_shared_block_rejected_before_repair(self):
        doc, raw = self.diamond()
        report = dict(hole_blockers=[dict(category="unknown", record=4, object=1)],
                      bounds_tenths_mm=[[-12, 12], [-15, -9]])
        with self.assertRaisesRegex(ValueError, "非單一主人"):
            hole_detour.repair(doc, raw, report)

    def test_outside_corner_rejected_even_without_edge_intersection(self):
        doc, _ = self.diamond()
        obj = doc["objects"][0]
        # Deliberately inconsistent outer contour: both endpoints and the
        # entire proposed path are outside, so edge tests alone cannot help.
        obj["points"] = [[5, 5], [9, 5], [9, 9], [5, 9]]
        with self.assertRaisesRegex(ValueError, "無符合"):
            hole_detour.corner(obj, (-12, -9), (12, -9), [(-12, 12), (-15, -9)])

    def test_fallback_between_jumps(self):
        doc, _ = self.diamond()
        raw = (b" "*20 + b"ST:      4".ljust(492) + record(-2, -9, True)
               + record(4, 0) + record(1, 0, True) + b"\x00\x00\xf3")
        report = dict(hole_blockers=[dict(category="owner", record=2, object=1)],
                      bounds_tenths_mm=[[-12, 12], [-15, -9]])
        fixed, edits = hole_detour.repair(doc, raw, report)
        self.assertEqual(edits[0]["replaced"], [2, 2])
        self.assertAlmostEqual(edits[0]["min_mm"], 8**0.5 / 10, places=6)
        self.assertEqual(fixed[512:515], raw[512:515])
        self.assertEqual(fixed[-6:], raw[-6:])

    def test_corrupt_corner_is_rolled_back(self):
        doc, raw = self.diamond()
        with patch("hole_detour.corner", return_value=(0, -5)):
            result = self.run_case(doc, raw)
        self.assertIn("回讀", result["detour_error"])
        self.assertEqual(raw, self.path.read_bytes())
        self.assertEqual(result["hole_preflight"], "blocked")
