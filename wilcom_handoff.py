"""把 Studio JSON 轉成 Wilcom 交接包：clean.svg、objects.csv、CHECK.md。

用法：python wilcom_handoff.py 設計.json 輸出資料夾
只準備輪廓與設定表，不寫 EMB。Wilcom 實際匯入結果未驗。
"""

import argparse
import csv
import io
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from studio_core import CLOSED, FILL_METHODS, KINDS, validate
from studio_geometry import holes, area2, path, rails_for, sample, simple, spacing_mm
from thread_plan import LABELS

DOCS = "https://docs.wilcom.com/embroiderystudio/28/en/ProductHelp/"
HELP26 = "https://docs.wilcom.com/embroiderystudio/26/en/OnlineHelp/"
HELP29 = "https://documentation.wilcom.com/embroiderystudio/29/en/ProductHelp/"
SOURCES = {
    "convert": ("向量轉刺繡物件、Complex Turning 角度線", DOCS + "Automatic/automatic/automatic-7.htm"),
    "corel": ("CorelDRAW 轉換、Turning Satin 標記、拉補償加倍", DOCS + "Automatic/automatic/automatic-6.htm"),
    "run": ("Run、Triple Run", DOCS + "Digitizing/stitches/stitches-3.htm"),
    "count": ("Run Count 預設三次", DOCS + "Digitizing/stitches/stitches-5.htm"),
    "column": ("Column C 固定寬度", DOCS + "Digitizing/digitizing/digitizing-9.htm"),
    "words": ("Complex Fill、Contour、Zigzag、Stitch spacing 定義", DOCS + "glossary/glossary.htm"),
    "offset": ("Offset Fill（26 版文件）", HELP26 + "Decorative/curves/Offset_fills.htm"),
    "spiral": ("Spiral Fill（29 版文件）", HELP29 + "Decorative/curves/curves-6.htm"),
    "manual": ("Manual 逐針輸入（e4 文件）", "https://docs.wilcom.com/embroiderystudio/e4/en/MainHelp/Modifying/functions/Digitizing_manual_stitches.htm"),
    "row": ("Tatami 行距＝每列之間（e4 文件）", "https://docs.wilcom.com/embroiderystudio/e4/en/MainHelp/Digitizing/stitches/Tatami_density.htm"),
    "forward": ("Tatami 行距＝兩個前進列之間（Program Split 頁）", DOCS + "Decorative/patterns/patterns-9.htm"),
    "fixed": ("Satin 關閉 Auto Spacing 才能填固定間距", "https://docs.wilcom.com/embroiderystudio/28/en/OnlineHelp/Digitizing/stitches/stitches-9.htm"),
    "length": ("可變針長、Chord Gap、Min Length（29 版文件）", HELP29 + "Digitizing/stitches/stitches-4.htm"),
    "tatami": ("Tatami 行距與 Min Length（29 版文件）", HELP29 + "Digitizing/stitches/stitches-17.htm"),
    "presets": ("預設樣式開關（29 版文件）", HELP29 + "Basics/settings/settings-7.htm"),
    "underlay": ("底針類型", "https://docs.wilcom.com/embroiderystudio/28/en/OnlineHelp/Quality/stabilizing/stabilizing-7.htm"),
}
# 建議類型、依據程度、出處。「官方」只指該類型的用途有文件可查，不指匯入結果已驗。
WILCOM = {
    "run": ("Run", "官方", ("run", "length")),
    "bean": ("Triple Run（Run Count 3）", "官方", ("run", "count", "length")),
    "satin": ("Complex Turning + Satin", "官方", ("convert", "corel", "fixed")),
    "fill": ("Complex Fill + Tatami", "官方", ("convert", "words", "row", "forward", "tatami")),
    "zigzag": ("Column C + Zigzag", "推論", ("column", "words")),
    "contour": ("Complex Fill + Offset Fill", "推論", ("offset", "words")),
    "circular": ("Complex Fill + Spiral Fill", "推論", ("spiral",)),
    "ripple": ("Complex Fill + Spiral Fill", "推論", ("spiral",)),
    "manual": ("Manual（在 Wilcom 逐針輸入）", "推論", ("manual",)),
}
# Studio 沒有、但會改變針路的 Wilcom 設定；只記實際值，不替 Wilcom 猜預設。
RUN_FIELDS = ("可變針長開關", "弦高", "Min Length")
MEASURE = {"run": RUN_FIELDS, "bean": RUN_FIELDS, "fill": ("Min Length",)}
COLUMNS = (
    "順序", "id", "Studio 針法", "建議 Wilcom 物件", "對應依據", "顏色",
    "行距 mm", "預期 Wilcom 行距 mm（未驗）", "針長 mm", "角度 °", "底針", "拉補償 mm", "孔數",
    "其他設定", "實測要記",
)


