"""Local preset files and standalone printable job sheets."""

import base64, json
from html import escape
from pathlib import Path
from tkinter import filedialog, simpledialog
from thread_plan import assignments
from route_audit import audit, summary
from sample_pack import picture
from studio_core import DISPLAY_KINDS as KINDS, check_params, defaults

VERSION = "0.6.0-dev.10"


def label(value):
    if (
        not isinstance(value, str)
        or not value.strip()
        or not value.isprintable()
        or len(value) > 80
    ):
        raise ValueError("請填 1 至 80 字的名稱")
    return value.strip()


def preset(app, save):
    if app.index < 0 or app.busy or app.mode or app.pending():
        app.tell("請先完成編輯、按 Enter 確認欄位並選取物件")
        return
    obj = app.doc["objects"][app.index]
    kind = obj["kind"]
    try:
        if save:
            name = simpledialog.askstring(
                "儲存預設", f"{KINDS[kind]} ｜ 布料、襯材或用途名稱", parent=app
            )
            if name is None:
                return
            data = dict(
                format="needle-preset-1",
                name=label(name),
                kind=kind,
                params=obj["params"],
            )
            if "cycles" in obj:
                data["cycles"] = obj["cycles"]
            dest = filedialog.asksaveasfilename(
                defaultextension=".preset.json",
                filetypes=[("Needle", "*.preset.json")],
                title="另存參數預設",
            )
            if not dest:
                return
            path = Path(dest)
            if (
                path.exists()
                and json.loads(path.read_text(encoding="utf8")).get("format")
                != "needle-preset-1"
            ):
                raise ValueError("不可覆寫專案")
            path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8"
            )
            app.tell("已儲存預設 " + data["name"])
        else:
            src = filedialog.askopenfilename(
                filetypes=[("Needle", "*.preset.json"), ("JSON", "*.json")],
                title="套用同針法預設",
            )
            if not src:
                return
            data = json.loads(Path(src).read_text(encoding="utf8"))
            if data.get("format") != "needle-preset-1" or data["kind"] != kind:
                raise ValueError("預設不符，請選 " + KINDS[kind] + " 預設")
            name = label(data["name"])
            check_params(kind, data["params"])
            if app.change("set", params={**defaults(kind), **data["params"]}, cycles=data.get("cycles")):
                app.tell(f"物件 {app.index + 1} 已套用 {name}，請重算預覽")
    except Exception as e:
        app.tell("預設失敗 " + str(e))


def sheet(doc, folder, title):
    report = audit(doc, folder)
    if report["sha256"] != json.loads((folder / "audit.json").read_text())["sha256"]:
        raise ValueError("DST 已變更，請重算")
    img = base64.b64encode(
        picture((folder / "design.dst").read_bytes(), report)
    ).decode()
    w, h = report["dimensions_mm"]
    total = sum(b["count"] for b in report["blocks"])
    hole = report.get("hole") or {}
    blocked = (
        hole.get("interior_points")
        or hole.get("stitch_segments")
        or any(f["status"] == "over" for f in report["fill_limits"])
    )
    warning = (
        '<div style="border:2px solid #922b21;padding:6px;color:#922b21">暫停生產 ｜ '
        + escape(summary(report))
        + "</div>"
        if blocked
        else ""
    )
    rows = []
    for i, ((rgb, t), b) in enumerate(
        zip(assignments(doc), report["blocks"], strict=True), 1
    ):
        cells = "".join(
            "<td>" + escape(t.get(key) or "待填") + "</td>"
            for key in ("brand", "material", "code", "needle")
        )
        rows.append(
            f'<tr><td>{i:02}</td><td><b style="color:{rgb}">■</b> {rgb}</td>{cells}<td>{b["count"]}</td></tr>'
        )
    return f"""<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><title>生產工作單 · {escape(label(title))}</title>
<style>
@page{{size:A4;margin:15mm}}body{{color:#163449;margin:auto;max-width:180mm;font:11pt/1.6 "Microsoft JhengHei",sans-serif;overflow-wrap:anywhere}}
header{{padding:12px 0;color:#087b72;letter-spacing:2px;border-bottom:3px solid}}h1{{font-size:20pt;margin:10px 0}}
img{{display:block;width:92mm;margin:4mm auto}}table{{width:100%;border-collapse:collapse;font-size:10pt}}th,td{{text-align:left;border-bottom:1px solid #9fb5bc;padding:6px}}th{{color:#087b72}}tr,footer{{break-inside:avoid}}td:nth-child(2){{white-space:nowrap}}footer{{margin-top:6mm;font-size:9pt}}small{{font-family:monospace}}
</style><header>NEEDLE　 /　 生產工作單　 ·　 Studio {VERSION}</header>
<h1>{escape(label(title))}</h1>{warning}
<strong>設計落針外框 {w:g} × {h:g} mm　｜　{total} 針　｜　{len(rows)} 色段　｜　{len(report["change_records"])} 次換色</strong>
<img alt="針路示意，非原尺寸" src="data:image/png;base64,{img}">
<table><thead><tr><th>順序</th><th>設計色</th><th>品牌</th><th>線材規格</th><th>線號</th><th>針位</th><th>針數</th></tr></thead><tbody>{"".join(rows)}</tbody></table>
<footer>{escape(summary(report))}<br>線材為專案指定，實際線色、剪線與試繡均待核對。圖片非原尺寸。<br>
布料／襯材 __________________　數量 ______　核對人 __________<br>
<small>DST SHA-256　{report["sha256"]}</small></footer></html>"""


def print_sheet(app):
    if app.busy or app.pending() or app.mode or not app.cache:
        app.tell("請先按 Enter 確認變更並重算預覽，再輸出工作單")
        return
    title = simpledialog.askstring(
        "生產工作單", "設計名稱與版本（例如 布章 A / R2）", parent=app
    )
    if title is None:
        return
    try:
        content = sheet(app.doc, app.cache, title)
        dest = filedialog.asksaveasfilename(
            title="儲存工作單，瀏覽器開啟後按 Ctrl+P",
            defaultextension=".html",
            filetypes=[("HTML", "*.html")],
        )
        if dest:
            if Path(dest).suffix.lower() != ".html":
                raise ValueError("請使用 .html")
            Path(dest).write_text(content, encoding="utf8")
            app.tell("已儲存工作單，用瀏覽器開啟後按 Ctrl+P 列印或另存 PDF")
    except Exception as e:
        app.tell("工作單失敗 " + str(e))
