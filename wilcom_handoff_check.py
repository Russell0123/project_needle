"""獨立核對 Wilcom 交接包。

python wilcom_handoff_check.py                    三個設計、全針法夾具與破壞反例
python wilcom_handoff_check.py 設計.json 資料夾    只核對一個現有的包

inspect() 自行解析 SVG 與 CSV，不使用產生器或 studio_geometry 的函式。
"""

import csv
import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
PACKS = ROOT / "workstreams/04-emb/handoff"
DESIGNS = {
    "ridge": ROOT / "workstreams/05-windows/qa/QA/ridge.json",
    "sample-badge": ROOT / "sample-badge.json",
    "one": ROOT / "workstreams/04-emb/case-one/one.json",
}
SVG = "{http://www.w3.org/2000/svg}"
FILLED = {"fill", "contour", "circular", "ripple", "satin"}
NAMES = {
    "run": "平針", "bean": "三次繡", "satin": "平包針", "fill": "填針", "manual": "手動針點",
    "zigzag": "Zigzag", "contour": "輪廓填針", "circular": "圓形填針", "ripple": "Ripple",
}


def parse(d):
    """回傳子路徑 [{start, segs, closed}]；每段為 [端點] 或 [控制點, 控制點, 端點]。"""
    tokens = re.findall(r"[A-Za-z]|-?\d+(?:\.\d+)?(?:e-?\d+)?", d)
    out, i = [], 0

    def take(n):
        nonlocal i
        vals = [float(t) for t in tokens[i : i + 2 * n]]
        i += 2 * n
        return [(vals[j], vals[j + 1]) for j in range(0, 2 * n, 2)]

    while i < len(tokens):
        cmd = tokens[i]
        i += 1
        if cmd == "M":
            out.append({"start": take(1)[0], "segs": [], "closed": False})
        elif cmd in "LC":
            out[-1]["segs"].append(take(1 if cmd == "L" else 3))
        elif cmd == "Z":
            out[-1]["closed"] = True
        else:
            raise ValueError(f"未預期的路徑指令 {cmd}")
    return out


def spline(p):
    """通過各節點的 Catmull-Rom 段。"""
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
        out.append([
            tuple(b[j] + (c[j] - a[j]) / 6 for j in (0, 1)),
            tuple(c[j] - (d[j] - b[j]) / 6 for j in (0, 1)),
            tuple(c),
        ])
    return out


def opened(p):
    return p[:-1] if p[0] == p[-1] else p


def expected(o):
    p, k = o["points"], o["kind"]

    def line(q):
        return spline(q) if o.get("smooth") and len(q) >= 3 else [[tuple(x)] for x in q[1:]]

    if k == "satin":
        n = len(p) // 2
        a, b = p[:n], p[n:][::-1]
        return [{"start": tuple(a[0]), "segs": line(a) + [[tuple(b[0])]] + line(b), "closed": True}]
    if k in FILLED:
        return [
            {"start": tuple(r[0]), "segs": [[tuple(x)] for x in r[1:]], "closed": True}
            for r in map(opened, [p] + ([o["hole"]] if o.get("hole") else []))
        ]
    return [{"start": tuple(p[0]), "segs": line(p), "closed": False}]


def near(a, b):
    return all(abs(x - y) < 2e-6 for x, y in zip(a, b))


def same(a, b):
    return (
        a["closed"] == b["closed"]
        and near(a["start"], b["start"])
        and len(a["segs"]) == len(b["segs"])
        and all(len(s) == len(t) and all(map(near, s, t)) for s, t in zip(a["segs"], b["segs"]))
    )


def same_ring(a, b):
    """孔洞可換起點與方向，但節點集合與相鄰關係要一致。"""
    p, q = [[s["start"]] + [g[-1] for g in s["segs"]] for s in (a, b)]
    if not a["closed"] or len(p) != len(q) or any(len(g) != 1 for g in a["segs"]):
        return False
    return any(
        all(map(near, p, r[i:] + r[:i])) for r in (q, q[::-1]) for i in range(len(q))
    )


