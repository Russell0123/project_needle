"""Tk integration and independent audit of a self-authored badge."""

import sys, json, time, subprocess, tempfile, hashlib, re
from pathlib import Path
from unittest.mock import patch
from studio import Studio
from studio_dst_check import decode


def digest(p):
    return hashlib.sha256(json.dumps(p).encode()).hexdigest()


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    app = Studio()
    errors = []
    app.report_callback_exception = lambda *args: errors.append(args)
    app.update()

    def click(label):
        app.buttons[label].invoke()
        app.update()
        assert not errors, errors

    def select(i):
        app.rows.selection_clear(0, "end")
        app.rows.selection_set(i)
        app.rows.event_generate("<<ListboxSelect>>")
        app.update()
        assert app.index == i

    def event(kind, p):
        px, py = app.screen(*p)
        app.c.event_generate(kind, x=round(px), y=round(py))
        app.update()

    def put(p, end=None):
        event("<Motion>", p)
        event("<Button-1>", p)
        if end:
            event("<B1-Motion>", end)
        event("<ButtonRelease-1>", end or p)

    def snap(name):
        if "--capture" in sys.argv:
            subprocess.run(
                ["import", "-window", str(app.winfo_id()), name + ".png"], check=True
            )

    def load(path):
        with patch("studio.filedialog.askopenfilename", return_value=str(path)):
            click("開啟")
        assert app.doc == json.loads(Path(path).read_text(encoding="utf8"))

    def save(path):
        with patch("studio.filedialog.asksaveasfilename", return_value=str(path)):
            click("另存")

    def preview(name):
        click("重算預覽")
        while app.busy:
            app.update()
            time.sleep(0.05)
        assert app.parts, (app.status["text"], errors)
        target = root / name
        target.mkdir()
        with patch("studio.filedialog.askdirectory", return_value=str(target)):
            click("匯出 DST")
        folder = next(target.glob("Studio-*"))
        for f in ("design.dst", "design.svg", "threads.txt"):
            assert (folder / f).read_bytes() == (app.cache / f).read_bytes()
        if "--capture" in sys.argv:
            dest = Path("example/badge") / name
            dest.mkdir(parents=True, exist_ok=True)
            for f in ("design.svg", "design.dst", "threads.txt"):
                (dest / f).write_bytes((folder / f).read_bytes())
            (dest / "project.json").write_text(
                json.dumps(app.doc, indent=2), encoding="utf8"
            )
        blocks = decode(folder / "design.dst")
        assert len(blocks) == 4 and all(blocks)
        colors = re.findall(
            "#[0-9a-fA-F]{6}",
            (folder / "threads.txt").read_text(encoding="utf8").lower(),
        )[:4]
        assert colors == [o["color"].lower() for o in app.doc["objects"]]
        for color, b in zip(colors, blocks):
            assert b == [
                (round(x * 10), round(y * 10))
                for c, pts in app.parts
                if c.lower() == color
                for x, y in pts
            ]
        print(
            name,
            "DST",
            hashlib.sha256((folder / "design.dst").read_bytes()).hexdigest(),
            colors,
            list(map(len, blocks)),
            flush=True,
        )
        for n, block in enumerate(blocks):
            print("block", n, digest(block))
        if name != "plain":
            svg = (folder / "design.svg").read_text()
            assert svg.count(" C ") >= 12 and "fill-rule:evenodd" in svg
            # The symmetric octagon fixes the design center at (25,25) mm.
            assert all((min(v), max(v)) == (-220, 220) for v in zip(*blocks[0]))
            assert not any(-60 < x < 60 and -50 < y < 50 for b in blocks for x, y in b)
            print("PASS hole strict interior 0 points, boundary excluded")
        return blocks

    load("studio_demo.json")
    save(root / "old.json")
    assert json.loads((root / "old.json").read_text()) == json.loads(
        Path("studio_demo.json").read_text()
    )
    print("PASS dev.1 v2 read and save")
    load("badge-start.json")
    plain = preview("plain")
    assert any(-60 < x < 60 and -50 < y < 50 for x, y in plain[1])
    click("重算預覽")
    select(1)
    click("畫孔洞")
    for pt in [(7, 20), (31, 20), (31, 30), (19, 30)]:
        put(pt)
    click("完成")
    assert app.mode == "hole" and "hole" not in app.doc["objects"][1]
    click("取消")
    click("畫孔洞")
    for pt in [(18, 20), (31, 20), (31, 30), (19, 30)]:
        put(pt)
    click("完成")
    put((18, 20), (19, 20))
    assert app.doc["objects"][1]["hole"][0] == [19, 20]
    click("移除孔洞")
    assert "hole" not in app.doc["objects"][1]
    click("復原")
    assert "hole" in app.doc["objects"][1]
    select(2)
    click("曲線／折線")
    put((25, 39), (25, 38))
    assert app.doc["objects"][2]["points"][2] == [25, 38]
    select(3)
    click("曲線／折線")
    put((25, 10), (25, 11))
    assert app.doc["objects"][3]["points"][2] == [25, 11]
    select(1)
    snap("badge-edit")
    save(root / "badge.json")
    load(root / "badge.json")
    if "--capture" in sys.argv:
        Path("badge.json").write_bytes((root / "badge.json").read_bytes())
    before = preview("before")
    assert plain[0] == before[0] and all(plain[i] != before[i] for i in (1, 2, 3))
    click("回起點")
    click("單步")
    assert app.position == 1 and app.c.find_withtag("needle")
    click("播放")
    while app.position < 180:
        app.update()
        time.sleep(0.01)
    click("播放")
    paused = app.position
    time.sleep(0.12)
    app.update()
    assert paused == app.position and app.timer is None
    snap("badge-playing")
    click("播放")
    while app.timer is not None:
        app.update()
        time.sleep(0.01)
    assert app.position == sum(map(len, before))
    print("PASS step pause resume end", paused, app.position, flush=True)
    click("重算預覽")
    select(1)
    app.vars["pitch"].set(0.65)
    click("套用")
    assert app.cache is None
    after = preview("after")
    snap("badge-preview")
    assert [a == b for a, b in zip(before, after)] == [True, False, True, True]
    print("PASS only fill changed, other three blocks identical, color order unchanged")
    app.saved = app.doc
    app.close()
