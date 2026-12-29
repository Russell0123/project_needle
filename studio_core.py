"""Needle Studio v2 mm documents and shared GUI / batch commands."""

import centerline
import machine
import nodes
import outline
import shutil
import json, math, os, re, tempfile
from studio_geometry import (
    holes, hole_fields, project_version,
    simple,
    check_rungs,
    spacing_mm,
    area2,
    check_geometry,
    path as make_path,
)
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as ET
from dst_audit import long_stitches, records
from ink.export import export
from thread_plan import validate_thread, write_sheet

FILL_METHODS = {
    "fill": "tatami_fill",
    "contour": "contour_fill",
    "circular": "circular_fill",
}
CLOSED = dict(fill="填針", contour="輪廓", circular="圓形", ripple="波紋")
LINES = ("run", "bean", "zigzag")
SHORT = 1  # mm；線比這更短就不能換成平包針
KINDS = {
    "run": "平針",
    "bean": "三次繡",
    "satin": "平包針",
    "fill": "填針",
    "manual": "手動針點",
    "zigzag": "Zigzag",
    "contour": "輪廓填針",
    "circular": "圓形填針",
    "ripple": "Ripple",
}
# Keep the established KINDS labels for the Wilcom exchange package.
DISPLAY_KINDS = dict(KINDS, zigzag="鋸齒", ripple="波紋")
# label, default, low, high, supported kinds, Ink/Stitch attribute
FIELDS = {
    "clockwise": ("順時針", True, None, None, ("contour",), "clockwise"),
    "lines": ("波紋線數", 8, 2, 100, ("ripple",), "line_count"),
    "width": ("寬度 mm", 2, 0.3, 8, ("zigzag",), None),
    "peak": ("峰距 mm", 1.6, 0.2, 8, ("zigzag",), "zigzag_spacing_mm"),
    "tie_in": ("起針鎖針", True, None, None, ("zigzag",), None),
    "tie_out": ("退針鎖針", True, None, None, ("zigzag",), None),
    "lock": ("首尾鎖針", False, None, None, ("manual",), None),
    "step": (
        "針距 mm",
        2.5,
        0.2,
        8,
        ("run", "bean", "circular", "ripple"),
        "running_stitch_length_mm",
    ),
    "max": ("最大針長 mm", 3, 0.5, 8, ("fill", "contour"), "max_stitch_length_mm"),
    "pitch": ("填針行距 mm", 0.45, 0.2, 5, tuple(FILL_METHODS), "row_spacing_mm"),
    "angle": ("方向 °", 0, -180, 180, ("fill",), "angle"),
    "base": ("填針底針", True, None, None, tuple(FILL_METHODS), "fill_underlay"),
    "spacing": ("包針間距 mm", 0.4, 0.2, 3, ("satin",), "zigzag_spacing_mm"),
    "center": ("中心底針", False, None, None, ("satin",), "center_walk_underlay"),
    "edge_base": ("沿邊底針", False, None, None, ("satin",), "contour_underlay"),
    "zig_base": ("鋸齒底針", False, None, None, ("satin",), "zigzag_underlay"),
    "split_mm": ("長針分割 mm（0 關閉）", 0, 0, 10, ("satin",), "max_stitch_length_mm"),
    "pull_mm": ("每側收縮補償設定 mm", 0, 0, 10, ("satin", "fill"), "pull_compensation_mm"),
}

OPTIONAL_FIELDS = ("edge_base", "zig_base", "split_mm", "pull_mm")


def defaults(kind):
    return {k: v[1] for k, v in FIELDS.items() if kind in v[4]}


def blank():
    return dict(version=2, units="mm", reference="", objects=[])