def num(v):
    return f"{round(v, 6):g}"


def point(p):
    return f"({num(p[0])}, {num(p[1])})"


def ring(points):
    return points[:-1] if points[0] == points[-1] else points


def outline(o):
    """單一物件的 SVG 路徑與樣式。"""
    k, p, smooth = o["kind"], o["points"], o.get("smooth", False)
    if k == "satin":
        # 兩條開放軌會被當成兩條線；轉換需要可填滿的封閉形，所以沿 A 軌去、B 軌回。
        # 曲線公式反向後仍是同一條曲線，因此不必取樣，也不改節點。
        a, b = rails_for(o)
        if not simple(a + b[::-1]):
            raise ValueError("平包針雙軌交叉或過窄，無法組成單一輪廓")
        n = len(p) // 2
        d = path(p[:n], smooth) + " L" + path(p[n:][::-1], smooth)[1:] + " Z"
    elif k in CLOSED:
        d = path(ring(p)) + " Z"
        for inner in holes(o):
            h = ring(inner)
            d += " " + path(h[::-1] if area2(h) * area2(ring(p)) > 0 else h) + " Z"
    else:
        width = num(o["params"]["width"]) if k == "zigzag" else "0.25"
        return path(p, smooth), {"fill": "none", "stroke": o["color"], "stroke-width": width}
    return d, {"fill": o["color"], "fill-rule": "evenodd", "stroke": "none"}


def clean_svg(doc):
    root = ET.Element(
        "svg",
        xmlns="http://www.w3.org/2000/svg",
        width="50mm",
        height="50mm",
        viewBox="0 0 50 50",
    )
    for i, o in enumerate(doc["objects"]):
        d, style = outline(o)
        ET.SubElement(root, "path", {"id": f"piece{i}", **style, "d": d})
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8") + b"\n"


def extras(o):
    """沒有專屬欄位的 Studio 設定，避免交接時默默遺失。"""
    q, out = o["params"], []
    if q.get("pull_mm"):
        out.append(f"Studio 每側收縮補償 {q['pull_mm']} mm（Wilcom 對應欄位未驗證）")
        if o["kind"] == "fill":
            out.append("方填針測例每側實際外移比設定多約 0.2 mm，須試繡確認")
    if q.get("split_mm"):
        out.append(f"長針分割 {num(q['split_mm'])} mm")
    for key, label in (("edge_base", "沿邊底針"), ("zig_base", "鋸齒底針")):
        if q.get(key):
            out.append(label + "開")
    for key, label in (("width", "寬度 mm"), ("lines", "波紋線數")):
        if key in q:
            out.append(f"{label} {num(q[key])}")
    for key, label in (
        ("clockwise", "順時針"), ("tie_in", "起針鎖針"),
        ("tie_out", "退針鎖針"), ("lock", "首尾鎖針"),
    ):
        if key in q:
            out.append(f"{label} {'開' if q[key] else '關'}")
    if o.get("cycles"):
        out.append(f"目標週期數 {o['cycles']}")
    c = o.get("commands", {})
    for key, label in (("start", "起點"), ("end", "終點")):
        if key in c:
            out.append(f"{label} {point(o['points'][c[key]])}")
    if c.get("trim"):
        out.append("物件後剪線")
    out += [f"{LABELS[k]} {v}" for k, v in o.get("thread", {}).items() if v]
    return "；".join(out)


def row(i, o):
    k, q = o["kind"], o["params"]
    gap = spacing_mm(o) if k == "satin" else q.get("pitch", q.get("peak"))
    length = q.get("step", q.get("max"))
    under = ""
    for key, label in (("base", "填針底針"), ("center", "中心底針")):
        if key in q:
            under = f"{label} {'開' if q[key] else '關'}"
    return dict(zip(COLUMNS, (
        str(i + 1), f"piece{i}", KINDS[k], WILCOM[k][0], WILCOM[k][1], o["color"],
        "" if gap is None else num(gap),
        doubled(o),
        "" if length is None else num(length),
        num(q["angle"]) if "angle" in q else "",
        under, str(q["pull_mm"]) if q.get("pull_mm") else "", str(len(holes(o))), extras(o),
        "、".join(MEASURE.get(k, ())),
    )))


