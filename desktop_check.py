"""Exercise real Tk widgets. Substitute only native file/color dialogs."""

from tempfile import TemporaryDirectory
from unittest.mock import patch
from pathlib import Path
import sys
import subprocess
from desktop import Editor, export

with TemporaryDirectory() as temp:
    root = Path(temp)
    app = Editor()
    app.update()
    assert app.pitch["state"] == "disabled"
    c = app.canvas
    a, b, r, d = c.bbox("obj1")
    for event in ("<Motion>", "<Button-1>", "<ButtonRelease-1>"):
        c.event_generate(event, x=(a + r) // 2, y=(b + d) // 2)
    app.update()
    assert app.index == 1
    with patch("desktop.colorchooser.askcolor", return_value=(None, "#DB526A")):
        app.swatch.invoke()
    app.vars["pitch"].set("1")
    app.vars["x"].set("28")
    app.apply_button.invoke()
    modified = app.data
    sun = modified["objects"][1]
    assert (
        sun["box"] == [28, 7, 39, 18]
        and sun["pitch"] == 1
        and sun["color"] == "#DB526A"
    )
    click = lambda name: app.buttons[name].invoke()
    click("針跡預覽")
    app.update()
    assert len(c.find_withtag("obj1")) == 61
    if "--capture" in sys.argv:
        subprocess.run(
            ["import", "-window", str(app.winfo_id()), "desktop.png"], check=True
        )
    click("復原")
    assert app.data == app.saved and len(c.find_withtag("obj1")) == 116
    click("針跡預覽")
    app.rows.selection_clear(0, "end")
    app.rows.selection_set(2)
    app.rows.event_generate("<<ListboxSelect>>")
    assert app.index == 2
    app.vars["x"].set("22")
    assert not app.apply_fields() and app.data == app.saved
    app.vars["x"].set("5")
    app.vars["step"].set("1.5")
    app.apply_button.invoke()
    expected = app.data
    assert expected["objects"][2]["points"][0] == [5, 39]
    path = str(root / "重開.json")
    with patch("desktop.filedialog.asksaveasfilename", return_value=path):
        click("另存")
    click("範例")
    assert app.data != expected
    with patch("desktop.filedialog.askopenfilename", return_value=path):
        click("開啟")
    assert app.data == expected
    with patch("desktop.filedialog.askdirectory", return_value=temp):
        click("匯出")
    actual = next(root.glob("Needle-*"))
    export(expected, root / "reference")
    for name in ["design.svg", "design.dst", "threads.csv", "design.json"]:
        assert (actual / name).read_bytes() == (root / "reference" / name).read_bytes()
    app.destroy()
    print(
        "PASS Tk canvas/list, fill, color, move, preview, undo, bounds, run, reopen, export x4"
    )
