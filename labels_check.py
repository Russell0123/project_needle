"""純文字回歸測試，無視窗。"""
import unittest
from unittest.mock import patch

import studio_core as core
from thread_plan import LABELS
from labels import object_label, stats_label, tip


class Labels(unittest.TestCase):
    def test_kinds(self):
        for key, label in core.DISPLAY_KINDS.items():
            with self.subTest(kind=key):
                obj = dict(kind=key, color="#ffffff", params=core.defaults(key),
                           svg_layer="底層", thread={"needle":"3"})
                self.assertEqual(object_label(obj, 2), f"02 {label}")
                obj.update(name="花瓣", svg_id="old")
                self.assertEqual(object_label(obj, 2), f"02 {label} 花瓣")

    def test_name(self):
        self.assertEqual(object_label(None, None), "")
        self.assertEqual(object_label(dict(kind="run", name="  "), 1), "01 平針")
        obj = dict(kind="run", name="花"*100)
        for limit in (0,1,5,8,24):
            text = object_label(obj, 1, max_chars=limit)
            self.assertLessEqual(len(text), limit)
            if limit:
                self.assertTrue(text.endswith("…"))
        self.assertEqual(object_label(obj,1,8),"01 平針 花…")

    def test_stats(self):
        for empty in (None, {}, {"max_stitch_mm": None}):
            self.assertEqual(stats_label(empty), "還沒算預覽")
        self.assertEqual(stats_label(dict(max_stitch_mm=9,jumps=[{},{}])), "最長 9.0 mm，跳針 2 次")
        self.assertEqual(stats_label(dict(max_stitch_mm=0,jumps=[])), "最長 0.0 mm，沒有跳針")

    def test_fields(self):
        for field in (*core.FIELDS, *LABELS, "band", "auto", "cycles", "color"):
            with self.subTest(field=field):
                self.assertTrue(0 < len(tip(field)) <= 30)
        for field, (_, _, low, high, *_) in core.FIELDS.items():
            if low is None:
                self.assertIn("開／關", tip(field))
            else:
                self.assertIn(f"{low:g}", tip(field))
                self.assertIn(f"{high:g}", tip(field))
        self.assertIn("0.5–10", tip("split_mm"))
        self.assertEqual(tip(None), "")
        self.assertEqual(tip(""), "")
        label, default, _, _, kinds, attr = core.FIELDS["pitch"]
        with patch.dict(core.FIELDS, pitch=(label, default, 0.33, 4.2, kinds, attr)):
            self.assertIn("0.33–4.2", tip("pitch"))


if __name__ == "__main__":
    unittest.main()
