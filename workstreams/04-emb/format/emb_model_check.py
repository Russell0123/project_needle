"""Offline Studio -> JSON intermediate -> Studio regression."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from studio_core import KINDS, CLOSED, blank, defaults, validate
from emb_model import from_studio, to_studio


def fixture():
    doc = blank()
    for k in KINDS:
        pts = [[5, 5], [35, 5], [35, 25], [5, 25]] if k in CLOSED else [[5, 5], [8, 5]]
        if k == "satin":
            pts = [[5, 5], [35, 5], [5, 9], [35, 9]]
        obj = dict(kind=k, color="#abC123", points=pts, params=defaults(k))
        if k == "satin":
            obj["params"].update(edge_base=True, zig_base=True, split_mm=7, pull_mm=0.2)
        if k == "fill":
            obj["params"].update(pitch=0.4, angle=32, around_holes=True)
            obj["holes"] = [[[x, 8], [x+4, 8], [x+4, 12], [x, 12]] for x in (8, 21)]
            doc["version"] = 3
        doc["objects"].append(obj)
    return doc


class TestModel(unittest.TestCase):
    def roundtrip(self, doc):
        before = json.dumps(doc, allow_nan=False)
        model = json.loads(json.dumps(from_studio(doc), allow_nan=False))
        for n, (src, item) in enumerate(zip(doc["objects"], model["objects"]), 1):
            self.assertEqual(item["order"], n)
            self.assertEqual(item["stitch"], src["kind"])
            self.assertEqual(item["parameters"], src["params"])
            self.assertEqual(item["color"], src["color"])
            self.assertEqual(item["points_mm"], src["points"])
            self.assertEqual(item["holes_mm"], src.get("holes", [src["hole"]] if src.get("hole") else []))
        result = to_studio(model)
        validate(result)
        self.assertEqual(json.dumps(result), before)
        self.assertEqual(json.dumps(doc), before)

    def test_kinds(self):
        self.roundtrip(blank())
        doc = fixture()
        self.roundtrip(doc)
        print("PASS", len(KINDS), *KINDS)

    def test_designs(self):
        count = 0
        for path in [*ROOT.glob("*.json"), *(ROOT/"example").rglob("*.json"),
                     *(ROOT/"workstreams").rglob("*.json")]:
            doc = json.loads(path.read_text("utf-8-sig"))
            if isinstance(doc, dict) and doc.get("version") in (2, 3) and "objects" in doc:
                with self.subTest(file=str(path.relative_to(ROOT))):
                    self.roundtrip(doc)
                count += 1
        self.assertGreaterEqual(count, 37)
        print("Studio designs", count)

    def test_loss(self):
        doc = fixture()
        model = from_studio(doc)
        fill = next(o for o in model["objects"] if o["stitch"] == "fill")
        del fill["parameters"]["pitch"]
        with self.assertRaises(ValueError):
            to_studio(model)
        model = from_studio(doc)
        satin = next(o for o in model["objects"] if o["stitch"] == "satin")
        del satin["parameters"]["pull_mm"]
        with self.assertRaises(ValueError):
            to_studio(model)
        model = from_studio(doc)
        del model["objects"][0]["color"]
        with self.assertRaises(ValueError):
            to_studio(model)
        model = from_studio(doc)
        model["objects"].reverse()
        with self.assertRaises(ValueError):
            to_studio(model)
        self.assertEqual(doc, fixture())


if __name__ == "__main__":
    unittest.main(verbosity=2)
