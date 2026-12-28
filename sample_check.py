import csv, io, json, sys, subprocess, tempfile, time, zipfile
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import pyembroidery as pe
from dst_audit import inspect_dst, records, crosses
from sample_pack import package
from studio import Studio

assert crosses((-61, 0), (61, 0)) and not crosses((-61, 50), (61, 50))
assert not crosses((-61, 49), (-59, 51))
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for stage in ("before", "after"):
        p = Path("example/badge") / stage
        data = (p / "design.dst").read_bytes()
        r = inspect_dst(data, (p / "threads.txt").read_text(encoding="utf8"), True)
        assert r["hole"]["stitch_segments"] == ([436, 455] if stage == "before" else [])
        assert r["hole"]["jump_segments"] == [1]
        print(
            stage,
            r["max_stitch_mm"],
            [(i, k, a, b) for i, k, a, b in records(data) if crosses(a, b)],
        )
        try:
            package(
                json.loads((p / "project.json").read_text()), p, root / "reject.zip"
            )
        except ValueError as e:
            print("PASS blocked", e)
        else:
            raise AssertionError("unexpected export")
        assert not (root / "reject.zip").exists()
    app = Studio()
    errors = []
    app.report_callback_exception = lambda *e: errors.append(e)
    app.update()
    with patch("studio.filedialog.askopenfilename", return_value="sample-badge.json"):
        app.buttons["開啟"].invoke()
    assert not app.cache
    with patch("studio.filedialog.askdirectory", return_value=tmp):
        app.buttons["打樣包"].invoke()
    while app.busy:
        app.update()
        time.sleep(0.05)
    app.update()
    assert not errors, errors
    packs = list(root.glob("*.zip"))
    assert len(packs) == 1, app.status["text"]
    with zipfile.ZipFile(packs[0]) as z:
        assert z.testzip() is None and len(z.namelist()) == 6
        raw = z.read("design.dst")
        assert raw == (app.cache / "design.dst").read_bytes()
        r = json.loads(z.read("audit.json"))
        assert r["dimensions_mm"] == [44, 44] and r["bounds_tenths_mm"] == [
            [-220, 220],
            [-220, 220],
        ]
        assert r["max_stitch_mm"] == 3.026549
        assert [b["count"] for b in r["blocks"]] == [77, 567, 188, 51]
        assert [b["rgb"] for b in r["blocks"]] == [
            o["color"].upper() for o in app.doc["objects"]
        ]
        assert r["blocks"][1]["max_mm"] == 2.9 and len(r["change_records"]) == 3
        assert len(r["jumps"]) == 7 and r["trim"] == "unknown"
        assert r["hole"] == dict(
            interior_points=[], stitch_segments=[], jump_segments=[1]
        )
        base = (Path("example/badge/after/design.dst")).read_bytes()

        def blocks(src):
            groups = [[]]
            for _, cmd, _, point in records(src):
                if cmd == "change":
                    groups.append([])
                if cmd == "stitch":
                    groups[-1].append(point)
            return groups

        assert [a == b for a, b in zip(blocks(base), blocks(raw))] == [
            True,
            False,
            True,
            True,
        ]
        print("PASS only fill coordinates changed from dev.2 after")
        other = pe.read_dst(str(app.cache / "design.dst"))
        original = [(x, y) for x, y, k in other.stitches if k == pe.STITCH]
        assert original == [b for i, k, a, b in records(raw) if k == "stitch"]
        assert sum(k == pe.COLOR_CHANGE for _, _, k in other.stitches) == 3
        for name in ["threads.csv", "trial.csv"]:
            rows = list(csv.reader(io.StringIO(z.read(name).decode("utf-8-sig"))))
            if name.startswith("threads"):
                assert len(rows) == 5 and all(not row[5] for row in rows[1:])
            else:
                assert len(rows) > 17 and all(not row[1] for row in rows[1:])
        Image.open(io.BytesIO(z.read("preview.png"))).verify()
        print(
            "PASS Linux Tk one button, six ZIP entries, independent DST / pyembroidery, blank forms"
        )
        print(json.dumps(r, ensure_ascii=False))
        if "--capture" in sys.argv:
            Path("output").mkdir(exist_ok=True)
            Path("output/Needle-Sample.zip").write_bytes(packs[0].read_bytes())
            Path("output/Needle-Preview.png").write_bytes(z.read("preview.png"))
            subprocess.run(
                ["import", "-window", str(app.winfo_id()), "sample-ui.png"], check=True
            )
    app.close()
