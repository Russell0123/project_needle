"""Exercise the Tk controls and independently read each real CLI result."""

import json, sys, subprocess, tempfile, time, zipfile, shutil
from pathlib import Path
from unittest.mock import patch
from studio import Studio
from studio_dst_check import decode


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    app = Studio()
    errors = []
    app.report_callback_exception = lambda *e: errors.append(e)
    app.update()
    capture = "--capture" in sys.argv

    def click(label):
        if label in ("打樣包", "工作單"):
            app.exports.invoke(label)
        else:
            app.buttons[label].invoke()
        app.update()
        assert not errors, errors

    def load(p):
        with patch("studio.filedialog.askopenfilename", return_value=str(p)):
            click("開啟")
        assert app.doc == json.loads(Path(p).read_text(encoding="utf8"))

    def select(i):
        app.rows.selection_clear(0, "end")
        app.rows.selection_set(i)
        app.rows.event_generate("<<ListboxSelect>>")
        app.update()
        assert app.index == i

    def snap(name):
        if capture:
            subprocess.run(
                ["import", "-window", str(app.winfo_id()), name + ".png"], check=True
            )

    def check(name):
        click("重算預覽")
        while app.busy:
            app.update()
            time.sleep(0.04)
        app.update()
        assert app.parts, (errors, app.status["text"])
        folder = app.cache
        blocks = decode(folder / "design.dst")
        report = json.loads((folder / "audit.json").read_text())
        assert [len(b) for b in blocks] == [b["count"] for b in report["blocks"]]
        assert [b["rgb"] for b in report["blocks"]] == [
            o["color"].upper() for o in app.doc["objects"]
        ]
        for b, info in zip(blocks, report["blocks"]):
            assert b == [
                (round(x * 10), round(y * 10))
                for c, line in app.parts
                if c.upper() == info["rgb"]
                for x, y in line
            ]
        print(
            name,
            list(map(len, blocks)),
            report["max_stitch_mm"],
            len(report["jumps"]),
            report["hole"],
            flush=True,
        )
        if capture:
            dest = Path("example/svg") / name
            dest.mkdir(exist_ok=True, parents=True)
            for f in ["design.svg", "design.dst", "audit.json", "threads.txt"]:
                shutil.copyfile(folder / f, dest / f)
            (dest / "project.json").write_text(json.dumps(app.doc, indent=2))
        return blocks, report

    def save(path):
        with patch("studio.filedialog.asksaveasfilename", return_value=str(path)):
            click("另存")

    from svg_import import parse
    from copy import deepcopy

    raw = Path("sail.svg").read_bytes()
    expected, w, h = parse(raw)
    assert (w, h) == (46, 40)

    def attach(path, answer=True):
        with (
            patch("studio.filedialog.askopenfilename", return_value=str(path)),
            patch("studio.messagebox.askokcancel", return_value=answer),
        ):
            click("匯入 SVG")

    attach("sail.svg", False)
    assert not app.doc["objects"]
    attach("sail.svg")
    assert app.doc == expected, app.status["text"]
    assert [o["svg_layer"] for o in app.doc["objects"]] == ["帆", "船身"]
    assert [len(o["points"]) for o in app.doc["objects"]] == [10, 19]
    assert app.doc["objects"][0]["points"][:3] == [[23, 5], [23, 26], [8, 26]]
    assert app.doc["objects"][0]["points"][6] == [16.75, 17.25]
    assert app.doc["objects"][1]["points"][8] == [23, 35]
    assert "船身" in app.rows.get(1)
    snap("sail-edit")
    attach("sail.svg")
    assert len(app.doc["objects"]) == 4
    click("復原")
    assert app.doc == expected
    bad = root / "bad.svg"
    bad.write_bytes(raw.replace(b"</svg>", b"<text>missing</text></svg>"))
    attach(bad)
    assert app.doc == expected and "text" in app.status["text"]
    print(
        "PASS cancel, append/undo, unsupported text atomic rejection, page 46x40 mm, layer order, 10+19 vertices"
    )
    select(0)
    before, _ = check("before")
    click("重算預覽")
    for event, x in [
        ("<Motion>", 110),
        ("<Button-1>", 110),
        ("<B1-Motion>", 90),
        ("<ButtonRelease-1>", 90),
    ]:
        px, py = app.screen((x - 30) / 10, 26)
        app.c.event_generate(event, x=round(px), y=round(py))
        app.update()
    changed = deepcopy(expected)
    changed["objects"][0]["points"][2] = [6, 26]
    assert app.doc == changed, app.status["text"]
    path = root / "sail.json"
    save(path)
    load(path)
    assert app.doc["objects"][1] == expected["objects"][1]
    after, r = check("after")
    print(r["dimensions_mm"], r["fill_limits"], [a == b for a, b in zip(before, after)])
    assert before[1] == after[1] and app.doc == changed
    assert len(after) == 2 and before[0] != after[0] and len(r["change_records"]) == 1
    dims = [(max(v) - min(v)) / 10 for v in zip(*(pt for b in after for pt in b))]
    assert dims == r["dimensions_mm"] and all(
        abs(a - b) <= 0.5 for a, b in zip(dims, [40, 30])
    )
    snap("sail-preview")
    with patch("studio.filedialog.askdirectory", return_value=str(root)):
        click("打樣包")
    packs = list(root.glob("*.zip"))
    assert len(packs) == 1, app.status["text"]
    with zipfile.ZipFile(packs[0]) as z:
        assert len(z.namelist()) == 6 and z.testzip() is None
        assert z.read("design.dst") == (app.cache / "design.dst").read_bytes()
        assert json.loads(z.read("audit.json")) == r
        assert [
            line.split(",")[1]
            for line in z.read("threads.csv").decode("utf-8-sig").splitlines()[1:]
        ] == ["#DF6636", "#125C71"]
    if capture:
        shutil.copy(packs[0], "example/svg/after/sample.zip")
    print(
        "PASS drag, save/reopen, DST vs preview, measurements, colors and six-entry sample pack"
    )
    app.close()
