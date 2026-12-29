"""Run on the isolated desktop. No native file dialogs or renderer needed."""
import json
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from studio import Studio


@patch("studio.monotonic", return_value=100.0)
def check(app, clock):
    errors = []
    app.report_callback_exception = lambda *args: errors.append(args)
    doc = json.loads(Path("workstreams/05-windows/qa/QA/ridge.json").read_text("utf8"))
    app.saved = doc
    app.update_doc(doc, 0)
    app.update()
    rows = app.rows
    assert rows.get_children() == ("0", "1", "2")
    tall = rows.winfo_height()
    app.geometry("%dx%d" % app.minsize())
    app.update()
    assert tall >= rows.winfo_height()
    assert "套用" not in app.buttons
    app.parts = [("#112233", [(0, 0), (1, 1)])]
    app.cache = Path("unused")
    app.draw()
    with patch.object(app.pool, "submit") as submit:
        for color in ("#CC3344", "#FFFFFF"):
            app.vars["color"].set(color)
            app.update()
            assert app.doc["objects"][0]["color"] == color
            assert app.buttons["設計色"]["bg"] == color
            assert color in app.row_tips[0]
            assert app.c.itemcget(app.c.find_withtag("obj0")[0], "fill") == color
        chip = app.chips[0]  # 色塊靠右，左邊留給提醒的橘線
        assert chip.get(chip.width()-2, 1) == (255, 255, 255)
        assert chip.get(chip.width()-1, 0) != (255, 255, 255)
        assert not app.parts and not app.cache and "預覽已過期" in app.state_label["text"]
        submit.assert_not_called()
    assert len(app.history) == 1
    app.undo()
    assert app.doc == doc and app.state_label["text"] == "已儲存"
    app.redo()
    assert app.doc["objects"][0]["color"] == "#FFFFFF"
    entry = app.entries["pitch"]
    entry.focus_force()
    app.update()
    app.vars["pitch"].set(".")
    app.update()
    assert not app.errors["pitch"].winfo_manager()
    assert app.doc["objects"][0]["params"]["pitch"] == 0.45
    app.vars["pitch"].set("99")
    entry.event_generate("<Return>")
    app.update()
    assert app.errors["pitch"].winfo_ismapped() and "介於" in app.errors["pitch"]["text"]
    assert app.doc["objects"][0]["params"]["pitch"] == 0.45
    rows.selection_set("1")
    app.update()
    assert rows.selection() == ("0",) and app.index == 0
    clock.return_value = 110.0
    app.vars["pitch"].set("0.62")
    app.c.focus_force()
    app.update()
    assert app.doc["objects"][0]["params"]["pitch"] == 0.62
    assert "0.62" in app.row_tips[0]
    assert not app.errors["pitch"].winfo_manager()
    entry.focus_force()
    app.update()
    clock.return_value = 110.99
    app.vars["pitch"].set("0.68")
    entry.event_generate("<Return>")
    app.update()
    assert app.doc["objects"][0]["params"]["pitch"] == 0.68
    app.undo()
    assert app.doc["objects"][0]["params"]["pitch"] == 0.45
    for now, value in ((120.0, "0.62"), (121.01, "0.68")):
        clock.return_value = now
        entry = app.entries["pitch"]
        entry.focus_force()
        app.update()
        app.vars["pitch"].set(value)
        entry.event_generate("<Return>")
        app.update()
        assert app.doc["objects"][0]["params"]["pitch"] == float(value)
    for expected in (0.62, 0.45):
        app.undo()
        assert app.doc["objects"][0]["params"]["pitch"] == expected
    print("PASS undo 0.99s one step, 1.01s two steps")
    before = app.doc["objects"][0]["params"]["base"]
    app.toggles["base"].invoke()
    assert app.doc["objects"][0]["params"]["base"] != before
    app.undo()
    with patch("studio.colorchooser.askcolor", return_value=(None, "#224466")):
        app.buttons["設計色"].invoke()
    assert app.doc["objects"][0]["color"] == "#224466"
    print("PASS color, contrast border, history, numeric confirmation, stale preview")

    grouped = deepcopy(doc)
    for i, layer in enumerate(("A", "B", "A")):
        grouped["objects"][i].update(svg_layer=layer, svg_id=f"piece{i}")
    before = deepcopy(grouped)
    app.update_doc(grouped, 0)
    app.update()
    assert rows.get_children("group0") == ("0", "2")
    assert "2 件" in rows.item("group0", "text")
    for row, expected in (("group1", 1), ("group0", 0), ("2", 2)):
        rows.selection_set(row)
        app.update()
        assert app.index == expected and rows.selection() == (str(expected),)
        assert f"piece{expected}" in rows.item(str(expected), "text")
    assert app.doc == before and not errors, errors
    print("PASS single expanding tree, group navigation, global order")

    width = app.c.winfo_width()
    app.start("run")
    app.update()
    assert app.guide.winfo_ismapped() and "平針" in app.instructions["text"]
    assert rows.winfo_ismapped() and not app.inspector.winfo_ismapped()  # 定稿第九版：清單留著，只換設定區
    assert app.c.winfo_width() == width
    app.draft = [[1, 1], [2, 2]]
    app.draw()
    assert app.guide_finish["state"] == "normal"
    app.reset()
    app.update()
    assert rows.winfo_ismapped() and app.inspector.winfo_ismapped()
    app.undo()
    app.update()
    assert app.guide.winfo_ismapped() and not app.inspector.winfo_ismapped()
    assert not errors, errors
    print("PASS drawing guide, cancel and restore")


if __name__ == "__main__":
    with patch("studio.tempfile.TemporaryDirectory"):
        app = Studio()
    try:
        check(app)
    finally:
        app.pool.shutdown()
        app.destroy()
