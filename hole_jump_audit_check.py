"""Synthetic DST records only. No machine or CLI required."""

import unittest

from hole_jump_audit import audit_jumps
from pn03.needle import record


HOLE = [(-2, -2), (2, -2), (2, 2), (-2, 2)]
CHANGE = b"\x00\x00\xc3"


def jump(dx, dy=0):
    return record(dx, dy, jump=True)


def report(body, allowed=(1,)):
    return audit_jumps(bytes(512) + body + b"\x00\x00\xf3", HOLE, allowed)


class JumpAudit(unittest.TestCase):
    def test_trim_candidates(self):
        marker = jump(2, 2) + jump(-4, -4) + jump(2, 2)
        body = record(-40, 0) + marker + jump(80) + jump(0)*3
        hit, = report(body)["jumps"]
        self.assertEqual((hit["record"], hit["block"]), (5, 1))
        self.assertEqual((hit["from_mm"], hit["to_mm"], hit["length_mm"]),
                         ([-4, 0], [4, 0], 8))
        self.assertEqual(hit["trim_before"], "short_return")
        self.assertEqual(hit["trim_after"], "three_zero_jumps")

    def test_no_marker_and_later_coverage(self):
        body = record(-40, 0) + jump(80)
        hit, = report(body)["jumps"]
        self.assertIsNone(hit["trim_before"])
        self.assertIsNone(hit["trim_after"])
        self.assertEqual(hit["float_if_uncut"], "risk")
        self.assertEqual(hit["later_coverage"], "none")
        body += record(-40, 0)
        self.assertEqual(report(body)["jumps"][0]["later_coverage"], "partial")
        covered = report(body + record(-40, 0))["jumps"][0]
        self.assertEqual(covered["later_coverage"], "full")
        self.assertEqual(covered["covering_records"], [3, 4])

    def test_start_inside(self):
        hit, = report(jump(40))["jumps"]
        self.assertTrue(hit["starts_inside"])
        self.assertEqual(hit["float_if_uncut"], "unknown_anchor")

    def test_boundary_only(self):
        self.assertEqual(report(record(-40, 20) + jump(80))["jumps"], [])

    def test_allowed_and_other_overlay(self):
        body = jump(-40) + CHANGE + record(40, 0) + CHANGE + record(10, 0)
        result = report(body, [2])
        self.assertEqual(result["all_forbidden"], dict(commands=2, points=2, segments=2))
        self.assertEqual(result["specified_overlay"], dict(commands=1, points=1, segments=1))
        self.assertEqual([h["block"] for h in result["stitch_hits"]], [2, 3])
        self.assertEqual(report(body, [2, 3])["specified_overlay"]["commands"], 0)
        self.assertEqual(report(body, [1])["specified_overlay"]["commands"], 2)

    def test_crossing_without_landing(self):
        result = report(jump(-40) + CHANGE + record(80, 0))
        self.assertEqual(result["specified_overlay"], dict(commands=1, points=0, segments=1))


if __name__ == "__main__":
    unittest.main()
