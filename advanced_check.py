"""Exercise the Tk controls and independently read each real CLI result."""

import json, sys, subprocess, tempfile, time, shutil
from pathlib import Path
from unittest.mock import patch
from studio import Studio
from studio import KINDS
from studio_dst_check import decode


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    app = Studio()
    errors = []
    app.report_callback_exception = lambda *e: errors.append(e)
    app.update()
    capture = "--capture" in sys.argv

    def click(label):
        app.buttons[label].invoke()
        app.update()
        assert not errors, errors

    def load(p):
        with patch("studio.filedialog.askopenfilename", return_value=str(p)):
            click("開啟")
        assert app.doc == json.loads(Path(p).read_text(encoding="utf8"))

    def select(i):
        app.rows.selection_set(str(i))
        app.update()
        assert app.index == i

    def set_fields(**kw):
        for k, v in kw.items():
            if type(v) == bool:
                if app.vars[k].get() != v:
                    app.toggles[k].invoke()
            else:
                app.vars[k].set(v)
        assert app.apply(), app.status["text"]
        assert not app.pending(), app.status["text"]

    def add(name, pts):
        app.start(next(k for k, v in KINDS.items() if v == name))
        for x, y in pts:
            for e in ("<Motion>", "<Button-1>", "<ButtonRelease-1>"):
                px, py = app.screen(x, y)
                app.c.event_generate(e, x=round(px), y=round(py))
                app.update()
        click("完成")
        assert not app.mode, app.status["text"]

    def snap(name):
        if capture:
            subprocess.run(
                ["import", "-window", str(app.winfo_id()), name + ".png"], check=True
            )

    from xml.etree import ElementTree as ET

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
            dest = Path("example/advanced") / name
            dest.mkdir(exist_ok=True, parents=True)
            for f in ["design.svg", "design.dst", "audit.json", "threads.txt"]:
                shutil.copyfile(folder / f, dest / f)
            (dest / "project.json").write_text(json.dumps(app.doc, indent=2))
        return blocks, report

    from studio_core import CLOSED, FILL_METHODS

    pts = [[10, 12], [32, 12], [40, 19], [37, 30], [26, 38], [12, 34], [7, 22]]
    add("填針", pts)
    set_fields(pitch=0.8, base=False, color="#087B72")
    results = {}
    settings = {}
    outlines = set()
    for k, label in CLOSED.items():
        click(label)
        for name, params in [
            (k, {}),
            *{
                "fill": [],
                "contour": [
                    ("reverse", dict(clockwise=False)),
                    ("wide", dict(pitch=1.2)),
                ],
                "circular": [("short", dict(step=1.6))],
                "ripple": [("dense", dict(lines=14))],
            }[k],
        ]:
            if params:
                set_fields(**params)
            obj = app.doc["objects"][0]
            assert (
                obj["points"] == pts and obj["kind"] == k and obj["color"] == "#087B72"
            ), obj
            settings[k] = obj["params"]
            b, r = check(name)
            path = ET.parse(app.cache / "design.svg").find("{*}path")
            outlines.add(path.get("d"))
            assert (
                len(outlines) == 1
                and FILL_METHODS.get(k, "ripple_stitch") in path.attrib.values()
            )
            parent = root / name
            parent.mkdir()
            with patch("studio.filedialog.askdirectory", return_value=str(parent)):
                click("匯出 DST")
            assert decode(next(parent.glob("*/design.dst"))) == b
            assert b not in results.values(), name
            results[name] = b
            if name == k:
                snap("advanced-" + name)
            click("重算預覽")
    project = root / "demo.json"
    with patch("studio.filedialog.asksaveasfilename", return_value=str(project)):
        click("另存")
    load(project)
    if capture:
        shutil.copy(project, "advanced-demo.json")
    for k, label in CLOSED.items():
        click(label)
        assert app.doc["objects"][0]["params"] == settings[k]
    old = app.doc
    app.use("節點")
    for ev, x in [
        ("<Motion>", 130),
        ("<Button-1>", 130),
        ("<B1-Motion>", 150),
        ("<ButtonRelease-1>", 150),
    ]:
        px, py = app.screen((x - 30) / 10, 12)
        app.c.event_generate(ev, x=round(px), y=round(py))
        app.update()
    assert app.doc != old
    click("復原")
    assert app.doc == old
    print(
        "PASS unique routes, same geometry, exported DST, preset restore, node edit and undo"
    )
    app.saved = app.doc
    load("sample-badge.json")
    select(1)
    click("輪廓")
    old = app.doc
    click("波紋")
    assert old == app.doc and "孔洞" in app.status["text"], app.status["text"]
    b, r = check("ring")
    assert len(r["holes"]) == 1 and old["objects"][1]["kind"] == "contour"
    app.saved = app.doc
    app.close()
    print("PASS hole preserved, 波紋 refused")