def objects_csv(rows):
    buf = io.StringIO(newline="")
    out = csv.DictWriter(buf, COLUMNS, lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
    return buf.getvalue().encode("utf-8-sig")  # BOM 讓 Excel 正確顯示中文


def extent(o):
    if o["kind"] == "satin":
        a, b = rails_for(o)
        pts = a + b
    else:
        pts = sample(o["points"], o.get("smooth", False))
    lo, hi = [[f(p[i] for p in pts) for i in (0, 1)] for f in (min, max)]
    return f"{hi[0] - lo[0]:.2f} × {hi[1] - lo[1]:.2f}"


def doubled(o):
    """Tatami 預期填的行距：Studio 量相鄰兩列，Wilcom 預期量同方向兩列。實機未驗。"""
    return num(o["params"]["pitch"] * 2) if o["kind"] == "fill" else ""


def seen(o):
    k = o["kind"]
    if k in CLOSED or k == "satin":
        return "封閉填色形" + (f"，中間 {len(holes(o))} 個孔，孔內無色" if holes(o) else "")
    return "開放線條" + ("，粗線" if k == "zigzag" else "")


def settings(o, r):
    k, q, out = o["kind"], o["params"], [r["建議 Wilcom 物件"]]
    if r["行距 mm"]:
        out.append(("間距 " if k in ("satin", "zigzag") else "行距 ") + r["行距 mm"])
    if doubled(o):
        out[-1] += f"（Wilcom 預期填 {doubled(o)}，實機量過才定案）"
    if k == "satin":
        out.append("關 Auto Spacing")
    if r["針長 mm"]:
        out.append(("最大針長 " if "max" in q else "針長 ") + r["針長 mm"])
    if r["角度 °"]:
        out.append(f"角度 {r['角度 °']}°")
    if "base" in q:
        out.append("底針開（類型依布料選）" if q["base"] else "底針關")
    if "center" in q:
        out.append("底針 Center Run" if q["center"] else
                   "中心底針關" if q.get("edge_base") or q.get("zig_base") else "底針關")
    if r["其他設定"]:
        out.append(r["其他設定"])
    return "；".join(out).replace("|", "\\|")


def check_md(doc, rows, name):
    objects = doc["objects"]
    kinds = {o["kind"] for o in objects}
    text = [
        f"# Wilcom 驗收表｜{name}",
        "",
        f"共 {len(objects)} 個物件，畫布 50 × 50 mm。**Wilcom 匯入與轉換結果未驗**，請照實填。",
        "",
        "1. 新設計匯入 `clean.svg`。先看物件數與尺寸；若比例不對，停下來記錄，不要手動縮放。",
        "2. 轉換前先記「Use preset styles for traditional tools」是否勾選；它會影響轉換後的針法與底針。",
        "3. 由順序 1 開始，逐一選向量 → 右鍵 Convert → 轉成下表類型，再填設定。",
        "4. 核對 Color-Object List 的順序。匯入後 id 可能不保留，以順序和顏色認物件。",
        "5. 還沒改設定前，先填「實測記錄」的轉換後原值；改完再填最後值。",
        "6. 另存 EMB，關閉，重開磁碟上的檔，填「重開後核對」。",
        "",
        "## 匯入與設定",
        "",
        "| 順序／id | 該看到 | 尺寸 mm | 該設 | 對應 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for o, r in zip(objects, rows):
        text.append(
            f"| {r['順序']}／{r['id']} | {o['color']} {seen(o)} | {extent(o)} "
            f"| {settings(o, r)} | {r['對應依據']} |"
        )
    if any(o["params"].get("pull_mm") for o in objects):
        text += ["", "尺寸是輪廓外框，不含線寬與拉補償。表中拉補償為 Studio 每側設定，請另記 Wilcom 實際套用的值。"]
    else:
        text += ["", "尺寸是輪廓外框，不含線寬與拉補償。拉補償 Studio 沒有設定，請記下 Wilcom 實際套用的值。"]
    if kinds & set(FILL_METHODS):
        text += [
            "",
            "**行距先驗一次**：Studio 的行距是相鄰兩列的距離。Wilcom 文件有兩種說法（每列之間、"
            "兩個前進列之間）。填完後量連續十個列間距，除以十，得到相鄰列距。",
        ]
    if "fill" in kinds:
        text += [
            "",
            "**Tatami 預期要填兩倍，實機量過才定案**：依據是 Wilcom 官方部落格（2019 年，由總控查核）"
            "寫明量同方向的兩列。先填預期值；若量到的相鄰列距是 Studio 行距的兩倍，表示不該加倍，"
            "改填 Studio 原值，並記在備註。",
        ]
    if any(o["params"].get("angle") for o in objects):
        text += ["", "**角度先看方向**：Studio 0° 為水平，正值逆時針。Wilcom 的正負方向未查到依據，請看畫面確認。"]
    satins = [(r, o) for r, o in zip(rows, objects) if o["kind"] == "satin"]
    if satins:
        text += [
            "",
            "**平包針角度線**：雙軌已合成一個封閉輪廓，因為兩條開放線轉換後會是兩條線，不是一個包針面。"
            "轉 Complex Turning 時，依下列兩端點輸入角度線（左上角為原點，y 向下，mm）：",
            "",
        ]
        for r, o in satins:
            n = len(o["points"]) // 2
            lines = o.get("rungs") or list(zip(o["points"][:n], o["points"][n:]))
            text.append(f"- {r['id']}：" + "、".join(f"{point(a)}→{point(b)}" for a, b in lines))
    if "manual" in kinds:
        text += ["", "**手動針點**：向量只供描點。轉成 Run 會重排針點，請用 Manual 逐節點輸入。"]
    text += [
        "",
        "## 實測記錄",
        "",
        "Studio 沒有這些設定，所以沒有預期值。照畫面抄，不要用教學影片的數字代替。",
        "",
        "- 預設樣式（Use preset styles for traditional tools）：☐ 開　☐ 關",
    ]
    measured = [(r, MEASURE[o["kind"]]) for o, r in zip(objects, rows) if o["kind"] in MEASURE]
    if measured:
        text += [
            "",
            "每格填「轉換後原值／最後值」，單位 mm；開關填開或關。",
            "",
            "| 順序／id | 可變針長開關 | 弦高 | Min Length | 實量相鄰列距 |",
            "| --- | --- | --- | --- | --- |",
        ]
        for r, fields in measured:
            cells = ["＿／＿" if f in fields else "—" for f in RUN_FIELDS]
            cells.append("＿" if r["預期 Wilcom 行距 mm（未驗）"] else "—")
            text.append(f"| {r['順序']}／{r['id']} | {' | '.join(cells)} |")
    if kinds & {"run", "bean"}:
        text += [
            "",
            "可變針長開啟時，弦高是針跡可偏離輪廓的最大距離，Min Length 是縮短的下限。",
        ]
    text += [
        "",
        "## 重開後核對",
        "",
        "每格填實際值；和預期不同就寫出來。Tatami 行距列的是 Wilcom 欄位預期值（未驗）。",
        "",
        "| 順序／id | 可單選 | 類型 | 顏色 | 行距 | 針長 | 角度 | 底針 | 孔數 | 尺寸 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for o, r in zip(objects, rows):
        under = r["底針"].split(" ")[-1]
        want = (o["color"], r["預期 Wilcom 行距 mm（未驗）"] or r["行距 mm"], r["針長 mm"], r["角度 °"], under, r["孔數"], extent(o))
        cells = " | ".join(f"{v}→＿" if v else "—" for v in want)
        text.append(f"| {r['順序']}／{r['id']} | ＿ | ＿ | {cells} |")
    first = next((r for r in rows if r["行距 mm"]), None)
    if first:
        start = first["預期 Wilcom 行距 mm（未驗）"] or first["行距 mm"]
        wider = num(float(start) + 0.1)
        text += [
            "",
            f"- [ ] 可編輯測試：只選 {first['id']}，行距欄位 {start} → {wider}（定案值不同就從定案值加 0.1），重算後針數有變；"
            f"另存、重開仍可選、欄位值不變，其他物件不變。",
        ]
    text += [
        "",
        "Wilcom 版本：＿　　總針數：＿　　備註：＿",
        "",
        "## 依據",
        "",
        "「官方」指文件有寫這個類型的用途；「推論」是找最接近的類型，針路不會相同。兩者都未實機驗證。",
        "",
    ]
    used = ["convert", "presets", "underlay"] + [s for k in WILCOM if k in kinds for s in WILCOM[k][2]]
    for s in SOURCES:
        if s in used:
            text.append(f"- [{SOURCES[s][0]}]({SOURCES[s][1]})")
    return ("\n".join(text) + "\n").encode("utf-8")


def package(doc, name):
    """回傳 {檔名: bytes}；內容只由設計與名稱決定。"""
    validate(doc)
    if not doc["objects"]:
        raise ValueError("請先建立物件")
    rows = [row(i, o) for i, o in enumerate(doc["objects"])]
    return {
        "clean.svg": clean_svg(doc),
        "objects.csv": objects_csv(rows),
        "CHECK.md": check_md(doc, rows, name),
    }


def main():
    parser = argparse.ArgumentParser(description="Studio JSON → Wilcom 交接包")
    parser.add_argument("project", type=Path)
    parser.add_argument("folder", type=Path)
    opt = parser.parse_args()
    files = package(json.loads(opt.project.read_text(encoding="utf8")), opt.project.stem)
    opt.folder.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (opt.folder / name).write_bytes(data)
    print(f"{opt.folder}: {', '.join(files)}")


if __name__ == "__main__":
    main()
