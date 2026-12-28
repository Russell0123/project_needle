"""Exercise the Tk controls and independently read each real CLI result."""

import csv, io, json, sys, subprocess, tempfile, time, zipfile, shutil
from pathlib import Path
from unittest.mock import patch
from studio import Studio
from studio_dst_check import decode
from dst_audit import inspect_dst, records
from thread_plan import assignments
from studio_core import execute


def read_csv(data):
    return list(csv.reader(io.StringIO(data.decode("utf-8-sig"))))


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

    def set_fields(**kw):
        for k, v in kw.items():
            if type(v) == bool:
                if app.vars[k].get() != v:
                    app.toggles[k].invoke()
            else:
                app.vars[k].set(v)
        click("套用")
        assert not app.pending(), app.status["text"]

    def add(name, pts):
        click("＋" + name)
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

    def run(name):
        click("重算預覽")
        while app.busy:
            app.update()
            time.sleep(0.04)
        app.update()
        assert app.parts, (app.status["text"], errors)
        p = app.cache
        b = decode(p / "design.dst")
        raw = (p / "design.dst").read_bytes()
        audit = inspect_dst(raw, (p / "threads.txt").read_text(encoding="utf8"), True)
        print(
            name,
            list(map(len, b)),
            audit["change_records"],
            len(audit["jumps"]),
            audit["hole"],
            flush=True,
        )
        assert (
            not audit["hole"]["interior_points"]
            and not audit["hole"]["stitch_segments"]
        )
        assert audit["dimensions_mm"] == [44, 44]
        assert len(audit["change_records"]) == len(b) - 1
        rows = read_csv((p / "threads.csv").read_bytes())[1:]
        assert [row[1] for row in rows] == [
            o["color"].upper() for o in app.doc["objects"]
        ]
        for i, (o, block, row) in enumerate(zip(app.doc["objects"], b, rows), 1):
            assert row[0] == str(i) and int(row[2]) == len(block)
            assert row[4:7] == [
                o.get("thread", {}).get(k, "") for k in ["brand", "code", "needle"]
            ]
            assert row[7:] == ["未知", "未驗"]
            assert block == [
                (round(x * 10), round(y * 10))
                for color, pts in app.parts
                if color.upper() == row[1]
                for x, y in pts
            ]
        return b, raw, audit

    load("sample-badge.json")
    original, base, _ = run("dev3")
    click("重算預覽")
    for i in range(4):
        select(i)
        set_fields(brand="測試甲", code=f"T0{i + 1}", needle=str([3, 1, 4, 2][i]))
    add("Zigzag", [(13, 12), (37, 12)])
    set_fields(
        color="#0077AA",
        brand="測試乙",
        code="Z05",
        needle="6",
        width=1.6,
        peak=2,
        tie_in=False,
        tie_out=False,
    )
    manual = [(34, 44), (31, 43), (28, 44), (25, 43), (22, 44), (19, 43), (16, 44)]
    add("手動針點", manual)
    set_fields(color="#67509A", brand="測試甲", code="P06", needle="5")
    free, raw, audit = run("unlocked")
    assert free[:4] == original
    zig = [(-120 + i * 10, -122 if i % 2 == 0 else -138) for i in range(25)]
    points = [(x * 10 - 250, y * 10 - 250) for x, y in manual]
    assert free[4] == zig and free[5] == points
    assert audit["hole"]["jump_segments"] == [1]
    print("PASS manual coordinates and alternating zigzag independently predicted")
    click("重算預覽")
    set_fields(brand="測試乙")
    assert app.vars["code"].get() == "P06" and app.vars["needle"].get() == "5"
    set_fields(code="M06")
    set_fields(needle="8")
    assert app.vars["color"].get() == "#67509A"
    assert run("mapping-only")[1] == raw
    print("PASS metadata only edit preserves every DST byte")
    click("重算預覽")
    select(4)
    set_fields(tie_in=True)
    first = run("start")[0][4]
    assert len(first) == 29 and first[4:] == zig and first[0] == zig[0]
    click("重算預覽")
    set_fields(tie_in=False, tie_out=True)
    last = run("end")[0][4]
    assert len(last) == 29 and last[:-4] == zig and last[-1] == zig[-1]
    click("重算預覽")
    set_fields(tie_in=True)
    select(5)
    set_fields(lock=True)
    select(4)
    snap("threads-edit")
    path = root / "six.json"
    with patch("studio.filedialog.asksaveasfilename", return_value=str(path)):
        click("另存")
    saved = app.doc
    load(path)
    assert app.doc == saved
    select(4)
    both, out, audit = run("locked")
    assert both[:4] == original and both[4] == first + last[-4:]
    assert (
        len(both[5]) == 15
        and both[5][4:-4] == points
        and both[5][0] == points[0]
        and both[5][-1] == points[-1]
    )
    assert audit["hole"]["jump_segments"] == [1] and audit["trim"] == "unknown"
    print(
        "PASS separate start/end and manual both; coordinates, order, mapping, save/open"
    )
    assert audit["change_records"] == [80, 649, 839, 894, 931]
    assert [j["record"] for j in audit["jumps"]] == [
        1,
        2,
        81,
        650,
        840,
        841,
        842,
        895,
        896,
        897,
        932,
        933,
        934,
    ]
    assert [j["end"] for j in audit["jumps"][-6:]] == [
        (60, -134),
        (-30, -128),
        (-120, -122),
        (110, -18),
        (100, 86),
        (90, 190),
    ]
    print("PASS exact change and jump records including added routes")
    print(json.dumps(audit))
    snap("threads-preview")
    with patch("studio.filedialog.askdirectory", return_value=tmp):
        click("匯出 DST")
        click("打樣包")
    folder = next(root.glob("Studio-*"))
    with zipfile.ZipFile(next(root.glob("*.zip"))) as z:
        packed = json.loads(z.read("audit.json"))
        assert all(packed[k] == v for k, v in json.loads(json.dumps(audit)).items())
        assert len(packed["holes"]) == 1
        assert "測試資料" in z.read("README.txt").decode("utf-8-sig")
        assert z.read("design.dst") == out == (folder / "design.dst").read_bytes()
        assert z.read("threads.csv") == (folder / "threads.csv").read_bytes()
        if capture:
            dest = Path("example/threads")
            dest.mkdir(exist_ok=True)
            for f in ["design.dst", "design.svg", "threads.csv", "threads.txt"]:
                shutil.copyfile(folder / f, dest / f)
            (dest / "audit.json").write_text(json.dumps(audit, indent=2))
            shutil.copyfile(path, "thread-badge.json")
            Path("output").mkdir(exist_ok=True)
            shutil.copyfile(next(root.glob("*.zip")), "output/Needle-Threads.zip")
    print("PASS both exports match preview")
    click("重算預覽")
    set_fields(width=2, peak=3, tie_in=False, tie_out=False)
    variant = run("width and pitch")[0][4]
    assert len(variant) == 17 and set(y for x, y in variant) == {-120, -140}
    app.saved = app.doc
    app.close()
    d = execute(saved, "set", index=5, color="#0077AA")
    assert d["objects"][5]["thread"] == saved["objects"][5]["thread"]
    try:
        assignments(d)
    except ValueError:
        print("PASS conflicting adjacent same RGB blocked")
    else:
        raise AssertionError()