def check_params(k, params):
    expected = defaults(k).keys()
    optional = set(OPTIONAL_FIELDS)
    if not isinstance(params, dict) or not expected - optional <= params.keys() <= expected:
        raise ValueError("欄位與針法不符")
    for name, v in params.items():
        label, default, lo, hi, *_ = FIELDS[name]
        if lo is None:
            if type(v) != bool:
                raise ValueError(label)
        elif type(v) not in (int, float) or not lo <= v <= hi:
            raise ValueError(f"{label} 需介於 {lo} 和 {hi}")
        elif name == "split_mm" and 0 < v < 0.5:
            raise ValueError(f"{label} 請填 0 或 0.5–10")
        elif name == "lines" and int(v) != v:
            raise ValueError("波紋線數請填整數")


def validate(doc):
    if (
        doc["version"] not in (2, 3)
        or doc["units"] != "mm"
        or not isinstance(doc["reference"], str)
        or not isinstance(doc["objects"], list)
    ):
        raise ValueError("需要 Studio v2 或 v3 mm 專案")
    if doc["version"] != project_version(doc["objects"]):
        raise ValueError("多洞專案需用 v3，無洞或單洞請用 v2")
    for o in doc["objects"]:
        machine.validate_commands(o)
        k, p = o["kind"], o["points"]
        if k not in KINDS or not re.fullmatch("#[0-9a-fA-F]{6}", o["color"]):
            raise ValueError("需有效針法與 #RRGGBB")
        if len(p) < (3 if k in CLOSED else 2) or (
            k == "satin" and (len(p) < 4 or len(p) % 2)
        ):
            raise ValueError(
                "平包針每軌需相同點數且至少兩點，填針至少三點，其餘至少兩點"
            )
        if not all(0 <= x <= 50 and 0 <= y <= 50 for x, y in p) or any(
            a == b for a, b in zip(p, p[1:])
        ):
            raise ValueError("座標超界或相鄰點重合")
        if k in CLOSED:
            if not simple(p[:-1] if p[0] == p[-1] else p):
                raise ValueError("封閉輪廓不可自交、重複節點或退化")
            if k == "ripple" and holes(o):
                raise ValueError("波紋 使用單條封閉線，無法保留孔洞。請改用填針。")
            for method, settings in o.get("saved_params", {}).items():
                if method not in CLOSED or method == k:
                    raise ValueError("填法歷史不符")
                check_params(method, settings)
        elif k == "satin" or k in LINES:
            for method, settings in o.get("saved_params", {}).items():
                if method not in (*LINES, "satin") or method == k:
                    raise ValueError("針法歷史不符")
                if method == "satin":  # 平包針多記一個寬度，換回來時沿用
                    settings = dict(settings)
                    band = settings.pop("width", None)
                    if type(band) not in (int, float) or not centerline.LOW <= band <= centerline.HIGH:
                        raise ValueError("針法歷史不符")
                check_params(method, settings)
        validate_thread(o.get("thread", {}))
        if k == "manual" and o.get("smooth"):
            raise ValueError("手動針點不能平滑")
        if "centerline" in o:
            if k != "satin":
                raise ValueError("只有平包針能有中心線")
            centerline.check(o["centerline"])
        check_params(k, o["params"])
        if k == "fill" and o["params"].get("pull_mm") and (o.get("hole") or o.get("holes")):
            raise ValueError("收縮補償會使填針侵入孔洞，請將補償設為 0")
        check_geometry(o)
        check_rungs(o)
    # Keep UI defaults out of legacy projects. Validate first so false-like
    # invalid values cannot silently disappear. Never mutate an undo snapshot.
    objects = None
    for i, obj in enumerate(doc["objects"]):
        if obj["kind"] not in ("satin", "fill"):
            continue
        params = obj["params"]
        if "centerline" in obj and not centerline.matches(obj):
            # 兩側被動過，中心線已經不準，變回一般平包針
            if objects is None:
                objects = list(doc["objects"])
            obj = objects[i] = {key: v for key, v in obj.items() if key != "centerline"}
        if any(key in params and not params[key] for key in OPTIONAL_FIELDS):
            if objects is None:
                objects = list(doc["objects"])
            objects[i] = {**obj, "params": {
                key: value for key, value in params.items()
                if key not in OPTIONAL_FIELDS or value
            }}
    return doc if objects is None else {**doc, "objects": objects}


