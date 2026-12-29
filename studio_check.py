import sys, time, json, tempfile, subprocess
from pathlib import Path
from unittest.mock import patch
from PIL import Image, ImageDraw
from studio import Studio, KINDS
from studio_core import execute, render


from studio_dst_check import decode

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    ref = root / "參考.png"
    im = Image.new("RGB", (500, 500), "white")
    draw = ImageDraw.Draw(im)
    draw.polygon([(80, 380), (250, 90), (420, 380)], fill="#90baa9")
    draw.ellipse((215, 215, 285, 285), fill="#ecd277")
    draw.line((60, 410, 440, 410), fill="#143049", width=7)
    draw.rectangle((160, 430, 340, 460), fill="#bf586c")
    im.save(ref)
    app = Studio()
    errors = []
    app.report_callback_exception = lambda *args: errors.append(args)
    app.update()

    def click(name):
        app.buttons[name].invoke()
        app.update()
        assert not errors, errors

    def event(kind, point):
        x, y = point
        px, py = app.screen(x, y)
        app.c.event_generate(kind, x=round(px), y=round(py))
        app.update()

    def snap(name):
        if "--capture" in sys.argv:
            subprocess.run(
                ["import", "-window", str(app.winfo_id()), name + ".png"], check=True
            )

    with patch("studio.filedialog.askopenfilename", return_value=str(ref)):
        click("底圖")
    assert app.photo
    demo = json.loads(Path("studio_demo.json").read_text())
    for i, o in enumerate(demo["objects"]):
        app.start(o["kind"])
        if o["kind"] == "satin":
            app.satin_input.order.set("rails")
            app.draw()
        for point in o["points"]:
            event("<Motion>", point)
            event("<Button-1>", point)
            event("<ButtonRelease-1>", point)
        click("完成")
        app.use("節點")
        assert app.doc["objects"][i] == o, (app.status["text"], app.doc)
        if i < 2:
            a = o["points"][0]
            b = [a[0] + 1, a[1]]
            event("<Motion>", a)
            event("<Button-1>", a)
            event("<B1-Motion>", b)
            event("<ButtonRelease-1>", b)
            assert app.doc["objects"][i]["points"][0] == b
        for k, v in [
            {"pitch": 0.55, "angle": 30, "base": False, "max": 3.5},
            {"step": 2},
            {"step": 2.8},
            {"spacing": 0.55, "center": True},
        ][i].items():
            app.vars[k].set(v)
        assert app.apply(), app.status["text"]
    click("上移")
    assert app.doc["objects"][2]["kind"] == "satin"
    click("下移")
    click("刪除")
    assert len(app.doc["objects"]) == 3
    click("復原")
    assert len(app.doc["objects"]) == 4
    app.rows.selection_set(str(0))
    app.update()
    assert app.index == 0
    app.vars["color"].set("#00887A")
    assert app.apply(), app.status["text"]
    assert app.doc["objects"][0]["params"]["angle"] == 30
    snap("studio-design")
    project = root / "sample.json"
    with patch("studio.filedialog.asksaveasfilename", return_value=str(project)):
        click("另存")
    saved = app.doc
    with patch("studio.filedialog.askopenfilename", return_value=str(project)):
        click("開啟")
    assert app.doc == saved and app.photo
    print(
        "PASS Tk reference, add four kinds, polygon/path drag, params, order, delete, undo, RGB, save/open",
        flush=True,
    )
    click("重算預覽")
    while app.busy:
        app.update()
        time.sleep(0.05)
    assert app.parts, (app.status["text"], errors)
    app.update()
    snap("studio-preview")
    with patch("studio.filedialog.askdirectory", return_value=tmp):
        click("匯出 DST")
    out = next(root.glob("Studio-*"))
    for name in ("design.svg", "design.dst", "threads.txt"):
        assert (out / name).read_bytes() == (app.cache / name).read_bytes()
    assert "參考" not in (out / "design.svg").read_text()
    blocks = decode(out / "design.dst")
    assert len(blocks) == 4 and all(blocks)
    for o, b in zip(saved["objects"], blocks):
        pts = [
            (round(x * 10), round(y * 10))
            for c, p in app.parts
            if c.lower() == o["color"].lower()
            for x, y in p
        ]
        assert pts == b
    print(
        "PASS DST independent coordinates / order / preview bytes",
        list(map(len, blocks)),
        flush=True,
    )
    click("重算預覽")
    app.vars["angle"].set(0)
    assert app.apply(), app.status["text"]
    assert not app.cache
    app.saved = app.doc
    app.close()
    for n, (i, params) in enumerate(
        [
            (0, {"base": True}),
            (0, {"angle": 0}),
            (0, {"pitch": 0.8}),
            (3, {"center": False}),
            (3, {"spacing": 0.8}),
            (1, {"step": 3}),
        ]
    ):
        d = execute(saved, "set", index=i, params=params)
        path = root / str(n)
        render(d, path)
        diff = decode(path / "design.dst")
        assert diff[i] != blocks[i], params
        print("PASS changed stitches", params, len(blocks[i]), len(diff[i]), flush=True)
    d = json.loads(json.dumps(saved))
    d["objects"][2]["kind"] = "run"
    render(d, root / "plain")
    assert len(decode(root / "plain/design.dst")[2]) < len(blocks[2])
    print("PASS bean has more penetrations than plain")
