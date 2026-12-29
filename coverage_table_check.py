"""Check the committed table without regenerating or modifying it."""
import json
import unittest

from coverage_table import ROOT, SOURCE, TABLE, render


class CoverageTable(unittest.TestCase):
    def test_sync(self):
        rows = json.loads(SOURCE.read_text("utf8"))
        self.assertEqual(len(rows), len({r["id"] for r in rows}))
        self.assertEqual(TABLE.read_text("utf8"), render(rows))
        for row in rows:
            for key in ("files", "checks"):
                self.assertTrue(row[key], row["id"])
                for path in row[key]:
                    self.assertTrue((ROOT / path).is_file(), path)


if __name__ == "__main__":
    unittest.main()
