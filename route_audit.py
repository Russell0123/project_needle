"""Project-space audit for Studio-generated files. Strict open polygon interior."""

from fractions import Fraction as F
from dst_audit import records, inspect_dst
from studio_geometry import edges, inside, intersects
from thread_plan import assignments


def interior(pt, ring):
    return not any(intersects(a, b, pt, pt) for a, b in edges(ring)) and inside(
        pt, ring
    )


def penetrates(a, b, ring):
    if a == b:
        return False
    if any(
        max(a[i], b[i]) <= min(p[i] for p in ring)
        or min(a[i], b[i]) >= max(p[i] for p in ring)
        for i in (0, 1)
    ):
        return False

    # Split at every boundary contact, including endpoints of collinear edges.
    def sub(x, y):
        return (x[0] - y[0], x[1] - y[1])

    def det(u, v):
        return u[0] * v[1] - u[1] * v[0]

    d = sub(b, a)
    axis = int(d[0] == 0)
    cuts = {F(0), F(1)}
    for u, v in edges(ring):
        e = sub(v, u)
        s = sub(u, a)
        den = det(d, e)
        if den:
            t = det(s, e) / den
            if 0 < t < 1 and 0 <= det(s, d) / den <= 1:
                cuts.add(t)
        elif not det(s, d):
            for q in (u, v):
                t = (q[axis] - a[axis]) / d[axis]
                if 0 < t < 1:
                    cuts.add(t)
    order = sorted(cuts)
    for l, h in zip(order, order[1:]):
        mid = tuple(a[i] + (l + h) * d[i] / 2 for i in (0, 1))
        if interior(mid, ring):
            return True
    return False


def audit(doc, folder):
    from studio_core import svg

    # Never infer hole alignment from the bounding box of a foreign DST.
    if (folder / "design.svg").read_bytes() != svg(doc):
        raise ValueError("設計或原點不符，請以本版重算")
    raw = (folder / "design.dst").read_bytes()
    info = inspect_dst(raw, (folder / "threads.txt").read_text(encoding="utf8"))
    if [x[0] for x in assignments(doc)] != [b["rgb"] for b in info["blocks"]]:
        raise ValueError("線表順序不符")
    groups = []
    for i, obj in enumerate(doc["objects"]):
        if not i or obj["color"].upper() != doc["objects"][i - 1]["color"].upper():
            groups.append([])
        groups[-1].append(i)
    info["fill_limits"] = []
    for group, block in zip(groups, info["blocks"]):
        for i in group:
            obj = doc["objects"][i]
            if obj["kind"] in ("fill", "contour"):
                limit = obj["params"]["max"]
                status = (
                    "shared"
                    if len(group) > 1
                    else ("over" if block["max_mm"] > limit else "within")
                )
                info["fill_limits"].append(
                    dict(
                        object=i + 1,
                        requested_mm=limit,
                        block_max_mm=block["max_mm"],
                        status=status,
                    )
                )
    info["holes"] = []
    keys = ("interior_points", "stitch_segments", "jump_segments")
    events = list(records(raw)) if any(o.get("hole") for o in doc["objects"]) else []
    for i, obj in enumerate(doc["objects"]):
        if not obj.get("hole"):
            continue
        ring = [tuple(F(str(round(v, 6))) * 10 - 250 for v in pt) for pt in obj["hole"]]
        hits = {k: [] for k in keys}
        details = {k: [] for k in keys}
        color_block = 1
        for n, k, a, b in events:
            if k == "change":
                color_block += 1
                continue
            point_hit = k == "stitch" and interior(b, ring)
            segment_hit = penetrates(a, b, ring)
            if not (point_hit or segment_hit):
                continue
            d = dict(
                record=n, color_block=color_block,
                rgb=info["blocks"][color_block - 1]["rgb"],
                from_mm=[(v + 250) / 10 for v in a],
                to_mm=[(v + 250) / 10 for v in b],
            )
            if point_hit:
                hits["interior_points"].append(n)
                details["interior_points"].append(d)
            if segment_hit:
                hits[k + "_segments"].append(n)
                details[k + "_segments"].append(d)
        info["holes"].append(dict(object=i + 1, polygon_mm=obj["hole"], details=details, **hits))
    if info["holes"]:
        info["origin_mm"] = [25, 25]
        info["hole"] = {
            k: sorted({n for h in info["holes"] for n in h[k]}) for k in keys
        }
    info["hole_preflight"] = (
        "blocked" if any(h["stitch_segments"] or h["interior_points"] for h in info["holes"])
        else "review_jumps" if any(h["jump_segments"] for h in info["holes"])
        else "no_crossings_detected" if info["holes"] else "not_applicable"
    )
    requests = [
        dict(object=i + 1, **o["commands"])
        for i, o in enumerate(doc["objects"])
        if o.get("commands")
    ]
    if requests:
        info["requested_commands"] = requests
    return info


def summary(r):
    h = r["hole"]
    item = (
        f"孔內落針 {len(h['interior_points'])}、穿入針步 {len(h['stitch_segments'])}、涉孔跳針 {len(h['jump_segments'])}"
        if h
        else "未定義孔洞"
    )
    flags = [str(x["object"]) for x in r["fill_limits"] if x["status"] == "over"]
    shared = any(x["status"] == "shared" for x in r["fill_limits"])
    return (
        f"最長 {r['max_stitch_mm']:.3f} mm，跳針 {len(r['jumps'])}，{item}"
        + ("，超設定物件 " + ",".join(flags) if flags else "")
        + ("，合併色段無法分件" if shared else "")
    )
