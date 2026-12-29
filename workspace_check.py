"""Linux graphical regression for view-only changes and the export shortcut."""

import json, sys, time, tempfile, subprocess, shutil
from pathlib import Path
from unittest.mock import patch
from PIL import Image, ImageDraw
from studio import Studio
from studio_dst_check import decode

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    app = Studio()
    errors = []
    app.report_callback_exception = lambda *error: errors.append(error)
    app.geometry("1256x924")
    app.update()

    def click(name):
        app.buttons[name].invoke()
        app.update()
        assert not errors, errors

    def event(name, x, y):
        app.c.event_generate(name, x=round(x), y=round(y))
        app.update()
        assert not errors, errors

    def drag(a, b):
        for action, point in [
            ("<Motion>", a),
            ("<Button-1>", a),
            ("<B1-Motion>", b),
            ("<ButtonRelease-1>", b),
        ]:
            event(action, *point)

    def snapshot(name):
        if "--capture" in sys.argv:
            subprocess.run(
                ["import", "-window", str(app.winfo_id()), name + ".png"], check=True
            )

    def readout():
        while app.busy:
            app.update()
            time.sleep(0.04)
        app.update()
        assert app.parts, (errors, app.status["text"])
        blocks = decode(app.cache / "design.dst")
        for obj, block in zip(app.doc["objects"], blocks, strict=True):
            assert block == [
                (round(x * 10), round(y * 10))
                for c, line in app.parts
                if c.upper() == obj["color"]
                for x, y in line
            ]
        print("PASS independent DST", list(map(len, blocks)), flush=True)
        return blocks

    ref = root / "trace.png"
    image = Image.new("RGB", (500, 500), "white")
    ImageDraw.Draw(image).polygon(
        [(100, 100), (320, 100), (320, 320), (100, 320)], fill="#345677"
    )
    image.save(ref)
    with patch("studio.filedialog.askopenfilename", return_value=str(ref)):
        click("底圖")
    assert app.scale * 50 > 500
    print("Fit size", app.scale * 50, app.c.winfo_width(), app.c.winfo_height())
    app.ref_toggle.invoke()
    assert not app.c.find_withtag("reference")
    app.ref_toggle.invoke()
    click("鋼筆")
    pts = [[10, 10], [32, 10], [32, 32], [10, 32]]
    for i, p in enumerate(pts):
        if i == 1:
            x, y = map(round, app.screen(20, 20))
            event("<Button-4>", x, y)
            assert app.zoom == 1.25 and all(
                abs(a - b) < 0.7 for a, b in zip(app.screen(20, 20), (x, y))
            )
            click("平移")
            drag((300, 300), (332, 320))
            click("鋼筆")
            assert app.draft == pts[:1]
            box = app.c.bbox("reference")
            assert all(
                abs(v - k) < 2
                for v, k in zip(box, (*app.screen(0, 0), *app.screen(50, 50)))
            )
        event("<Button-1>", *app.screen(*p))
        event("<ButtonRelease-1>", *app.screen(*p))
    p = tuple(map(round, app.screen(*pts[0])))
    app.c.event_generate("<Motion>", x=p[0], y=p[1])
    assert app.c.find_withtag("close")
    event("<Button-1>", *p)  # 點回第一點就是色塊
    click("節點")
    event("<Button-1>", *app.screen(45, 45))  # 不和上一下連成點兩下
    app.rows.selection_set("0")
    app.update()
    assert app.doc["objects"][0]["points"] == pts
    drag(app.screen(10, 10), app.screen(12, 11))
    assert app.doc["objects"][0]["points"][0] == [12, 11]
    click("復原")
    assert app.doc["objects"][0]["points"] == pts
    click("輪廓")
    assert app.doc["objects"][0]["kind"] == "contour"
    click("適合視窗")
    click("重算預覽")
    readout()
    click("單步")
    click("＋")
    assert app.position == 1
    click("選取")
    click("適合視窗")
    assert not app.parts and not app.panning
    print(
        "PASS reference, wheel anchor, pan during draft, transformed node drag, undo, method, preview, step"
    )
    app.saved = app.doc
    with patch(
        "studio.filedialog.askopenfilename",
        return_value="example/svg/before/project.json",
    ):
        click("開啟")
    for idx in (1, 0):
        app.rows.selection_set(f"group{idx}")
        app.update()
        assert app.index == idx
    app.geometry("1024x640")
    app.update()
    assert app.inspector.yview()[1] < 1
    app.geometry("1256x924")
    app.update()
    click("適合視窗")
    click("選取")
    snapshot("workspace-edit")
    click("＋")
    click("平移")
    drag((200, 220), (255, 245))
    click("節點")
    drag(app.screen(8, 26), app.screen(6, 26))
    expected = json.loads(Path("example/svg/after/project.json").read_text())
    assert app.doc == expected, app.doc
    assert "未儲存" in app.state_label["text"]
    click("適合視窗")
    with patch("studio.filedialog.askdirectory", return_value=tmp):
        click("匯出 DST")
        blocks = readout()
    out = next(root.glob("Studio-*"))
    assert (
        decode(out / "design.dst")
        == blocks
        == decode(Path("example/svg/after/design.dst"))
    )
    assert (out / "design.dst").read_bytes() == Path(
        "example/svg/after/design.dst"
    ).read_bytes()
    assert (out / "design.svg").read_bytes() == Path(
        "example/svg/after/design.svg"
    ).read_bytes()
    snapshot("workspace-preview")
    if "--capture" in sys.argv:
        dest = Path("example/workspace")
        dest.mkdir(exist_ok=True)
        for name in ["design.svg", "design.dst", "audit.json", "threads.txt"]:
            shutil.copy(out / name, dest / name)
    print(
        "PASS layers, compact scroll, automatic recompute on export, byte identical SVG/DST to dev.9"
    )
    app.saved = app.doc
    app.close()
