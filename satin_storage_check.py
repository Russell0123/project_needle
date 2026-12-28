"""Run on the isolated desktop via quiet.py."""

import json
import shutil
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import production
from studio import Studio


def check(app, folder):
    demo = json.loads(Path("studio_demo.json").read_bytes())["objects"][-1]
    old = demo["params"]
    enabled = dict(old, edge_base=True, zig_base=True, split_mm=7)
    path = folder / "satin.json"
    preset = folder / "legacy.preset.json"

    def save(expected):
        assert app.write(path)
        assert json.loads(path.read_bytes())["objects"][0]["params"] == expected

    app.start("satin")
    app.satin_input.order.set("rails")  # studio_demo.json lists one whole side first
    app.draft = demo["points"]
    app.draw()
    app.finish()
    save(old)
    with patch("production.simpledialog.askstring", return_value="test"), patch(
        "production.filedialog.asksaveasfilename", return_value=str(preset)
    ):
        production.preset(app, True)
    assert json.loads(preset.read_bytes())["params"] == old
    for key in ("edge_base", "zig_base"):
        app.toggles[key].invoke()
    app.vars["split_mm"].set("7")
    assert app.apply()
    save(enabled)
    with patch("studio.filedialog.askopenfilename", return_value=str(path)):
        app.open()
    assert not app.history and app.doc["objects"][0]["params"] == enabled
    assert app.vars["edge_base"].get() and app.vars["zig_base"].get()
    assert float(app.vars["split_mm"].get()) == 7
    with patch("production.filedialog.askopenfilename", return_value=str(preset)):
        production.preset(app, False)
    save(old)
    app.undo()
    save(enabled)
    app.redo()
    save(old)
    app.undo()
    for key in ("edge_base", "zig_base"):
        app.toggles[key].invoke()
    app.vars["split_mm"].set("0")
    assert app.apply()
    save(old)
    print("PASS legacy params, enabled reopen, preset, undo/redo, disabled omission")


if __name__ == "__main__":
    folder = Path("output") / uuid4().hex
    folder.mkdir(parents=True)
    try:
        with patch("studio.tempfile.TemporaryDirectory") as tmp:
            tmp.return_value.name = str(folder)
            app = Studio()
        try:
            check(app, folder)
        finally:
            app.pool.shutdown()
            app.destroy()
    finally:
        shutil.rmtree(folder)
