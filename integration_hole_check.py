"""Headless smoke checks for single-hole SVG, exact geometry and merged UI."""
import unittest
from svg_import import parse
from route_audit import penetrates
from workspace_layers_check import LayerTests  # included in unittest discovery


def svg(d, rule="evenodd"):
    return '''<svg xmlns="http://www.w3.org/2000/svg" width="40mm" height="40mm"
        viewBox="0 0 40 40"><path fill="#a34" fill-rule="%s" d="%s"/></svg>''' % (rule, d)


outer = "M1 1 H39 V39 H1 Z"
hole = "M10 10 H30 V30 H10 Z"


class HoleIntegration(unittest.TestCase):
    def test_one_hole_and_rejections(self):
        doc, width, height = parse(svg(outer + hole).encode())
        self.assertEqual((width, height), (40, 40))
        self.assertEqual(len(doc["objects"]), 1)
        self.assertEqual(len(doc["objects"][0]["hole"]), 4)
        for bad in (svg(outer + hole, "nonzero"), svg(outer + hole + hole),
                    svg(outer + " M0 0 H8 V8 H0 Z"), svg(outer + " M10 10 H30 V30 H10")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse(bad.encode())
        self.assertEqual(len(parse(svg(outer).encode())[0]["objects"]), 1)

    def test_open_interior_not_just_landing_points(self):
        ring = [(10, 10), (30, 10), (30, 30), (10, 30)]
        self.assertTrue(penetrates((9, 11), (11, 9 + 2), ring))
        self.assertTrue(penetrates((9, 20), (31, 20), ring))
        self.assertFalse(penetrates((9, 10), (31, 10), ring))
        self.assertFalse(penetrates((9, 9), (31, 9), ring))


if __name__ == "__main__":
    unittest.main()
