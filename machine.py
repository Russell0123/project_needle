"""Object command references use zero-based indices into the object's points.

填針是外圈節點；平包針依 points 順序，前半第一側、後半第二側。"""

from xml.etree import ElementTree as ET


PINNABLE = ("fill", "satin")


def node_name(obj, i):
    """給人看的節點名稱，從 1 起算。"""
    n = len(obj["points"]) // 2
    if obj["kind"] == "satin":
        return f"第{'二' if i >= n else '一'}側 {i % n + 1:02}"
    return f"{i + 1:02}"


def screen_name(obj, i):
    """畫面上用的名稱，和畫圖時的左右一致。打樣包仍用 node_name，舊專案的匯出才不會變。"""
    if obj["kind"] == "satin":
        n = len(obj["points"]) // 2
        return f"{'右' if i >= n else '左'} {i % n + 1}"
    return node_name(obj, i)


def validate_commands(obj):
    c = obj.get("commands", {})
    if (
        not isinstance(c, dict)
        or c.keys() - {"start", "end", "trim"}
        or type(c.get("trim", False)) != bool
    ):
        raise ValueError("不支援的機台命令")
    for key in ("start", "end"):
        if key in c and (
            obj["kind"] not in PINNABLE
            or type(c[key]) != int
            or not 0 <= c[key] < len(obj["points"])
        ):
            raise ValueError("起終點限填針外圈或平包針兩側節點，切換針法前請清除定位")


def attach(root, objects):
    symbols = set()
    for i, obj in enumerate(objects):
        c = obj.get("commands", {})
        for key, name in [
            ("start", "starting_point"),
            ("end", "ending_point"),
            ("trim", "trim"),
        ]:
            if key not in c or (key == "trim" and not c[key]):
                continue
            root.set("xmlns:xlink", "http://www.w3.org/1999/xlink")
            root.set("xmlns:inkscape", "http://www.inkscape.org/namespaces/inkscape")
            symbol = "inkstitch_" + name
            if symbol not in symbols:
                defs = root.find("defs")
                if defs is None:
                    defs = ET.SubElement(root, "defs")
                ET.SubElement(defs, "symbol", id=symbol)
                symbols.add(symbol)
            uid = f"cmd-{key}-{i}"
            x, y = obj["points"][-1 if key == "trim" else c[key]]
            group = ET.SubElement(root, "g", id="group-" + uid)
            ET.SubElement(
                group, "use", {"xlink:href": "#" + symbol}, id=uid, x=str(x), y=str(y)
            )
            ET.SubElement(
                group,
                "path",
                {
                    "inkscape:connection-start": "#" + uid,
                    "inkscape:connection-end": f"#piece{i}",
                },
                id="link-" + uid,
                d=f"M {x},{y} l 0.1,0",
                style="fill:none;stroke:none",
            )
