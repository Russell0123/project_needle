"""Hole numbers start at 1, matching nodes.split. Coordinates are in mm."""
from copy import deepcopy

from studio_geometry import edges, edge_distance, holes, hole_fields, inside


def index(obj, number):
    if type(number) not in (int, bool) or not 1 <= number <= len(holes(obj)):
        raise ValueError("請選取現有的洞")
    return number - 1


def pick(obj, point, tolerance):
    """Interior wins. Outside, choose the nearest edge within tolerance."""
    best = None
    for number, ring in enumerate(holes(obj), 1):
        if inside(point, ring):
            return number
        distance = min(edge_distance(point, a, b) for a, b in edges(ring))
        if distance <= tolerance and (best is None or distance < best[0]):
            best = distance, number
    return best[1] if best else None


def change(obj, op, args):
    """Edit only the private copy made by execute; it validates the result."""
    rings = list(holes(obj))
    if op == "add_hole":
        if len(rings) >= 20:
            raise ValueError("最多 20 個洞")
        rings.append(args["points"])
    elif op == "delete_hole":
        rings.pop(index(obj, args.get("hole")))
    elif op == "holes":
        rings = args["holes"]
    else:
        if len(rings) > 1:
            raise ValueError("請指定要修改的洞，不能一次取代所有洞")
        rings = [args["points"]] if args["points"] else []
    if any(len(r) < 3 for r in rings):
        raise ValueError("孔洞最少要留 3 點，才能圍成一圈")
    obj.pop("hole", None)
    obj.pop("holes", None)
    obj.update(hole_fields(deepcopy(rings)))
