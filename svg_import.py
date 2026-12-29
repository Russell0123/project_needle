"""Strict, local SVG subset. Never resolve stylesheets or external references."""

import math, re
from xml.etree import ElementTree as ET
from studio_geometry import hole_fields, project_version, area2
from studio_core import blank, defaults, validate

SVG = "{http://www.w3.org/2000/svg}"
INK = "{http://www.inkscape.org/namespaces/inkscape}"
NUM = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)"
PAINT = {"fill", "stroke", "stroke-width", "fill-rule"}
FIELDS = {
    "path": {"d"},
    "rect": {"x", "y", "width", "height"},
    "line": {"x1", "y1", "x2", "y2"},
    "polygon": {"points"},
    "polyline": {"points"},
    "g": {INK + "label", INK + "groupmode"},
    "svg": {"width", "height", "viewBox", "version"},
}


def require(test, reason):
    if not test:
        raise ValueError(reason)


def number(text):
    require(re.fullmatch(NUM, text) and len(text) <= 24, "只接受十進位座標")
    v = float(text)
    require(abs(v) <= 1e6, "數值超界")
    return v


def length(text):
    require(text.endswith("mm"), "根元素寬高須以 mm 表示")
    v = number(text[:-2])
    require(0 < v <= 50, "頁面須在 50 × 50 mm 內")
    return v


def numbers(text):
    return [number(x) for x in re.split(r"\s*,\s*|\s+", text.strip())]


def flatten(curve, put, depth=0):
    # Convex hull of the control polygon bounds deviation from the finite chord.
    a, b = curve[0], curve[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]

    def distance(p):
        t = max(
            0,
            min(
                1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)
            ),
        )
        return math.dist(p, (a[0] + dx * t, a[1] + dy * t))

    if all(distance(p) <= 0.08 for p in curve[1:-1]):
        put(b)
        return
    require(depth < 12, "曲線過於複雜")
    left, right = [], []
    while curve:
        left.append(curve[0])
        right.append(curve[-1])
        curve = [[(a + b) / 2 for a, b in zip(p, q)] for p, q in zip(curve, curve[1:])]
    flatten(left, put, depth + 1)
    flatten(right[::-1], put, depth + 1)


def shape(tag, attr, point):
    pts = []

    def put(p):
        require(len(pts) < 512, "單一物件超過 512 節點")
        pts.append(p)

    closed = tag in ("polygon", "rect")
    get = lambda k: number(attr.get(k, "0"))
    if tag == "rect":
        x, y, w, h = map(get, ("x", "y", "width", "height"))
        require(w > 0 and h > 0, "矩形寬高須為正")
        pts = [point(x, y), point(x + w, y), point(x + w, y + h), point(x, y + h)]
    elif tag == "line":
        pts = [point(get("x1"), get("y1")), point(get("x2"), get("y2"))]
    elif tag in ("polygon", "polyline"):
        v = numbers(attr.get("points", ""))
        require(len(v) % 2 == 0, "節點缺少座標")
        for i in range(0, len(v), 2):
            put(point(*v[i : i + 2]))
    else:
        d = attr.get("d", "").strip()
        require(d.startswith("M"), "路徑須從絕對 M 開始")
        if d.endswith(("z", "Z")):
            closed = True
            d = d[:-1].rstrip()
        require(
            not re.search(r"[^MLHVCQ0-9+.,\s-]", d),
            "路徑只支援絕對 M L H V C Q 及末尾 Z",
        )
        parts = re.split("([MLHVCQ])", d)
        for i in range(1, len(parts), 2):
            cmd = parts[i]
            require(cmd != "M" or i == 1, "不支援多子路徑或孔洞")
            v = numbers(parts[i + 1])
            size = dict(M=2, L=2, H=1, V=1, Q=4, C=6)[cmd]
            require(len(v) % size == 0, "路徑參數數量不符")
            for j in range(0, len(v), size):
                if cmd == "H":
                    x = v[j]
                    put(point(x, y))
                elif cmd == "V":
                    y = v[j]
                    put(point(x, y))
                else:
                    nodes = [point(*v[k : k + 2]) for k in range(j, j + size, 2)]
                    x, y = v[j + size - 2 : j + size]
                    if size == 2:
                        put(nodes[0])
                    else:
                        flatten([pts[-1], *nodes], put)
    return [[round(x, 6), round(y, 6)] for x, y in pts], closed