def swap_line(obj, target, width=None, params=None):
    """平針、三次繡、鋸齒、平包針互換；線的點、曲線、顏色、線材、剪線都不動。

    共有的設定沿用最近一次的值，其他的換回來時恢復，第一次用預設。
    平包針的方向線、起收針節點、固定針數只屬於那一條色帶，換成線就移除。
    """
    previous = obj["kind"]
    settings = obj["params"]
    if previous == "satin":
        if "centerline" not in obj:
            raise ValueError("這件平包針沒有中心線（不是用中心線畫的，或兩側改過），不能換成線")
        center = obj.pop("centerline")
        settings = dict(settings, width=center["width"])
        obj["points"] = center["points"]
        for key in ("rungs", "cycles"):
            obj.pop(key, None)
        if "commands" in obj:
            obj["commands"] = {k: v for k, v in obj["commands"].items() if k == "trim"}
            if not obj["commands"]:
                del obj["commands"]
    # 存的順序就是用過的先後，後面的蓋掉前面的。寬度各針法意思不同，只認自己的
    saved = obj.setdefault("saved_params", {})
    saved.pop(previous, None)
    saved[previous] = settings
    fresh = defaults(target)
    for method, old in saved.items():
        fresh.update({k: v for k, v in old.items() if k in fresh and (k != "width" or method == target)})
    remembered = saved.pop(target, {})
    fresh.update(params or {})
    obj["params"], obj["kind"] = fresh, target
    if target != "satin":
        return
    if width is None:
        width = remembered.get("width")
    if width is None:
        raise ValueError("請先設定平包針寬度")
    smooth = obj.get("smooth", False)
    line = obj["points"]
    dense = centerline.dense(line, smooth)[0]
    length = sum(math.dist(a, b) for a, b in zip(dense, dense[1:]))
    if length < SHORT:
        raise ValueError(f"這條線只有 {length:.2f} mm，太短，至少要 {SHORT} mm 才能換成平包針")
    obj["centerline"] = dict(points=line, width=width, left=0.5)
    centerline.check(obj["centerline"])
    try:
        obj["points"] = centerline.rails(obj)
    except ValueError as exc:
        raise ValueError(str(exc).replace("請退回重點", "請先刪掉其中一點")) from None


def edit_hole(obj, points, add=False, hole=0):
    """回傳改完後的每個洞。洞從 1 數起，和 nodes.py 一樣。

    add=True 多加一個；hole=k 換掉第 k 個，points=[] 就是刪掉它；都沒給就取代唯一的洞。
    """
    rings = holes(obj)
    if points and len(points) < 3:
        raise ValueError("洞至少要點 3 點")
    if any(not 0 <= v <= 50 for p in points for v in p):
        raise ValueError("洞超出畫布，請畫在填針外框內")
    if add:
        if hole or not points:
            raise ValueError("新增洞要給形狀，不用指定第幾個")
        if obj["kind"] not in FILL_METHODS:
            raise ValueError("只有填針、輪廓、圓形可以挖洞")
        return rings + [points]
    if hole:
        nodes.which(obj, hole)  # 沒有這個洞就說明
        return rings[:hole-1] + ([points] if points else []) + rings[hole:]
    if len(rings) > 1:
        raise ValueError("請指定要修改的洞，不能一次取代所有洞")
    return [points] if points else []