def inspect(doc, files):
    """回傳問題清單；空清單表示通過。"""
    bad, objects, raw = [], doc["objects"], files["clean.svg"]
    if re.search(rb"inkstitch|inkscape|metadata|symbol|<use|<defs", raw, re.I):
        bad.append("殘留 Ink/Stitch 或輔助內容")
    namespaces = [n[1] for _, n in ET.iterparse(io.BytesIO(raw), ["start-ns"])]
    root = ET.fromstring(raw)
    if set(namespaces) != {SVG[1:-1]} or any(e.tag[: len(SVG)] != SVG for e in root.iter()):
        bad.append("命名空間")
    if [root.get(k) for k in ("width", "height", "viewBox")] != ["50mm", "50mm", "0 0 50 50"]:
        bad.append("尺寸")
    if any("transform" in e.attrib for e in root.iter()):
        bad.append("不應有 transform")
    shapes = list(root)
    if any(e.tag != SVG + "path" or len(e) for e in shapes):
        bad.append("只能有路徑")
    if len(shapes) != len(objects):
        return bad + ["物件數"]
    if [e.get("id") for e in shapes] != [f"piece{i}" for i in range(len(objects))]:
        bad.append("順序或 id")
    for i, (e, o) in enumerate(zip(shapes, objects)):
        filled = o["kind"] in FILLED
        if e.get("fill" if filled else "stroke") != o["color"] or e.get("stroke" if filled else "fill") != "none":
            bad.append(f"piece{i} 顏色")
        if o["kind"] == "zigzag" and float(e.get("stroke-width")) != o["params"]["width"]:
            bad.append(f"piece{i} 線寬")
        got, want = parse(e.get("d")), expected(o)
        if len(got) != len(want):
            bad.append(f"piece{i} 孔洞或子路徑數")
        elif not same(got[0], want[0]):
            bad.append(f"piece{i} 節點或曲線")
        elif want[1:] and not (same_ring(got[1], want[1]) and e.get("fill-rule") == "evenodd"):
            bad.append(f"piece{i} 孔洞")

    rows = list(csv.DictReader(io.StringIO(files["objects.csv"].decode("utf-8-sig"))))
    if len(rows) != len(objects):
        return bad + ["CSV 物件數"]
    note = files["CHECK.md"].decode("utf-8")
    record = note.partition("## 實測記錄")[2].partition("\n## ")[0]
    rest = note.replace(record, "", 1) if record else note
    if "預設樣式" not in record or "☐ 開　☐ 關" not in record:
        bad.append("CHECK.md 缺預設樣式")
    if any(o["kind"] == "fill" for o in objects) and "預期要填兩倍，實機量過才定案" not in note:
        bad.append("CHECK.md 缺行距倍率註記")
    for i, (r, o) in enumerate(zip(rows, objects)):
        q, tag = o["params"], f"CSV 第 {i + 1} 列 "
        fixed = {
            "順序": str(i + 1), "id": f"piece{i}", "Studio 針法": NAMES[o["kind"]],
            "顏色": o["color"], "拉補償 mm": str(q.get("pull_mm") or ""),
            "孔數": str(len(o["holes"]) if "holes" in o else int(bool(o.get("hole")))),
            "底針": "".join(
                f"{label} {'開' if q[k] else '關'}"
                for k, label in (("base", "填針底針"), ("center", "中心底針")) if k in q
            ),
        }
        bad += [tag + k for k, v in fixed.items() if r[k] != v]
        want = {"run": "可變針長開關、弦高、Min Length", "fill": "Min Length"}
        want["bean"] = want["run"]
        if r["實測要記"] != want.get(o["kind"], ""):
            bad.append(tag + "實測要記")
        double = r["預期 Wilcom 行距 mm（未驗）"]
        if (double != "") != (o["kind"] == "fill") or (double and abs(float(double) - 2 * q["pitch"]) > 1e-5):
            bad.append(tag + "預期 Wilcom 行距")
        blank = "＿／＿"
        cells = {
            "run": [blank, blank, blank, "—"], "bean": [blank, blank, blank, "—"], "fill": ["—", "—", blank, "＿"],
        }.get(o["kind"])
        line = f"| {i + 1}／piece{i} | " + " | ".join(cells or []) + " |"
        if (line in record.splitlines()) != bool(cells) or record.count(f"／piece{i} |") != bool(cells):
            bad.append(f"實測記錄 piece{i}")
        gap = q.get("pitch", q.get("peak", q.get("spacing")))
        if o.get("cycles"):  # 週期換算：另行取樣中心線，不信任產生器
            gap = center_length(o) / o["cycles"]
        for k, v in {"行距 mm": gap, "針長 mm": q.get("step", q.get("max")), "角度 °": q.get("angle")}.items():
            if (r[k] == "") != (v is None) or (v is not None and abs(float(r[k]) - v) > 1e-5):
                bad.append(tag + k)
        if not r["建議 Wilcom 物件"] or r["對應依據"] not in ("官方", "推論"):
            bad.append(tag + "Wilcom 對應")
        if rest.count(f"| {i + 1}／piece{i} |") != 2:
            bad.append(f"CHECK.md 缺 piece{i}")
    if "未驗" not in note:
        bad.append("CHECK.md 未標示未驗")
    return bad


