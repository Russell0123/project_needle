import unittest
import pyembroidery as pe
from emb_reference import normalize, difference


class Reference(unittest.TestCase):
    def test_origin_blocks(self):
        a = normalize([(100,0,pe.JUMP),(2,4,pe.NEEDLE_SET),(2,4,pe.STITCH),
                       (5,6,pe.COLOR_CHANGE),(5,6,pe.STITCH),(0,0,pe.END)])
        self.assertEqual(a[0],dict(width=.3,height=.2,blocks=2,stitches=2,jumps=1))
        self.assertEqual(a[1],[(0,0,1),(.3,.2,2)])
        b = normalize([(-1,-4,pe.STITCH),(0,0,pe.COLOR_CHANGE),(2,-2,pe.STITCH)])
        self.assertEqual(difference(a,b)[0]["match_pct"],100)

    def test_negative(self):
        def make(x):
            return normalize([(0,0,pe.STITCH),(x,0,pe.STITCH)])
        self.assertTrue(difference(make(10),make(12))[0]["reliable"])
        self.assertFalse(difference(make(10),make(13))[0]["reliable"])
        changed = normalize([(0,0,pe.STITCH),(0,0,pe.COLOR_CHANGE),(10,0,pe.STITCH)])
        self.assertFalse(difference(make(10),changed)[0]["reliable"])
        extra = normalize([(0,0,pe.STITCH),(5,0,pe.STITCH),(10,0,pe.STITCH)])
        report, rows = difference(make(10),extra)
        self.assertEqual((report["within_01"],report["total"],report["missing"]),(1,3,1))
        self.assertEqual(rows[-1][1],"missing_left")


if __name__=="__main__":
    unittest.main()