def parse(raw):
    require(len(raw) <= 512 * 1024, "SVG 超過 512 KiB")
    text = raw.decode("utf-8-sig")
    require(
        "\0" not in text
        and not re.search(r"<!(?!--)", text)
        and "<?" not in re.sub(r"^<\?xml\s[^?]*\?>", "", text),
        "不接受 DTD、實體宣告或處理指令",
    )
    root = ET.fromstring(text)
    require(root.tag == SVG + "svg", "需要 SVG 命名空間")
    w, h = [length(root.get(k, "")) for k in ("width", "height")]
    box = numbers(root.get("viewBox", ""))
    require(len(box) == 4, "viewBox 須有四個數字")
    x0, y0, vw, vh = box
    require(
        vw > 0 and vh > 0 and math.isclose(w / vw, h / vh), "viewBox 與實體寬高比例不符"
    )

    def point(x, y):
        a, b = (x - x0) * w / vw, (y - y0) * h / vh
        require(0 <= a <= w and 0 <= b <= h, "節點或控制點超出頁面")
        return [a, b]

    doc = blank()
    total = 0

    def visit(node, style, layer, depth):
        nonlocal total
        require(depth < 12, "群組過深")
        tag = node.tag.removeprefix(SVG)
        require(
            node.tag.startswith(SVG)
            and tag in FIELDS
            and (tag != "svg" or node is root),
            "不支援元素 " + tag,
        )
        for name in ("id", INK + "label"):
            require(
                len(node.get(name, "")) <= 128
                and (not node.get(name) or node.get(name).isprintable()),
                "圖層名稱或 id 過長或含控制字元",
            )
        extra = node.attrib.keys() - FIELDS[tag] - PAINT - {"id", "style"}
        require(not extra, "不支援屬性 " + ", ".join(sorted(extra)))
        require(
            not (node.text or "").strip() and not (node.tail or "").strip(),
            "不支援文字",
        )
        style = {
            **style,
            **{k: v.strip() for k, v in node.attrib.items() if k in PAINT},
        }
        for declaration in node.get("style", "").split(";"):
            if not declaration.strip():
                continue
            key, _, value = declaration.partition(":")
            key = key.strip()
            require(key in PAINT and value.strip(), "不支援行內樣式 " + key)
            style[key] = value.strip()
        if tag in ("g", "svg"):
            name = node.get(INK + "label") or node.get("id") if tag == "g" else None
            for child in node:
                visit(child, style, layer + ([name] if name else []), depth + 1)
            return
        require(not len(node), "圖形不可有子元素")
        fill, stroke = style["fill"], style["stroke"]
        require(
            (fill == "none") != (stroke == "none"),
            '請選單一實色填滿或單一描邊，線條請設 fill="none"',
        )
        require(number(style.get("stroke-width", "1")) > 0, "線寬須為正")
        color = stroke if fill == "none" else fill
        require(
            re.fullmatch("#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?", color),
            "只支援 #RGB 或 #RRGGBB 實色",
        )
        if len(color) == 4:
            color = "#" + "".join(c * 2 for c in color[1:])
        kind = "run" if fill == "none" else "fill"
        fill_rule = style.get("fill-rule", "nonzero")
        require(fill_rule in ("nonzero", "evenodd"), "不支援填色規則")
        inner = []
        d = node.get("d", "")
        if tag == "path" and len(re.findall(r"[Mm]", d)) > 1:
            require(
                kind == "fill" and fill_rule == "evenodd",
                "多子路徑只接受 evenodd 實色填針",
            )
            rings = re.findall(r"M[^MmZz]*[Zz]", d)
            require(
                len(rings) >= 2 and re.sub(r"M[^MmZz]*[Zz]", "", d).strip() == "",
                "只接受各自封閉的外框與孔洞",
            )
            require(
                not re.search(r"[CQ]", "".join(rings)),
                "孔洞匯入目前僅接受折線",
            )
            require(len(rings) <= 21, "每件最多 20 個洞")
            for data in rings:
                loop, closed = shape(tag, {"d": data}, point)
                if loop[-1] == loop[0]:
                    loop.pop()
                require(len(loop) >= 3, "每圈至少要有三個節點")
                inner.append(loop)
            pts = max(inner, key=lambda loop: abs(area2(loop)))
            inner.remove(pts)
        else:
            pts, closed = shape(tag, node.attrib, point)
        if kind == "fill":
            require(closed, "實色區請用 Z 或封閉多邊形")
            if pts[-1] == pts[0]:
                pts.pop()
        elif closed and pts[-1] != pts[0]:
            pts.append(pts[0][:])
        total += len(pts) + sum(map(len, inner))
        require(total <= 2048 and len(doc["objects"]) < 64, "匯入上限 64 件、2048 節點")
        doc["objects"].append(
            dict(
                kind=kind,
                points=pts,
                color=color.upper(),
                params=defaults(kind),
                svg_layer=" / ".join(layer),
                svg_id=node.get("id", ""),
                **hole_fields(inner),
            )
        )

    visit(root, dict(fill="#000000", stroke="none"), [], 0)
    require(total, "沒有可匯入物件")
    doc["version"] = project_version(doc["objects"])
    return validate(doc), w, h