def center_length(o):
    n = len(o["points"]) // 2
    rails = []
    for p in (o["points"][:n], o["points"][n:]):
        pts = [p[0]]
        if o.get("smooth") and n >= 3:
            for b, (c1, c2, c) in zip(p, spline(p)):
                pts += [
                    [(1 - t) ** 3 * b[j] + 3 * (1 - t) ** 2 * t * c1[j] + 3 * (1 - t) * t * t * c2[j] + t**3 * c[j]
                     for j in (0, 1)]
                    for t in (s / 24 for s in range(1, 25))
                ]
        else:
            pts = p
        rails.append(pts)
    mid = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(*rails)]
    return sum(((c[0] - b[0]) ** 2 + (c[1] - b[1]) ** 2) ** 0.5 for b, c in zip(mid, mid[1:]))


def every_kind():
    """三個設計沒用到的針法與設定。"""
    from studio_core import defaults

    square = [[5, 5], [15, 5], [15, 15], [5, 15]]

    def make(kind, points, params=None, **more):
        return dict(kind=kind, color="#123ABC", points=points, params={**defaults(kind), **(params or {})}, **more)

    rails = [[5, 30], [15, 28], [25, 30], [5, 34], [15, 32], [25, 34]]
    return dict(version=2, units="mm", reference="", objects=[
        make("zigzag", [[5, 40], [20, 40]], {"width": 2.5}),
        make("manual", [[5, 45], [7, 46], [9, 45]]),
        make("contour", square, hole=[[8, 8], [12, 8], [12, 12], [8, 12]]),
        make("circular", square + [square[0]]),
        make("ripple", square),
        make("fill", square, {"angle": -30}, commands={"start": 0, "end": 2, "trim": True},
             thread={"brand": "Demo|x", "code": "12"}),
        make("satin", rails, smooth=True, cycles=20,
             rungs=[[[10, 27], [10, 35]], [[15, 26], [15, 34]], [[20, 27], [20, 35]]]),
        make("run", [[30, 5], [35, 9], [40, 5]], smooth=True),
    ])


def breakages(files):
    """(名稱, 應出現的問題, 破壞後的包)，以 sample-badge 為底。"""
    def change(name, old, new):
        data = files[name].decode("utf-8")
        assert old in data, old
        return {**files, name: data.replace(old, new, 1).encode("utf-8")}

    svg = "clean.svg"
    lines = files[svg].decode("utf-8").split("\n")
    swapped = "\n".join([lines[0], lines[2], lines[1], *lines[3:]]).encode()
    missing = "\n".join(lines[:4] + lines[5:]).encode()
    curve = re.sub(r"C [^ ]+ [^ ]+ ", "L ", files[svg].decode("utf-8")).encode()
    hole = re.sub(r" Z M [^Z]*Z", " Z", files[svg].decode("utf-8")).encode()
    return [
        ("畫布比例", "尺寸", change(svg, 'viewBox="0 0 50 50"', 'viewBox="0 0 100 100"')),
        ("繡製順序", "順序或 id", {**files, svg: swapped}),
        ("少一物件", "物件數", {**files, svg: missing}),
        ("顏色", "piece1 顏色", change(svg, "#087B72", "#087B73")),
        ("節點偏 0.01 mm", "piece1 節點或曲線", change(svg, "M 10,19 ", "M 10.01,19 ")),
        ("曲線變直線", "piece2 節點或曲線", {**files, svg: curve}),
        ("孔洞消失", "piece1 孔洞或子路徑數", {**files, svg: hole}),
        ("孔洞移位", "piece1 孔洞", change(svg, "31.0,20.0", "31.5,20.0")),
        ("Ink/Stitch 屬性", "殘留 Ink/Stitch 或輔助內容",
         change(svg, "<path ", '<path xmlns:inkstitch="http://inkstitch.org/namespace" inkstitch:angle="0" ')),
        ("CSV 行距", "CSV 第 2 列 行距 mm", change("objects.csv", ",0.65,", ",0.45,")),
        ("預期行距沒加倍", "CSV 第 2 列 預期 Wilcom 行距", change("objects.csv", ",1.3,", ",0.65,")),
        ("漏記弦高", "CSV 第 1 列 實測要記", change("objects.csv", "、弦高", "")),
        ("缺實測列", "實測記錄 piece1", change("CHECK.md", "| 2／piece1 | — | — | ＿／＿ | ＿ |\n", "")),
        ("缺預設樣式", "CHECK.md 缺預設樣式", change("CHECK.md", "☐ 開　☐ 關", "")),
        ("倍率寫成定案", "CHECK.md 缺行距倍率註記", change("CHECK.md", "，實機量過才定案**", "**")),
    ]


