"""PN-03 JSON to Ink/Stitch 3.3 SVG and official ZIP extension."""

import argparse
import io
import json
import os
import subprocess
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


def convert(source):
    data = json.loads(source.read_text(encoding="utf8"))
    if data["version"] != 1 or data["units"] != "mm":
        raise ValueError("expected PN-03 v1 mm")
    svg = ET.Element(
        "svg",
        {
            "xmlns": "http://www.w3.org/2000/svg",
            "xmlns:inkstitch": "http://inkstitch.org/namespace",
            "width": "50mm",
            "height": "50mm",
            "viewBox": "0 0 50 50",
        },
    )
    meta = ET.SubElement(svg, "metadata")
    ET.SubElement(meta, "inkstitch:inkstitch_svg_version").text = "4"
    for obj in data["objects"]:
        color = obj["color"]
        if (
            obj.keys() == {"id", "color", "kind", "points", "step"}
            and obj["kind"] == "run"
        ):
            d = "M " + " L ".join(f"{x},{y}" for x, y in obj["points"])
            attrs = {
                "style": f"fill:none;stroke:{color};stroke-width:0.25;stroke-dasharray:1,1",
                "inkstitch:stroke_method": "running_stitch",
                "inkstitch:running_stitch_length_mm": str(obj["step"]),
            }
        elif (
            obj.keys() == {"id", "color", "kind", "box", "pitch", "step"}
            and obj["kind"] == "fill"
        ):
            x, y, r, b = obj["box"]
            d = f"M {x},{y} H {r} V {b} H {x} Z"
            attrs = {
                "style": f"stroke:none;fill:{color}",
                "inkstitch:fill_method": "tatami_fill",
                "inkstitch:row_spacing_mm": str(obj["pitch"]),
                "inkstitch:max_stitch_length_mm": str(obj["step"]),
            }
        else:
            raise ValueError("unsupported PN-03 object")
        ET.SubElement(svg, "path", attrs, id=obj["id"], d=d)
    ET.indent(svg)
    return ET.tostring(svg, encoding="utf-8", xml_declaration=True)


def export(source, folder, cli):
    svg = source.read_bytes() if source.suffix.lower() == ".svg" else convert(source)
    folder.mkdir(parents=True, exist_ok=False)
    design = folder / "design.svg"
    design.write_bytes(svg)
    if not cli:
        return
    with tempfile.TemporaryDirectory() as home:
        result = subprocess.run(
            [
                cli,
                "--extension=zip",
                "--format-dst=True",
                "--format-threadlist=True",
                str(design.resolve()),
            ],
            env=dict(os.environ, HOME=home, XDG_CONFIG_HOME=home),
            stdout=subprocess.PIPE,
            check=True,
            timeout=90,
        )
    with zipfile.ZipFile(io.BytesIO(result.stdout)) as z:
        for suffix, name in [
            (".dst", "design.dst"),
            ("_threadlist.txt", "threads.txt"),
        ]:
            (item,) = [n for n in z.namelist() if n.lower().endswith(suffix)]
            (folder / name).write_bytes(z.read(item))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--cli", help="Ink/Stitch executable (omit for SVG only)")
    args = parser.parse_args()
    export(args.source, args.folder, args.cli)
