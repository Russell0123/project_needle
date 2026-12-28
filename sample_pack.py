"""Create a local sample ZIP from the exact DST displayed in Studio."""

import csv, io, json, zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from thread_plan import sheet
from dst_audit import records
from machine import node_name
from route_audit import audit, summary


def table(rows):
    buf = io.StringIO(newline="")
    csv.writer(buf).writerows(rows)
    return buf.getvalue().encode("utf-8-sig")


def picture(data, report):
    blocks = report["blocks"]
    w, h = 1300, max(1100, 260 + 105 * len(blocks))
    img = Image.new("RGB", (w, h), "#EDF2F4")
    draw = ImageDraw.Draw(img)
    ink = "#19364A"

    def label(x, y, msg, size=24, color=ink):
        draw.text((x, y), msg, font=ImageFont.load_default(size=size), fill=color)

    draw.rectangle((0, 0, w, 110), fill=ink)
    label(42, 30, "NEEDLE    /    STITCH PREVIEW", 35, "white")
    label(1020, 40, "SAMPLE   /   DST", 24, "white")
    draw.rectangle((40, 150, 940, 1050), fill="white")
    (x0, x1), (y0, y1) = report["bounds_tenths_mm"]
    scale = 818 / max(x1 - x0, y1 - y0, 1)

    def xy(pt):
        return (
            490 + scale * (pt[0] - (x0 + x1) / 2),
            600 + scale * (pt[1] - (y0 + y1) / 2),
        )

    idx = 0
    for _, k, a, b in records(data):
        if k == "change":
            idx += 1
        if k != "stitch":
            continue
        c = blocks[idx]["rgb"]
        x, y = xy(b)
        draw.line([xy(a), (x, y)], fill=c, width=3)
        draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill=c)
    label(980, 170, "THREAD ORDER", 26)
    for i, block in enumerate(blocks):
        y = 235 + i * 105
        draw.rounded_rectangle((980, y, 1043, y + 63), radius=9, fill=block["rgb"])
        label(1060, y, f"{i + 1:02}   {block['rgb']}")
        label(1060, y + 34, f"{block['count']} stitches", 20)
    width, height = report["dimensions_mm"]
    label(980, h - 165, f"{width:.1f} x {height:.1f} mm", 27)
    label(980, h - 115, "DST bounds", 21)
    label(980, h - 76, "Not to scale", 21)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def package(doc, cache, out):
    data = (cache / "design.dst").read_bytes()
    report = audit(doc, cache)
    blocks = report["blocks"]
    total = sum(b["count"] for b in blocks)
    hole = report["hole"]
    if report["hole_blockers"]:
        d = report["hole_blockers"][0]
        reason = {"owner": "孔內有主人針步", "unknown": "孔內針步來源不明",
                  "jump": "跨孔跳針未確認剪線要求"}[d["category"]]
        raise ValueError(
            f"{reason}，停止打包。"
            f" 孔物件 {d['object']}、色段 {d['color_block']}、指令 {d['record']}："
            f"{d['from_mm']} → {d['to_mm']} mm；完整位置見 audit.json。"
        )
    if any(x["status"] == "over" for x in report["fill_limits"]):
        raise ValueError("填針色段超過專案設定，請檢查面針、底針及連接針後重算")
    # The final DST cannot reconstruct the original record numbers. Preserve
    # only the history, after independently checking the entire current audit.
    previous = cache / "audit.json"
    if previous.is_file() and hole:
        saved = json.loads(previous.read_bytes())
        history = saved.pop("detours", None)
        if history and saved == json.loads(json.dumps(report)):
            report["detours"] = history
    form = [["試繡項目", "填寫欄", "單位或說明"]]
    for i, b in enumerate(blocks, 1):
        form.append([f"第 {i} 段實體線號", "", b["rgb"] + "，請填品牌及線號"])
    for name, note in [
        ("日期", ""),
        ("布料材質", "成分、厚度及彈性"),
        ("襯材", ""),
        ("機型", ""),
        ("針與線規格", ""),
        ("目標尺寸", "寬 × 高 mm"),
        ("試繡實測尺寸", "寬 × 高 mm"),
        ("數量", "件"),
        ("幣別", ""),
        ("直接使用所附 DST 的試繡費", "請註明單件或總價"),
        ("店家另行製版費", "如需重製，請另列報價"),
        ("其他費用", "材料、運費、稅等"),
        ("跳針與剪線設定", "請核對機台設定"),
        ("孔洞及浮線", ""),
        ("縮皺及對位", ""),
        ("修改及複驗", ""),
    ]:
        form.append([name, "", note])
    width, height = report["dimensions_mm"]
    note = f"""Project Needle ｜ 試繡前核對
design.dst 是機器檔。先解壓縮。尚未試繡或報價。
依 threads.csv 的順序配線，RGB 僅為目標色。品牌、色號及針位為人工指定，實體對色未知，剪線與機台設定須另核對。
preview.png 依 DST 針步繪製，未顯示跳針，非等比例與成品效果。
請在 trial.csv 填寫材料、實測與報價，直接用檔和另行製版分開記錄。

DST 落針外框 {width} × {height} mm。實物尺寸與縮率未驗。
{total} 個落針點，{len(blocks)} 色段，{len(report["change_records"])} 次換色指令。
最大落針步長 {report["max_stitch_mm"]} mm。這是檔案量測，請另確認機台限制。
跳針指令 {len(report["jumps"])} 筆。長移動可能拆成數筆，實際機台動作未驗。
剪線無法從此 DST 的跳針序列確定，須核對機台設定及試繡結果。
"""
    if any(
        o.get("thread", {}).get("brand") in ("測試甲", "測試乙") for o in doc["objects"]
    ):
        note += "範例線品牌、色號與針位皆為測試資料，請先更換並核對機台。\n"
    if hole:
        for h in report["holes"]:
            note += f"孔物件 {h['object']}，其他物件覆蓋 {len(h['categories']['overlay'])} 筆，詳見 audit.json。\n"
        note += f"跨孔跳針 {hole['jump_segments']}。起始定位假設換色已斷線，實機未驗。\n"
    else:
        note += "設計未定義留空孔洞。\n"
    note += summary(report) + "\n填針檢查含底針與連接針，同色合併段不推定單件結果。\n"
    note += "逐筆跳針與換色索引見 audit.json。從第 1 筆起算，座標以 0.1 mm 為單位，Y 向下。\n"
    for req in report.get("requested_commands", []):
        obj = doc["objects"][req["object"] - 1]
        satin = obj["kind"] == "satin"
        note += (
            f"物件 {req['object']} 設計要求（{'兩側' if satin else '外圈'}節點從 1 起算） "
            + " ".join(
                f"{title} {node_name(obj, req[k]) if satin else req[k] + 1}"
                for k, title in [("start", "開始"), ("end", "結束")]
                if k in req
            )
            + (" 請求剪線，實際未知" if req.get("trim") else "")
            + "\n"
        )
    contents = {
        "design.dst": data,
        "threads.csv": sheet(doc, report),
        "trial.csv": table(form),
        "preview.png": picture(data, report),
        "audit.json": json.dumps(report, indent=2).encode(),
        "README.txt": note.encode("utf-8-sig"),
    }
    with zipfile.ZipFile(out, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for name, raw in contents.items():
            z.writestr(name, raw)
    return report
