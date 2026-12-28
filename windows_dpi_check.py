"""Run from repo root. Only --gui opens a window."""
import argparse
import ctypes
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock

from workspace_ui import window_sizes
from studio import Studio, enable_windows_dpi
from studio_core import execute, render, svg


def drag(factor):
    # Exercise real navigation and release with integer Tk event coordinates.
    view = Studio.__new__(Studio)
    view.dpi_factor = factor
    view.c = Mock()
    view.c.winfo_width.return_value = int(800 * factor)
    view.c.winfo_height.return_value = int(600 * factor)
    view.dx, view.dy, view.zoom = 12, -8, 1
    view.drawing_tools, view.buttons = {}, {"選取": Mock(), "平移": Mock()}
    view.percent = view.draw = view.update_state = Mock()
    view.panning = False
    view.mode = None
    view.navigation()
    assert abs(view.scale - 10.76 * factor) < 1e-8
    view.doc = json.loads(Path("sample-badge.json").read_text(encoding="utf8"))
    view.index = view.drag = 0

    def change(op, **args):
        view.doc = execute(view.doc, op, index=view.index, **args)

    view.change = change
    for point in ([3, 10], [25, 25], [43.2, 38.6], [4, 11]):
        x, y = view.screen(*point)
        event = SimpleNamespace(x=round(x), y=round(y))
        assert view.point(event) == point
    view.motion(event)
    view.draw.assert_called_with([4, 11])
    view.release(event)
    assert view.doc["objects"][0]["points"][0] == [4, 11]
    return view.doc


def controls(parent):
    for widget in parent.winfo_children():
        if widget.winfo_class() == "Frame" and widget.winfo_manager():
            yield from controls(widget)
        elif widget.winfo_class() not in ("Canvas", "Menu") and widget.winfo_manager():
            # Canvas contents are scrollable, not fixed startup controls.
            yield widget


def clipped_controls(app, width, height):
    for widget in controls(app):
        x, y = widget.winfo_rootx(), widget.winfo_rooty()
        w, h = widget.winfo_width(), widget.winfo_height()
        ok = (widget.winfo_viewable() and w >= widget.winfo_reqwidth()
              and h >= widget.winfo_reqheight() and 0 <= x <= width-w
              and 0 <= y <= height-h)
        parent = widget.master
        while parent:
            left, top = parent.winfo_rootx(), parent.winfo_rooty()
            ok = (ok and left <= x <= left + parent.winfo_width()-w
                  and top <= y <= top + parent.winfo_height()-h)
            parent = parent.master
        if not ok:
            yield (widget.cget("text") if "text" in widget.keys() else "") or str(widget)


def gui():
    app = Studio()
    try:
        app.update()
        width, height = app.winfo_screenwidth(), app.winfo_screenheight()
        print("screen", width, height, "dpi", app.winfo_fpixels("1i"))
        failures = {}
        for name, target in zip(("default", "minimum"),
                                window_sizes(width, height, app.dpi_factor)):
            if name == "minimum":
                app.geometry("%dx%d" % app.minsize())
                app.update()
            actual = app.winfo_width(), app.winfo_height()
            clipped = list(clipped_controls(app, width, height))
            print(name, actual, "expected", target, "clipped", clipped)
            if clipped or actual != target:
                failures[name] = (actual, target, clipped)
        assert not failures, failures
    finally:
        app.destroy()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--gui", action="store_true")
    parser.add_argument("--dst", action="store_true")
    args = parser.parse_args()
    enable_windows_dpi()
    if os.name == "nt":
        assert ctypes.windll.user32.IsProcessDPIAware()
        print("PASS Windows DPI aware")
    assert window_sizes(2560, 1600, 1) == ((1440, 1040), (980, 620))
    assert window_sizes(2560, 1600, 1.5) == ((2160, 1486), (1470, 930))
    assert window_sizes(1366, 768, 1) == ((1342, 692), (980, 620))
    assert window_sizes(1366, 768, 1.5) == ((1330, 654), (1330, 654))
    a, b = drag(1.0), drag(1.5)
    assert a == b and svg(a) == svg(b)
    print("PASS simulated 1.0/1.5 coordinates, drag, SVG")
    if args.dst:
        with TemporaryDirectory() as tmp:
            paths = [Path(tmp) / name for name in ("100", "150")]
            for doc, path in zip((a, b), paths):
                render(doc, path)
            first, second = [(p / "design.dst").read_bytes() for p in paths]
            assert first and first == second
            print("PASS identical DST bytes", len(first))
    if args.gui:
        gui()
