"""Exercise the Tk controls and independently read each real CLI result."""

import json, sys, subprocess, tempfile, time, zipfile, shutil
from pathlib import Path
from unittest.mock import patch
from studio import Studio
from studio import KINDS
from studio_dst_check import decode
from dst_audit import records
from studio_core import execute, blank


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    app = Studio()
    errors = []
    app.report_callback_exception = lambda *e: errors.append(e)
    app.update()
    capture = "--capture" in sys.argv

    def click(label):
        if label in ("打樣包", "工作單"):
            app.buttons[label].invoke()
        else:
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

    from studio_geometry import spacing_mm
    from xml.etree import ElementTree as ET
    from route_audit import penetrates
    from fractions import Fraction as F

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
            dest = Path("example/rungs") / name
            dest.mkdir(exist_ok=True, parents=True)
            for f in ["design.svg", "design.dst", "audit.json", "threads.txt"]:
                shutil.copyfile(folder / f, dest / f)
            (dest / "project.json").write_text(json.dumps(app.doc, indent=2))
        return blocks, report

    def rails():
        path = ET.parse(app.cache / "design.svg").findall("{*}path")[2].get("d")
        return path.split(" M ")[:2]

    def save(path):
        with patch("studio.filedialog.asksaveasfilename", return_value=str(path)):
            click("另存")

    def pack(name, ok):
        parent = root / name
        parent.mkdir()
        with patch("studio.filedialog.askdirectory", return_value=str(parent)):
            click("打樣包")
        packs = list(parent.glob("*.zip"))
        assert len(packs) == int(ok), app.status["text"]
        if ok:
            if capture and name == "offset":
                Path("output").mkdir(exist_ok=True)
                shutil.copyfile(packs[0], "output/Needle-Offset.zip")
            with zipfile.ZipFile(packs[0]) as z:
                assert z.read("design.dst") == (app.cache / "design.dst").read_bytes()
                assert json.loads(z.read("audit.json")) == json.loads(
                    (app.cache / "audit.json").read_text()
                )
        print("PACK", name, "written" if ok else app.status["text"], flush=True)

    load("sample-badge.json")
    select(2)
    old = app.doc
    click("建立方向線")
    assert len(app.doc["objects"][2]["rungs"]) == 3
    fixed, r = check("fixed")
    shape = rails()
    assert app.doc["objects"][2]["points"] == old["objects"][2]["points"]

    def compare(new):
        assert (
            rails() == shape
            and app.doc["objects"][2]["points"] == old["objects"][2]["points"]
        )
        assert [a == b for a, b in zip(fixed, new)] == [True, True, False, True]

    click("重算預覽")
    set_fields(spacing=0.65)
    spaced, _ = check("wide")
    compare(spaced)
    assert len(spaced[2]) < len(fixed[2])
    click("重算預覽")
    set_fields(spacing=0.4)
    app.use("節點")
    for ev, x, y in [
        ("<Motion>", 280, 447),
        ("<Button-1>", 280, 447),
        ("<B1-Motion>", 300, 447),
        ("<ButtonRelease-1>", 300, 447),
    ]:
        px, py = app.screen((x - 30) / 10, (y - 26) / 10)
        app.c.event_generate(ev, x=round(px), y=round(py))
        app.update()
    obj = app.doc["objects"][2]
    assert obj["rungs"][1][1] == [27, 42.1], (obj, errors)
    snap("rungs-edit")
    tilted, _ = check("tilted")
    compare(tilted)
    print(
        "PASS identical SVG rails, other three full coordinate lists unchanged; changed satin coordinates",
        sum(a != b for a, b in zip(fixed[2], tilted[2])),
    )
    click("重算預覽")
    set_fields(auto=True, cycles=50)
    assert app.entries["spacing"]["state"] == "disabled"
    save(root / "auto.json")
    load(root / "auto.json")
    select(2)
    snap("rungs-auto")
    auto, _ = check("auto")
    compare(auto)
    assert len(auto[2]) != len(tilted[2])
    print("PASS auto cycles 50 mm per cycle", spacing_mm(app.doc["objects"][2]))
    click("重算預覽")
    set_fields(auto=False)
    click("移除全部")
    assert not app.doc["objects"][2].get("rungs")
    save(root / "discard.json")
    d = execute(
        blank(),
        "add",
        kind="fill",
        color="#123456",
        points=[[5, 5], [25, 5], [25, 25], [5, 25]],
    )
    d = execute(d, "hole", points=[[10, 10], [20, 10], [20, 20], [10, 20]])
    source = root / "offset.json"
    source.write_text(json.dumps(d))
    load(source)
    clean, r = check("offset")
    assert r["bounds_tenths_mm"] == [[-200, 0], [-200, 0]] and not any(
        r["hole"].values()
    )
    assert r["max_stitch_mm"] == 3 and r["fill_limits"][0]["status"] == "within"
    pack("offset", True)
    click("重算預覽")
    add("手動針點", [(9, 15), (21, 15), (15, 15), (21, 16)])
    bad, r = check("crossing")
    h = r["hole"]
    assert bad[-1] == [(-160, -100), (-40, -100), (-100, -100), (-40, -90)]
    assert (
        len(h["interior_points"]) == 1
        and h["stitch_segments"] == [571, 572, 573]
        and r["max_stitch_mm"] == 12
    )
    assert h["interior_points"] == [572]
    assert r["holes"][0]["categories"]["overlay"] == [571, 572, 573]
    assert [e["original"] for e in r["detours"]] == [403]
    events = list(records((app.cache / "design.dst").read_bytes()))
    assert events[402] == (403, "stitch", (-50, -147), (-50, -150))
    assert events[403] == (404, "stitch", (-50, -150), (-71, -167))
    assert events[570] == (571, "stitch", (-160, -100), (-40, -100))
    print("PASS repaired corner 403 and unchanged overlay chord 571")
    click("針路檢查")
    if capture:
        subprocess.run(
            [
                "import",
                "-window",
                str(app.audit_window.winfo_id()),
                "rungs-inspect.png",
            ],
            check=True,
        )
    app.audit_window.destroy()
    pack("crossing", True)
    click("重算預覽")
    add("手動針點", [(9, 16), (8, 16)])
    jumped, r = check("movement")
    assert (
        r["hole"]["jump_segments"]
        and r["hole"]["stitch_segments"] == h["stitch_segments"]
    )
    print("PASS through-hole movement separate from penetrations")
    ring = [(F(x), F(y)) for x, y in [(0, 0), (5, 0), (5, 3), (3, 1), (0, 3)]]
    assert penetrates((-1, 1), (6, 1), ring) and not penetrates((0, 0), (5, 0), ring)
    assert not penetrates((-1, 1), (1, -1), ring)
    app.saved = app.doc
    app.close()
    print("PASS concave, edge, tangent; Tk closed")
    from studio_core import render

    for stage, reason in [("before", None), ("after", "超過")]:
        doc = json.loads(Path(f"example/badge/{stage}/project.json").read_text())
        dest = root / ("legacy-" + stage)
        render(doc, dest)
        from sample_pack import package

        if reason is None:  # Corner cuts are now repaired, then audited again.
            fixed = json.loads((dest / "audit.json").read_text())
            assert len(fixed["detours"]) == 2 and not fixed["hole_blockers"]
            package(doc, dest, root / "repaired.zip")
            print("PASS repaired legacy", stage)
            continue
        try:
            package(doc, dest, root / "reject.zip")
        except ValueError as e:
            assert reason in str(e), str(e)
            print("PASS regenerated legacy", stage, e)
        else:
            raise AssertionError("pack should be blocked")