def check_pull():
    from studio_core import blank, execute
    from wilcom_handoff import package
    doc = execute(blank(), "add", kind="satin", color="#123456",
                  points=[[5,5],[25,5],[5,9],[25,9]])
    doc = execute(doc, "add", kind="fill", color="#654321",
                  points=[[5,15],[35,15],[35,45],[5,45]])
    original = package(doc, "pull")
    for o in doc["objects"]:
        o["params"]["pull_mm"] = 0
    assert package(doc, "pull") == original
    for o, value in zip(doc["objects"], (.2,.5)):
        o["params"]["pull_mm"] = value
    files = package(doc, "pull")
    assert files["clean.svg"] == original["clean.svg"]
    rows = list(csv.DictReader(io.StringIO(files["objects.csv"].decode("utf-8-sig"))))
    note = files["CHECK.md"].decode("utf8")
    assert "拉補償 Studio 沒有設定" not in note
    assert [r["拉補償 mm"] for r in rows] == ["0.2","0.5"]
    for i, r in enumerate(rows):
        line = next(s for s in note.splitlines() if f"／piece{i} |" in s)
        for text in (line, r["其他設定"]):
            assert f"每側收縮補償 {r['拉補償 mm']} mm" in text
            assert "Wilcom 對應欄位未驗證" in text
            assert ("多約 0.2 mm" in text) == (i == 1)
    print("PASS pull CSV, CHECK.md, unchanged outline and zero")
    doc["version"] = 3
    fill = doc["objects"][1]
    fill["holes"] = [[[x,20],[x+4,20],[x+4,24],[x,24]] for x in (10,20)]
    fill["params"].pop("pull_mm")
    package(doc, "pull")
    fill["params"]["pull_mm"] = .2
    try:
        package(doc, "pull")
    except ValueError as exc:
        assert "收縮補償" in str(exc) and "孔洞" in str(exc), exc
    else:
        raise AssertionError("多洞補償未擋下")
    print("PASS v3 two holes")


def main():
    if len(sys.argv) == 3:
        folder = Path(sys.argv[2])
        doc = json.loads(Path(sys.argv[1]).read_text(encoding="utf8"))
        bad = inspect(doc, {n: (folder / n).read_bytes() for n in ("clean.svg", "objects.csv", "CHECK.md")})
        print("\n".join(bad) or "通過")
        return bool(bad)

    from wilcom_handoff import package

    check_pull()
    for name, source in DESIGNS.items():
        doc = json.loads(source.read_text(encoding="utf8"))
        with tempfile.TemporaryDirectory() as tmp:  # 兩個獨立行程，雜湊種子不同
            runs = []
            for turn in "ab":
                out = Path(tmp) / turn
                subprocess.run(
                    [sys.executable, str(ROOT / "wilcom_handoff.py"), str(source), str(out)],
                    check=True, capture_output=True, cwd=ROOT,
                )
                runs.append({f.name: f.read_bytes() for f in out.iterdir()})
        kept = {f.name: f.read_bytes() for f in (PACKS / name).iterdir()}
        assert runs[0] == runs[1] == kept, f"{name}：輸出不一致，或已提交的包過期"
        assert len(kept) == 3 and not (bad := inspect(doc, kept)), (name, bad)
        print(f"通過 {name}：{len(doc['objects'])} 個物件，重跑逐位元組相同")

    doc = every_kind()
    bad = inspect(doc, package(doc, "all"))
    assert not bad, bad
    print(f"通過 全針法夾具：{len(doc['objects'])} 個物件")

    crossed = dict(version=2, units="mm", reference="", objects=[dict(
        kind="satin", color="#123ABC", points=[[5, 5], [12, 5], [12, 9], [5, 9]],
        params={"spacing": 0.4, "center": False},
    )])
    try:
        package(crossed, "crossed")
    except ValueError as error:
        assert "雙軌交叉" in str(error), error  # 要由本工具擋下，不是別的規則
        print("擋下 交叉雙軌")
    else:
        raise AssertionError("交叉雙軌未被擋下")

    doc = json.loads(DESIGNS["sample-badge"].read_text(encoding="utf8"))
    for name, want, files in breakages(package(doc, "sample-badge")):
        bad = inspect(doc, files)
        assert want in bad, f"反例漏抓：{name} → {bad}"
        print(f"抓到 {name}：{'、'.join(bad)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