def execute(doc, op, **args):
    d = deepcopy(doc)
    a = d["objects"]
    i = args.get("index", 0)
    if op == "reference":
        d["reference"] = args["path"]
    elif op == "add":
        k = args["kind"]
        center = args.get("centerline")
        a.append(
            dict(
                kind=k,
                color=args["color"],
                points=args.get("points", []),
                params={**defaults(k), **args.get("params", {})},
            )
        )
        if args.get("thread"):
            a[-1]["thread"] = dict(args["thread"])
        if center:
            center = dict(deepcopy(center), left=center.get("left", 0.5))
            centerline.check(center)
            a[-1].update(centerline=center, smooth=bool(args.get("smooth")) and len(center["points"]) > 2)
            a[-1]["points"] = centerline.rails(a[-1])
    elif op == "method":
        obj = a[i]
        previous = obj["kind"]
        target = args["kind"]
        lines = (*LINES, "satin")
        if previous in lines and target in lines:
            if previous != target:
                swap_line(obj, target, args.get("width"), args.get("params"))
        elif previous not in CLOSED or target not in CLOSED:
            raise ValueError("線只能換成平針、三次繡、鋸齒或平包針；面只能換成填針、輪廓、圓形或波紋")
        elif previous != target:
            saved = obj.setdefault("saved_params", {})
            saved[previous] = obj["params"]
            initial = defaults(target)
            initial.update(
                {key: value for key, value in obj["params"].items() if key in initial}
            )
            obj["params"] = saved.pop(target, initial)
            obj["kind"] = target
    elif op == "set":
        if "thread" in args:
            validate_thread(args["thread"])
            thread = {**a[i].get("thread", {}), **args["thread"]}
            thread = {k: v for k, v in thread.items() if v}
            if thread:
                a[i]["thread"] = thread
            else:
                a[i].pop("thread", None)
        a[i]["color"] = args.get("color", a[i]["color"])
        a[i]["params"].update(args.get("params", {}))
        if "width" in args:
            if "centerline" not in a[i]:
                raise ValueError("只有用中心線畫的平包針能一次改寬度")
            centerline.resize(a[i], args["width"])
        if "cycles" in args:
            if args["cycles"] is None:
                a[i].pop("cycles", None)
            else:
                a[i]["cycles"] = args["cycles"]
    elif op == "commands":
        if args["settings"]:
            a[i]["commands"] = deepcopy(args["settings"])
        else:
            a[i].pop("commands", None)
    elif op == "reverse":
        if a[i]["kind"] not in ("run", "bean"):
            raise ValueError("限平針、三次繡")
        a[i]["points"].reverse()
    elif op == "rungs":
        if args["lines"]:
            a[i]["rungs"] = deepcopy(args["lines"])
        else:
            a[i].pop("rungs", None)
    elif op == "smooth":
        if "centerline" in a[i]:
            centerline.reshape(a[i], args["enabled"])
        else:
            a[i]["smooth"] = args["enabled"]
    elif op in ("hole", "holes"):
        rings = args["holes"] if op == "holes" else edit_hole(a[i], **{
            k: v for k, v in args.items() if k in ("points", "add", "hole")})
        a[i].pop("hole", None)
        a[i].pop("holes", None)
        a[i].update(hole_fields(deepcopy(rings)))
    elif op == "node":
        nodes.which(a[i], args.get("hole", 0))[args["node"]] = args["point"]
    elif op == "insert":
        nodes.insert(a[i], args["pos"], args.get("hole", False))
    elif op == "remove":
        nodes.remove(a[i], args["node"], args.get("hole", False))
    elif op == "outline":
        a[i+1:i+1] = outline.build(a[i], args["kind"], args["step"], args["color"], args.get("hole", False))
    elif op == "delete":
        a.pop(i)
    elif op == "order":
        if not 0 <= args["to"] < len(a):
            raise ValueError("已在邊界")
        a.insert(args["to"], a.pop(i))
    else:
        raise ValueError(op)
    d["version"] = project_version(a)
    return validate(d)


