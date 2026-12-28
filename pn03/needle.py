"""PN-03. Geometry in mm, machine coordinates in tenths of a mm."""

import argparse
import csv
import json
import math
import re
from pathlib import Path
from xml.etree import ElementTree as ET


def running(o, style):
    pts = o["points"]
    if len(pts) < 2:
        raise ValueError("need two points")
    style.update(fill="none", stroke=o["color"], **{"stroke-width": "0.25"})
    return pts, ET.Element(
        "polyline", style, points=" ".join(f"{x},{y}" for x, y in pts)
    )


def fill(o, style):
    x, y, r, b = o["box"]
    pitch = o["pitch"]
    if not (x < r and y < b and 0.1 <= pitch <= 5):
        raise ValueError("invalid rectangle or pitch")
    pts = []
    for i in range(math.floor((b - y) / pitch + 1e-9) + 1):
        pts.extend((u, y + i * pitch) for u in ((r, x) if i % 2 else (x, r)))
    return pts, ET.Element(
        "rect",
        style,
        x=str(x),
        y=str(y),
        width=str(r - x),
        height=str(b - y),
        fill=o["color"],
    )


STYLES = {"run": (running, {"points"}), "fill": (fill, {"box", "pitch"})}


def plan(data):
    if (
        data.keys() != {"units", "objects", "version"}
        or data["units"] != "mm"
        or data["version"] != 1
    ):
        raise ValueError("expected v1 mm")
    seen = set()
    blocks = []
    svg = ET.Element(
        "svg",
        xmlns="http://www.w3.org/2000/svg",
        width="50mm",
        height="50mm",
        viewBox="0 0 50 50",
    )
    for o in data["objects"]:
        key = o["id"]
        if key in seen or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]*", key):
            raise ValueError("invalid or duplicate id")
        seen.add(key)
        fn, fields = STYLES[o["kind"]]
        if o.keys() != fields | {"id", "kind", "step", "color"}:
            raise ValueError("unsupported fields or holes")
        if not re.fullmatch("#[0-9a-fA-F]{6}", o["color"]) or not 0.2 <= o["step"] <= 5:
            raise ValueError("invalid color or step")
        coords = o.get("box", []) or [v for p in o["points"] for v in p]
        if not all(0 <= v <= 50 for v in coords):
            raise ValueError("outside 50 mm")
        pts, node = fn(o, {"id": key})
        svg.append(node)
        path = []
        for x, y in pts:
            end = (round(x * 10) - 250, round(y * 10) - 250)
            if not path:
                path.append(end)
            else:
                path.extend(split(path[-1], end, 10 * o["step"]))
        if len(path) < 2:
            raise ValueError("collapsed geometry")
        blocks.append((key, o["color"], path))
    if not 1 <= len(blocks) <= 999:
        raise ValueError("invalid block count")
    return blocks, svg


def bounded_step(start, end, limit):
    """Subdivide an overlong, already-quantized step; keep valid endpoints."""
    if math.dist(start, end) <= limit:
        yield end
        return
    midpoint = tuple(round((a + b) / 2) for a, b in zip(start, end))
    if midpoint == start or midpoint == end:
        raise ValueError("step below coordinate resolution")
    yield from bounded_step(start, midpoint, limit)
    yield from bounded_step(midpoint, end, limit)


def split(start, end, limit):
    n = math.ceil(math.dist(start, end) / limit)
    previous = start
    for i in range(1, n + 1):
        point = tuple(round(a + (b - a) * i / n) for a, b in zip(start, end))
        yield from bounded_step(previous, point, limit)
        previous = point


def record(dx, dy, jump=False):
    # Balanced ternary, Tajima Y increases upward.
    out = bytearray([0, 0, 131 if jump else 3])
    for axis, value in enumerate((dx, -dy)):
        for byte, bit in [(0, 0), (1, 0), (0, 2), (1, 2), (2, 2)]:
            value, digit = divmod(value + 1, 3)
            if digit != 1:
                pos = bit + (digit == 0)
                out[byte] |= 1 << (7 - pos if axis else pos)
        if value:
            raise ValueError("DST overflow")
    return out


def dst(blocks):
    body = bytearray()
    pos = (0, 0)
    for i, (_, _, path) in enumerate(blocks):
        if i:
            body.extend(b"\x00\x00\xc3")
        for x, y in split(pos, path[0], 100):
            body.extend(record(x - pos[0], y - pos[1], True))
            pos = x, y
        for x, y in path:
            body.extend(record(x - pos[0], y - pos[1]))
            pos = x, y
    xs, ys = zip((0, 0), *(p for _, _, path in blocks for p in path))
    header = (
        f'LA:{"PN03":16}\rST:{len(body)//3:7}\rCO:{len(blocks)-1:3}\r'
        f"+X:{max(xs):5}\r-X:{-min(xs):5}\r+Y:{-min(ys):5}\r-Y:{max(ys):5}\r"
        f"AX:{'+' if pos[0]>=0 else '-'}{abs(pos[0]):5}\rAY:{'+' if pos[1]<=0 else '-'}{abs(pos[1]):5}\rMX:+    0\rMY:+    0\rPD:******\r"
    )
    return (
        header.encode().ljust(124, b" ") + b"\x1a" + b" " * 387 + body + b"\x00\x00\xf3"
    )


def export(data, folder):
    blocks, svg = plan(data)
    binary = dst(blocks)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "design.json").write_text(json.dumps(data, indent=2), encoding="utf8", newline="")
    (folder / "design.dst").write_bytes(binary)
    ET.ElementTree(svg).write(folder / "design.svg", encoding="utf-8")
    with (folder / "threads.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["order", "id", "rgb", "stitches"])
        for i, (key, color, path) in enumerate(blocks, 1):
            writer.writerow([i, key, color, len(path)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--edit", nargs=3, metavar=("ID", "FIELD", "JSON"))
    args = parser.parse_args()
    data = json.loads(args.source.read_text(encoding="utf8"))
    if args.edit:
        key, field, value = args.edit
        plan(data)
        obj = next((o for o in data["objects"] if o["id"] == key), None)
        if not obj or field not in obj or field in ("id", "kind"):
            parser.error("unknown object or non-editable field")
        obj[field] = json.loads(value)
    export(data, args.folder)
