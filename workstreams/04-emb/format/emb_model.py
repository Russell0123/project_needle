"""Needle intermediate objects only. No EMB binary layout is implied."""
from copy import deepcopy
from pathlib import Path
import sys

ROOT = str(Path(__file__).resolve().parents[3])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from studio_core import CLOSED, validate
from studio_geometry import holes, hole_fields

SCHEMA = "needle.objects/1"
CORE = {"kind", "points", "params", "color", "hole", "holes"}


def geometry(kind):
    if kind in CLOSED:
        return "region"
    return {"satin": "rails", "manual": "stitches"}.get(kind, "line")


def from_studio(doc):
    """Copy Studio fields without rounding or normalizing optional defaults."""
    validate(doc)
    header = deepcopy(doc)
    objects = []
    for order, obj in enumerate(header.pop("objects"), 1):
        objects.append(dict(
            order=order, geometry=geometry(obj["kind"]), stitch=obj["kind"],
            points_mm=obj["points"], holes_mm=holes(obj), color=obj["color"],
            parameters=obj["params"], studio={k: v for k, v in obj.items() if k not in CORE},
            fields=list(obj), parameter_fields=list(obj["params"]),
        ))
    return dict(schema=SCHEMA, units=header.pop("units"), studio=header,
                fields=list(doc), objects=objects)


def ordered(data, fields):
    if len(fields) != len(data) or set(fields) != set(data):
        raise ValueError("原始欄位缺漏或重複")
    return {key: data[key] for key in fields}


def to_studio(model):
    """Reconstruct Studio data; reject inconsistent geometry and ordering."""
    data = deepcopy(model)
    try:
        if data["schema"] != SCHEMA or data["units"] != "mm":
            raise ValueError("不支援的中介格式或單位")
        objects = []
        for n, item in enumerate(data["objects"], 1):
            kind = item["stitch"]
            if item["order"] != n or item["geometry"] != geometry(kind):
                raise ValueError(f"第 {n} 件順序或幾何類型不符")
            obj = item["studio"]
            if CORE.intersection(obj):
                raise ValueError("附加資料不可覆寫物件欄位")
            obj.update(kind=kind, points=item["points_mm"], color=item["color"],
                       params=ordered(item["parameters"], item["parameter_fields"]))
            obj.update(hole_fields(item["holes_mm"]))
            if not item["holes_mm"] and "hole" in item["fields"]:
                obj["hole"] = []
            objects.append(ordered(obj, item["fields"]))
        doc = ordered(dict(data["studio"], units="mm", objects=objects), data["fields"])
        validate(doc)
        return doc
    except (KeyError, TypeError, IndexError) as exc:
        raise ValueError(f"中介欄位缺漏或格式錯誤：{exc}") from exc
