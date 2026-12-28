"""PN-03 regression tests for stitch bounds after rounding to the DST grid."""

import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from needle import plan, split

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


class QuantizationTest(unittest.TestCase):
    def test_preserves_valid_subdivision(self):
        self.assertEqual(list(split((0, 0), (12, 0), 5)), [(4, 0), (8, 0), (12, 0)])
        self.assertEqual(list(split((3, 4), (3, 4), 5)), [])

    def test_diagonals_respect_rounded_step_limit(self):
        for start, end in [
            ((-150, -150), (-50, -50)),
            ((-50, -50), (-150, -150)),
            ((-150, -50), (-50, -150)),
            ((0, 0), (80, 31)),
            ((0, 0), (86, 51)),
        ]:
            for limit in (2, 2.1, 5, 20, 25, 30, 50, 100):
                with self.subTest(start=start, end=end, limit=limit):
                    path = [start, *split(start, end, limit)]
                    self.assertEqual(path[-1], end)
                    self.assertLessEqual(
                        max(math.dist(a, b) for a, b in zip(path, path[1:])), limit
                    )

    def test_plan_enforces_step_for_diagonal_run(self):
        design = {
            "units": "mm",
            "version": 1,
            "objects": [{
                "id": "diagonal",
                "kind": "run",
                "color": "#123456",
                "step": 0.2,
                "points": [[10, 10], [20, 20]],
            }],
        }
        path = plan(design)[0][0][2]
        self.assertEqual((path[0], path[-1]), ((-150, -150), (-50, -50)))
        self.assertLessEqual(max(math.dist(a, b) for a, b in zip(path, path[1:])), 2)

    def test_original_cli_golden_files(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)

            def run(source, target, *options):
                subprocess.run(
                    [sys.executable, HERE / "needle.py", source, target, *options],
                    check=True,
                )

            before, after = folder / "before", folder / "after"
            run(HERE / "demo.json", before)
            run(before / "design.json", after, "--edit", "sun", "pitch", "1")
            for out in (before, after):
                for name in ("design.json", "design.svg", "design.dst", "threads.csv"):
                    self.assertEqual(
                        (out / name).read_bytes(),
                        (ROOT / "example" / "pn03" / out.name / name).read_bytes(),
                    )


if __name__ == "__main__":
    unittest.main()