def svg(doc, origin=False):
    """origin=True 只供預覽對位，匯出一律用預設值。"""
    validate(doc)
    if not doc["objects"]:
        raise ValueError("請先建立物件")
    root = ET.Element(
        "svg",
        {
            "xmlns": "http://www.w3.org/2000/svg",
            "xmlns:inkstitch": "http://inkstitch.org/namespace",
            "width": "50mm",
            "height": "50mm",
            "viewBox": "0 0 50 50",
        },
    )
    ET.SubElement(
        ET.SubElement(root, "metadata"), "inkstitch:inkstitch_svg_version"
    ).text = "4"
    if origin or any(holes(o) for o in doc["objects"]):
        root.set("xmlns:xlink", "http://www.w3.org/1999/xlink")
        ET.SubElement(ET.SubElement(root, "defs"), "symbol", id="inkstitch_origin")
        ET.SubElement(
            root,
            "use",
            {
                "xlink:href": "#inkstitch_origin",
                "x": "25",
                "y": "25",
                "id": "studio-origin",
            },
        )
    for i, o in enumerate(doc["objects"]):
        k, c, p = o["kind"], o["color"], o["points"]

        smooth = o.get("smooth", False)
        if k in CLOSED and p[-1] == p[0]:
            p = p[:-1]
        path = make_path(p, smooth)
        style = f"fill:none;stroke:{c};stroke-width:0.25"
        attr = {}
        if k in FILL_METHODS:
            style = f"fill:{c};stroke:none"
            attr["fill_method"] = FILL_METHODS[k]
            path += " Z"
            for h in holes(o):
                if area2(h) * area2(p) > 0:
                    h = h[::-1]
                path += " " + make_path(h) + " Z"
            if holes(o):
                style += ";fill-rule:evenodd"
        elif k == "satin":
            attr["satin_column"] = "true"
            n = len(p) // 2
            path = make_path(p[:n], smooth) + " " + make_path(p[n:], smooth)
            for line in o.get("rungs", []):
                path += " " + make_path(line)
        else:
            style += ";stroke-dasharray:1,1"
            attr["stroke_method"] = "running_stitch"
            if k == "bean":
                attr["bean_stitch_repeats"] = "1"
        params = o["params"]
        if k == "ripple":
            path += " Z"
            attr["stroke_method"] = "ripple_stitch"
        if k == "manual":
            attr["stroke_method"] = "manual_stitch"
            attr["force_lock_stitches"] = str(params["lock"]).lower()
            attr["ties"] = "0" if params["lock"] else "3"
        if k == "zigzag":
            attr["stroke_method"] = "zigzag_stitch"
            attr["ties"] = str(
                (0 if params["tie_in"] else 2) + (0 if params["tie_out"] else 1)
            )
            style = f"fill:none;stroke:{c};stroke-width:{params['width']}"
        for n, v in params.items():
            if n in OPTIONAL_FIELDS and not v:
                continue
            if n == "split_mm" and params.get("zig_base"):
                attr["zigzag_underlay_max_stitch_length_mm"] = str(v)
            if n == "lines":
                v = int(v)
            if n == "spacing":
                v = spacing_mm(o)
            if FIELDS[n][-1]:
                attr[FIELDS[n][-1]] = str(v).lower()
        ET.SubElement(
            root,
            "path",
            {"inkstitch:" + n: v for n, v in attr.items()},
            id=f"piece{i}",
            style=style,
            d=path,
        )
    machine.attach(root, doc["objects"])
    return ET.tostring(root, encoding="utf-8")


def windows_inkstitch(project):
    configured = os.environ.get("INKSTITCH_CLI")
    if configured:
        found = shutil.which(configured)
        if found:
            return found
    for entry in os.get_exec_path():
        if entry:
            candidate = Path(entry.strip('"')) / "inkstitch.exe"
            if candidate.is_file():
                return str(candidate.resolve())
    relative = Path("extensions/inkstitch/bin/inkstitch.exe")
    appdata = os.environ.get("APPDATA")
    if appdata:
        candidate = Path(appdata) / "inkscape" / relative
        if candidate.is_file():
            return str(candidate)
    for directory in (project, *project.parents):
        profile = directory / "tools/inkscape-profile"
        candidate = profile / relative
        if candidate.is_file():
            os.environ.setdefault("INKSCAPE_PROFILE_DIR", str(profile))
            return str(candidate)
    raise FileNotFoundError("找不到 Ink/Stitch，請確認已安裝或指定 inkstitch.exe 的位置。")


