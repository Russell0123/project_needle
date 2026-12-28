"""Headless callback regression; no Tk window or renderer required."""

from copy import deepcopy
import unittest

from workspace_ui import Workspace


class Control:
    def __init__(self):
        self.row = -1
        self.val = ""
        self.settings = {}

    def config(self, **changes):
        self.settings.update(changes)

    def current(self, row=None):
        if row is None:
            return self.row
        self.row = row
        self.val = self.settings["values"][row]

    def set(self, val):
        self.row = -1
        self.val = val

    def yview_moveto(self, pos):
        pass


class Harness(Workspace):
    def __init__(self, objects, index):
        self.doc = {"objects": objects}
        self.index = index
        self.parts = "test"
        self.allowed = True
        self.refresh_count = 0
        self.layer = Control()
        self.layer_member = Control()
        self.layer_summary = Control()
        self.inspector = Control()
        self.layers()

    def ready(self):
        return self.allowed

    def refresh(self):
        self.refresh_count += 1
        self.layers()


def obj(group=None, ident=None, color="#445588"):
    return {"svg_layer": group, "svg_id": ident, "color": color}


class LayerTests(unittest.TestCase):
    def test_nonadjacent_members_keep_sequence_and_select_global_object(self):
        objects = [obj("刺繡", "a"), obj("底圖", "b"), obj("刺繡", "c")]
        before = deepcopy(objects)
        w = Harness(objects, 0)
        self.assertEqual(w.layer_members, [0, 2])
        self.assertEqual(w.layer_summary.settings["text"], "本層物件：2")
        self.assertEqual(w.layer_member.settings["values"], ["01 · a · #445588", "03 · c · #445588"])
        w.layer_member.current(1)
        w.jump_layer_member(None)
        self.assertEqual((w.index, w.refresh_count, w.parts), (2, 1, None))
        self.assertEqual(w.layer_member.current(), 1)
        self.assertEqual(objects, before)

    def test_switch_group_and_guard_refused_edit(self):
        w = Harness([obj("甲"), obj("乙"), obj("甲")], 0)
        w.layer.current(1)
        w.jump_layer(None)
        self.assertEqual(w.index, 1)
        w.allowed = False
        w.layer.current(0)
        w.jump_layer(None)
        self.assertEqual(w.index, 1)
        self.assertEqual(w.layer.current(), 1)
        w.allowed = True
        w.index = 2
        w.layers()
        w.allowed = False
        w.layer_member.current(0)
        w.jump_layer_member(None)
        self.assertEqual(w.index, 2)
        self.assertEqual(w.layer_member.current(), 1)

    def test_empty_and_manual_group_separate_from_same_named_svg_layer(self):
        w = Harness([], -1)
        self.assertEqual(w.layer_member.settings["state"], "disabled")
        self.assertEqual(w.layer_member.val, "")
        w.doc["objects"] = [obj(), obj("手繪／未分層")]
        w.index = 0
        w.layers()
        self.assertEqual(w.layer_groups, [[0], [1]])
        self.assertEqual(len(set(w.layer.settings["values"])), 2)
        w.index = -1
        w.layers()
        self.assertEqual(w.layer_member.settings["state"], "disabled")
        self.assertEqual(w.layer.val, "尚未選取物件")


if __name__ == "__main__":
    unittest.main()
