"""Operator-supplied assignments, kept outside the generated stitch data."""

import csv, io, re
from dst_audit import inspect_dst

LABELS = {
    "brand": "線品牌",
    "code": "線色號",
    "needle": "上機針位",
    "material": "線材規格",
}


def validate_thread(t):
    if not isinstance(t, dict) or not t.keys() <= LABELS.keys():
        raise ValueError("線材欄位不符")
    for k, v in t.items():
        if (
            not isinstance(v, str)
            or len(v) > 60
            or not v.isprintable()
            or v != v.strip()
            or v.startswith(("=", "+", "-", "@"))
        ):
            raise ValueError(f"{LABELS[k]} 需簡短純文字")
    if t.get("needle") and not re.fullmatch("[1-9][0-9]{0,2}", t["needle"]):
        raise ValueError("針位留空或填 1 至 999，請另核對機台")


def assignments(doc):
    groups = []
    for obj in doc["objects"]:
        rgb = obj["color"].upper()
        if not groups or groups[-1][0] != rgb:
            groups.append((rgb, {}))
        row = groups[-1][1]
        t = obj.get("thread", {})
        validate_thread(t)
        for k, v in t.items():
            if not v:
                continue
            if k in row and v != row[k]:
                raise ValueError("相鄰同色會合併，請統一線材及針位")
            row[k] = v
    return groups


def sheet(doc, report):
    groups = assignments(doc)
    if [rgb for rgb, _ in groups] != [b["rgb"] for b in report["blocks"]]:
        raise ValueError("設計色序與官方線表不同，無法可靠對應針位")
    buf = io.StringIO(newline="")
    rows = csv.writer(buf)
    material = any(t.get("material") for _, t in groups)
    rows.writerow(
        [
            "色段順序",
            "設計 RGB",
            "落針點",
            "最長針步 mm",
            "指定線品牌",
            "指定線色號",
            "指定上機針位",
            "實體對色",
            "機台核對",
            *(["線材規格"] if material else []),
        ]
    )
    for i, ((rgb, t), b) in enumerate(zip(groups, report["blocks"]), 1):
        rows.writerow(
            [
                i,
                rgb,
                b["count"],
                b["max_mm"],
                *(t.get(k, "") for k in ("brand", "code", "needle")),
                "未知",
                "未驗",
                *([t.get("material", "")] if material else []),
            ]
        )
    return buf.getvalue().encode("utf-8-sig")


def write_sheet(doc, folder):
    report = inspect_dst(
        (folder / "design.dst").read_bytes(),
        (folder / "threads.txt").read_text(encoding="utf8"),
    )
    (folder / "threads.csv").write_bytes(sheet(doc, report))