def find_cli():
    if os.name == "nt":
        return windows_inkstitch(Path(__file__).resolve().parent)
    return os.environ.get("INKSTITCH_CLI") or "inkstitch"


def needles(path):
    import pyembroidery as pe

    return [(x / 10, y / 10) for x, y, cmd in pe.read_dst(str(path)).stitches if cmd == pe.STITCH]


def render_preview(doc, folder, cli=None):
    """回傳 (parts, 中心)。DST 零點在畫布上的位置取自實際針路，匯出檔不變。

    沒有孔的設計，Ink/Stitch 會先置中再寫 DST，檔案裡查不到移了多少。
    因此同時另算一份原點固定在 (25, 25) 的對照，兩份落針相減就是中心。
    """
    cli = cli or find_cli()
    if any(holes(o) for o in doc["objects"]):
        return render(doc, folder, cli), (25, 25)

    def fixed():
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "design.svg"
            source.write_bytes(svg(doc, origin=True))
            export(source, Path(tmp) / "out", cli)
            return needles(Path(tmp) / "out/design.dst")

    with ThreadPoolExecutor(1) as pool:
        job = pool.submit(fixed)
        parts = render(doc, folder, cli)
        try:
            there = job.result()
        except Exception:
            return parts, None  # 對照只管畫面位置，失敗也不能擋匯出
    here = [p for _, line in parts for p in line]
    if len(here) != len(there):
        return parts, None
    return parts, tuple(
        25 + sum(b[k] - a[k] for a, b in zip(here, there)) / len(here) for k in (0, 1)
    )


def render(doc, folder, cli=None):
    import pyembroidery as pe

    cli = cli or find_cli()
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "design.svg"
        source.write_bytes(svg(doc))
        export(source, folder, cli)
    write_sheet(doc, folder)
    from hole_detour import finish

    (folder / "audit.json").write_text(
        json.dumps(finish(doc, folder), indent=2), encoding="utf8"
    )
    dst = pe.read_dst(str(folder / "design.dst"))
    colors = re.findall(
        r"#[0-9a-fA-F]{6}", (folder / "threads.txt").read_text(encoding="utf8")
    )
    # 第幾次落針是長針的後半；預覽要接著上一針畫，不能斷開
    raw = (folder / "design.dst").read_bytes()
    long = long_stitches(raw)
    joined = [n in long for n, kind, _, _ in records(raw) if kind == "stitch"]
    parts = []
    index = count = 0
    segment = None
    for x, y, cmd in dst.stitches:
        if cmd == pe.STITCH:
            if segment is None and joined[count]:
                segment = parts[-1][1]
            count += 1
            if segment is None:
                segment = []
                parts.append((colors[index], segment))
            segment.append((x / 10, y / 10))
        else:
            segment = None
            if cmd == pe.COLOR_CHANGE:
                index += 1
    if not parts:
        raise ValueError("DST 無落針")
    return parts


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--commands", type=Path)
    parser.add_argument("--cli")
    opt = parser.parse_args()
    doc = validate(json.loads(opt.project.read_text(encoding="utf8")))
    if opt.commands:
        for cmd in json.loads(opt.commands.read_text(encoding="utf8")):
            doc = execute(doc, **cmd)
    parts = render(doc, opt.folder, opt.cli)
    (opt.folder / "project.json").write_text(json.dumps(doc, indent=2), encoding="utf8")
    print(sum(len(p) for _, p in parts), "stitches")
