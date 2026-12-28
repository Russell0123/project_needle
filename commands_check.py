"""Exercise the Tk controls and independently read each real CLI result."""

import json, sys, subprocess, tempfile, time, zipfile, shutil
from pathlib import Path
from unittest.mock import patch
from studio import Studio
from studio_dst_check import decode
from dst_audit import records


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
            dest = Path("example/commands") / name
            dest.mkdir(exist_ok=True, parents=True)
            for f in ["design.svg", "design.dst", "audit.json", "threads.txt"]:
                shutil.copyfile(folder / f, dest / f)
            (dest / "project.json").write_text(json.dumps(app.doc, indent=2))
        return blocks, report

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
            if capture:
                Path("output").mkdir(exist_ok=True)
                shutil.copyfile(
                    packs[0], Path("example/commands") / name / "sample.zip"
                )
            with zipfile.ZipFile(packs[0]) as z:
                assert set(z.namelist()) == set(
                    "design.dst threads.csv trial.csv preview.png audit.json README.txt".split()
                )
                assert z.testzip() is None
                assert ("請求剪線" in z.read("README.txt").decode("utf-8-sig")) == (
                    name == "after"
                )
                assert z.read("design.dst") == (app.cache / "design.dst").read_bytes()
                assert json.loads(z.read("audit.json")) == json.loads(
                    (app.cache / "audit.json").read_text()
                )
        print("PACK", name, "written" if ok else app.status["text"], flush=True)

    def inspect(name):
        b, r = check(name)
        raw = (app.cache / "design.dst").read_bytes()
        events = list(records(raw))
        assert [n for n, k, a, z in events if k == "change"] == r["change_records"]
        jumps = [(n, a, z) for n, k, a, z in events if k == "jump"]
        assert jumps == [
            (j["record"], tuple(j["start"]), tuple(j["end"])) for j in r["jumps"]
        ]
        assert r["trim"] == "unknown"
        print(
            name,
            "fill",
            b[1][0],
            b[1][-1],
            "changes",
            r["change_records"],
            "jumps",
            jumps,
            flush=True,
        )
        click("定位與移動")
        rows = [app.travel.item(item, "values") for item in app.travel.get_children()]
        assert [int(row[0]) for row in rows if row[2] == "跳針"] == [
            j[0] for j in jumps
        ]
        assert [int(row[0]) for row in rows if row[2] == "換色"] == r["change_records"]
        if capture and name == "after":
            subprocess.run(
                [
                    "import",
                    "-window",
                    str(app.machine_window.winfo_id()),
                    "commands.png",
                ],
                check=True,
            )
        click("關閉視窗")
        return b, r

    def pins(a, b, trim):
        select(1)
        click("定位與移動")
        app.pin_boxes["start"].current(a)
        app.pin_boxes["end"].current(b)
        if trim != app.doc["objects"][1].get("commands", {}).get("trim", False):
            app.trim_box.invoke()
        click("套用命令")

    load("sample-badge.json")
    select(1)
    original = app.doc
    before, r = inspect("before")
    pack("before", True)
    pins(5, 2, False)
    bad, r = inspect("unsafe")
    assert [e["original"] for e in r["detours"]] == [447, 536, 542]
    assert not r["hole"]["stitch_segments"] and not r["hole_blockers"]
    pack("unsafe", True)
    pins(2, 6, False)
    select(3)
    click("定位與移動")
    click("套用並反轉走線")
    select(1)
    routed, r = inspect("routed")
    pins(2, 6, True)
    project = root / "commands.json"
    save(project)
    load(project)
    select(1)
    after, t = inspect("after")
    assert after == routed
    assert after[1][0] == (-100, -110) and after[1][-1] == (100, 110)
    assert after[3][0] == before[3][-1] and after[3][-1] == before[3][0]
    assert after[0] == before[0]
    assert len(t["jumps"]) == len(r["jumps"]) + 3
    assert not t["hole"]["stitch_segments"] and not t["hole"]["interior_points"]
    from copy import deepcopy

    restored = deepcopy(app.doc)
    assert restored["objects"][1].pop("commands") == {
        "start": 1,
        "end": 5,
        "trim": True,
    }
    restored["objects"][3]["points"].reverse()
    assert restored == original
    assert len(ET.parse(app.cache / "design.svg").findall(".//{*}g/{*}use")) == 3
    pack("after", True)
    print(
        "PASS same outlines, last reversed, targets, three additional jumps with identical stitches, actual trim unknown, two complete packs"
    )
    pins(0, 0, False)
    assert "commands" not in app.doc["objects"][1]
    click("復原")
    assert app.doc == json.loads(project.read_text())
    app.close()
