"""Windows: launch only through ../../control/quiet.py."""
import json
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
import tkinter as tk

import ruler
from route_audit import summary
from studio import Studio
from windows_dpi_check import clipped_controls


def footer_check(out, dpi):
    init = tk.Tk.__init__

    def scaled(root):
        init(root)
        root.tk.call("tk", "scaling", dpi / 72)

    with patch.object(tk.Tk, "__init__", scaled):
        app = Studio()

    def measure():
        app.update()
        c = app.c
        rulers = [(c.coords(i), c.itemcget(i, "text")) for i in c.find_withtag("ruler")]
        assert len(rulers) == 2 * (50 // ruler.step(app.scale, app.dpi_factor) + 1)
        return (app.status.master.winfo_height(), c.winfo_width(), c.winfo_height(), rulers)

    failures = []
    try:
        assert abs(app.winfo_fpixels("1i") - dpi) < 1
        cache = next(Path("workstreams/05-windows/qa/QA").glob("ridge-*/export"))
        doc = json.loads((cache.parent / "edited.json").read_text(encoding="utf8"))
        report = json.loads((cache / "audit.json").read_text(encoding="utf8"))
        for size in ("default", "minimum"):
            if size == "minimum":
                app.geometry("%dx%d" % app.minsize())
            app.update_doc(doc, 0)
            app.cache = cache
            before = measure()
            app.show_warning(report)
            warning = measure()
            assert app.warning.winfo_ismapped()
            with patch("studio.filedialog.askdirectory", return_value=str(out)):
                app.output()
            exported = measure()
            assert app.folder_button.winfo_ismapped()
            clipped = list(clipped_controls(app, app.winfo_screenwidth(), app.winfo_screenheight()))
            app.update_doc(doc, 0)
            hidden = measure()
            states = [before, warning, exported, hidden]
            print(dpi, size, [s[:3] for s in states], "rulers",
                  [s[3] == before[3] for s in states], "clipped", clipped)
            if clipped or any(s != before for s in states):
                failures.append((dpi, size))
    finally:
        app.pool.shutdown()
        app.destroy()
    return failures


def check(app, out):
    errors = []
    app.report_callback_exception = lambda *args: errors.append(args)
    app.geometry("%dx%d" % app.minsize())
    app.update()
    qa = Path("workstreams/05-windows/qa/QA")

    def key(sequence, widget=None):
        widget = widget or app.c
        widget.focus_force()
        app.update()
        widget.event_generate(sequence)
        if sequence == "<space>":
            app.after(160)  # Tk schedules native ButtonInvokeEnd after 100 ms.
        app.update()
        assert not errors, errors

    with patch("studio.filedialog.askopenfilename", return_value=str(qa / "ridge.json")):
        key("<Control-o>")
    original = app.doc
    assert len(original["objects"]) == 3 and app.state_label["text"] == "已儲存"
    key("<Delete>")
    assert len(app.doc["objects"]) == 2
    for redo in ("<Control-y>", "<Control-Shift-Z>"):
        key("<Control-z>")
        assert app.doc == original
        key(redo)
        assert len(app.doc["objects"]) == 2
    key("<Control-z>")
    app.start("run")
    for pt in ((5, 5), (8, 8)):
        x, y = app.screen(*pt)
        app.c.event_generate("<Button-1>", x=round(x), y=round(y))
    assert len(app.draft) == 2 and not app.future
    draft = app.draft[:]
    key("<Escape>")
    assert not app.mode and not app.draft
    key("<Control-z>")
    assert app.mode == "run" and app.draft == draft
    key("<Control-z>")
    assert app.draft == draft[:1]
    key("<Control-y>")
    assert app.draft == draft
    key("<Control-y>")
    assert not app.draft and not app.mode
    app.vars["color"].set("#123456")
    app.undo()
    assert not app.pending()
    app.redo()
    assert app.vars["color"].get() == "#123456"
    app.undo()
    print("PASS history")

    app.buttons["重做"].event_generate("<Enter>")
    app.update()
    assert app.tip.winfo_ismapped() and "Ctrl+Y" in app.tip["text"]
    app.buttons["重做"].event_generate("<Leave>")
    field = tk.Entry(app)
    field.place(x=0, y=0)
    app.update()
    with patch.object(app.buttons["播放"], "invoke") as play:
        key("<space>", field)
        key("<Delete>", field)
        assert not play.called and app.doc == original
        key("<space>")
        play.assert_called_once()
    field.destroy()
    # Observe Tcl command dispatch, including the native Tk class binding.
    app.parts = [("#123456", [(0, 0), (1, 1)])]
    app.draw()
    calls = []
    for label in ("播放", "回起點"):
        app.buttons[label].config(command=lambda name=label: calls.append(name))
    key("<space>", app.buttons["播放"])
    assert calls == ["播放"], calls
    key("<space>", app.buttons["回起點"])
    assert calls == ["播放", "回起點"], calls
    checked = app.ref_visible.get()
    box = tk.Checkbutton(app, variable=app.ref_visible)  # 焦點在勾選框時，空白鍵是勾選，不是播放
    box.place(x=0, y=0)
    key("<space>", box)
    box.destroy()
    assert app.ref_visible.get() != checked and calls == ["播放", "回起點"]
    app.reset()
    print("PASS shortcuts and focus")

    cache = next(qa.glob("ridge-*/export"))
    app.update_doc(json.loads((cache.parent / "edited.json").read_text(encoding="utf8")), 0)
    app.cache = cache
    report = json.loads((app.cache / "audit.json").read_text(encoding="utf8"))
    app.show_warning(report)
    message = "第 2 件最長 3.1 mm，超過設定 3 mm"
    assert message in summary(report) and app.warning["text"] == message
    close = dict(report["fill_limits"][1], requested_mm=3.099999)
    assert "最長 3.1 mm，超過設定 3.099999 mm" in summary(dict(report, fill_limits=[close]))
    first = dict(close, object=1, block_max_mm=2.46982, requested_mm=2.1)
    assert "最長 2.47 mm，超過設定 2.1 mm" in summary(dict(report, fill_limits=[first]))
    halfway = dict(first, block_max_mm=2.675)
    assert "最長 2.68 mm" in summary(dict(report, fill_limits=[halfway]))
    shared = dict(first, object=2, status="shared")
    app.show_warning(dict(report, fill_limits=[first, shared, dict(close, object=3)]))
    assert app.warning["text"] == "2 件超過設定，先看第 1 件"
    for index in (0, 2, 0):
        app.warning.invoke()
        app.update()
        assert app.index == index and app.rows.selection() == (str(index),)
        assert "2 件超過設定" in app.warning["text"]
        assert f"第 {index+1} 件最長" in app.status["text"]
    print("PASS warning cycle and precision")
    app.show_warning(report)
    with patch("studio.filedialog.askdirectory", return_value=str(out)):
        app.output()
    app.update()
    assert app.warning.winfo_ismapped() and app.folder_button.winfo_ismapped()
    folder = next(out.glob("Studio-*"))
    for name in ("design.svg", "design.dst"):
        assert (folder / name).read_bytes() == (app.cache / name).read_bytes()
    with patch.object(app, "open_folder") as launch:
        app.folder_button.invoke()
        launch.assert_called_once_with(folder)
    app.warning.invoke()
    app.update()
    assert app.index == 1 and app.rows.selection() == ("1",)
    app.select_layer_object(0)
    app.show_audit()
    app.update()
    text = next(w for w in app.audit_window.winfo_children() if isinstance(w, tk.Text))
    pos = text.search(message, "1.0")
    assert pos
    text.see(pos)
    app.update()
    x, y, _, _ = text.bbox(pos)
    for event in ("<Motion>", "<Button-1>"):
        text.event_generate(event, x=x+2, y=y+2)
    app.update()
    assert app.index == 1 and not app.audit_window.winfo_exists()
    assert not errors, errors
    clipped = list(clipped_controls(app, app.winfo_screenwidth(), app.winfo_screenheight()))
    assert not clipped, clipped
    print("PASS warning, folder target, export copy")


if __name__ == "__main__":
    out = Path("output") / ("actions-" + uuid4().hex)
    out.mkdir(parents=True)
    with patch("studio.tempfile.TemporaryDirectory") as tmp:
        tmp.return_value.name = str(out)
        failures = []
        for dpi in (96, 144):
            target = out / str(dpi)
            target.mkdir()
            failures.extend(footer_check(target, dpi))
        assert not failures, failures
        app = Studio()
    try:
        check(app, out)
    finally:
        app.pool.shutdown()
        app.destroy()
