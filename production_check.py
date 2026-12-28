"""Exercise the Tk controls and independently read each real CLI result."""

import json, sys, subprocess, tempfile, time, shutil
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

    from copy import deepcopy
    import hashlib
    import re

    target = Path("example/production") if capture else root
    target.mkdir(exist_ok=True)

    def apply(path):
        with patch("studio.filedialog.askopenfilename", return_value=str(path)):
            click("套用預設")

    def save(path):
        with patch("studio.filedialog.asksaveasfilename", return_value=str(path)):
            click("另存")

    load("sample-badge.json")
    for i in range(4):
        select(i)
        for key, value in dict(
            brand="測試甲", code=f"T0{i + 1}", material="合成測試線", needle=str(4 - i)
        ).items():
            app.vars[key].set(value)
        click("套用")
    select(1)
    base = deepcopy(app.doc)
    save(root / "base.json")
    cases = [("A", 0.65), ("B", 0.85)]
    for name, pitch in cases:
        app.vars["pitch"].set(str(pitch))
        click("套用")
        with (
            patch(
                "production.simpledialog.askstring", return_value="合成測試布 " + name
            ),
            patch(
                "studio.filedialog.asksaveasfilename",
                return_value=str(target / (name + ".preset.json")),
            ),
        ):
            click("儲存預設")
    save(root / "last.json")
    app.close()
    del app
    import gc

    gc.collect()
    app = Studio()
    app.report_callback_exception = lambda *e: errors.append(e)
    app.update()
    load(root / "base.json")
    select(0)
    apply(target / "A.preset.json")
    assert app.doc == base and "不符" in app.status["text"]
    select(1)
    app.vars["pitch"].set("1.0")
    click("套用")
    counts = []
    routes = []
    for name, pitch in cases:
        apply(target / (name + ".preset.json"))
        expected = deepcopy(base)
        expected["objects"][1]["params"]["pitch"] = pitch
        assert app.doc == expected, app.status["text"]
        assert not app.cache
        click("工作單")
        assert "重算" in app.status["text"]
        path = target / (name + ".json")
        save(path)
        load(path)
        select(1)
        assert app.doc == expected
        click("重算預覽")
        while app.busy:
            app.update()
            time.sleep(0.05)
        assert app.cache, app.status["text"]
        if name == "A":
            snap("production")
        dst = app.cache / "design.dst"
        blocks = decode(dst)
        routes.append(blocks)
        counts.append(list(map(len, blocks)))
        w, h = [(max(v) - min(v)) / 10 for v in zip(*(pt for b in blocks for pt in b))]
        html = target / (name + ".html")
        with (
            patch(
                "production.simpledialog.askstring", return_value="合成布章 / R" + name
            ),
            patch("studio.filedialog.asksaveasfilename", return_value=str(html)),
        ):
            click("工作單")
        assert html.exists(), app.status["text"]
        text = html.read_text(encoding="utf8")
        assert (
            f"{w:g} × {h:g} mm" in text
            and f"{sum(counts[-1])} 針" in text
            and hashlib.sha256(dst.read_bytes()).hexdigest() in text
        )
        assert "合成布章 / R" + name in text
        assert ("暫停生產" in text) == (name == "B")
        print(name, json.loads((app.cache / "audit.json").read_text())["fill_limits"])
        rows = re.findall(r"<tr>(.*?)</tr>", text)[1:]
        assert len(rows) == len(blocks) == 4
        for i, row in enumerate(rows):
            assert all(
                v in row
                for v in (
                    base["objects"][i]["color"],
                    "合成測試線",
                    "測試甲",
                    f"T0{i + 1}",
                    f"<td>{4 - i}</td>",
                )
            )
            assert row.endswith(f"<td>{len(blocks[i])}</td>")
        shutil.copy(dst, target / (name + ".dst"))
        print("PASS", name, pitch, w, h, counts[-1], sum(counts[-1]), flush=True)
    assert [a == b for a, b in zip(*routes)] == [True, False, True, True]
    print("PASS all other blocks point-for-point identical")
    assert counts[0][1] != counts[1][1]
    app.close()
    print(
        "PASS restart, incompatible preset rejected, target-only change, save/reopen, stale output refused, sheet and DST"
    )
