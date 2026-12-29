"""太短的針、平包針太長的針：只看匯出後的 DST，只提醒，不改針路，也不寫進 audit.json。

分三類：固定針（段首段尾來回的鎖針）、填針換行、其他。只有「其他」一有就提醒；
填針換行幾乎每件都有，占該件落針超過 FILL_SHARE 才提醒。統計依據見 PRODUCTION.md。
"""

import math
import tempfile
from difflib import SequenceMatcher
from pathlib import Path

from dst_audit import long_stitches, records
from studio_geometry import inside, rails_for, sample

LIMIT_MM = 0.3
LONG_MM = 10  # 平包針寬度的上限，和畫圖時擋下的標準一樣
FILL_SHARE = 0.1  # 既有範例最多 4.6%
FILLS = ("fill", "contour", "circular", "ripple")
OVERLAP = 20  # 同一種「分不出是哪件」的落針超過這麼多，才算整片疊在一起
SLACK = 0.15  # DST 只有 0.1 mm 一格，再留一點誤差


def is_lock(pts):
    """五個落點走過去再原路回來：a b c b a。"""
    return len(pts) == 5 and pts[1] != pts[2] and math.dist(pts[0], pts[4]) <= 1 and math.dist(pts[1], pts[3]) <= 1


def landings(raw):
    """每筆落針 (色段, 指令, 到達點, 長度 mm, 是否固定針)。剛跳過來的第一針不算長度。"""
    block, run, out = 0, [], []
    long, last, wait = long_stitches(raw), None, False

    def close():
        pts = [p for _, p, _ in run]
        tied = set()
        if is_lock(pts[:5]):
            tied.update(range(5))
        if is_lock(pts[-5:]):
            tied.update(range(len(pts) - 4, len(pts)))
        for j, (n, p, mm) in enumerate(run):
            out.append((block, n, p, mm if j else None, j in tied))
        run.clear()

    for n, kind, a, b in records(raw):
        if kind == "stitch":
            if wait and n not in long:
                close()
            run.append((n, b, math.dist(last if n in long else a, b) / 10))
            last, wait = b, False
            continue
        if kind == "jump":
            wait = True  # 等下一筆落針才知道是跳針，還是長針的前半
            continue
        close()
        wait = False
        block += kind == "change"
    close()
    return out


def shape(obj):
    """回傳函式：某點離這件的針路範圍多遠（mm），在範圍內是 0。"""
    kind, pts = obj["kind"], obj["points"]
    if kind == "satin":
        a, b = rails_for(obj)
        line, closed, reach = a + b[::-1], True, SLACK
    elif kind in FILLS:
        line, closed, reach = pts, True, SLACK
    else:
        line, closed = sample(pts, obj.get("smooth", False)), False
        reach = SLACK + obj["params"].get("width", 0) / 2
    pairs = list(zip(line, line[1:] + line[:1] if closed else line[1:]))

    def away(p):
        if closed and inside(p, line):
            return 0
        best = math.inf
        for (x, y), (u, v) in pairs:
            dx, dy = u - x, v - y
            size = dx * dx + dy * dy
            t = min(1, max(0, ((p[0] - x) * dx + (p[1] - y) * dy) / size)) if size else 0
            best = min(best, math.hypot(p[0] - x - t * dx, p[1] - y - t * dy))
        return max(0, best - reach)

    return away


def owners(points, objects):
    """同色相連的幾件依序縫，替每個落點找出可能是哪一件；分不出來就都列。"""
    aways = [shape(o) for o in objects]
    cost = [[f(p) for f in aways] for p in points]
    n, k = len(points), len(objects)
    head, tail = [None] * n, [None] * n
    for i in range(n):
        head[i] = [cost[i][j] + (min(head[i - 1][: j + 1]) if i else 0) for j in range(k)]
    for i in reversed(range(n)):
        tail[i] = [cost[i][j] + (min(tail[i + 1][j:]) if i < n - 1 else 0) for j in range(k)]
    best = min(head[-1])
    return [tuple(j for j in range(k) if head[i][j] + tail[i][j] - cost[i][j] <= best + 1e-6) for i in range(n)]


def solo(doc):
    """另算一份每件不同顏色的對照，換色處就是件與件的交界。回傳每件的落針點。"""
    from ink.export import export
    from studio_core import find_cli, svg

    objects = [{**{k: v for k, v in o.items() if k != "thread"}, "color": f"#{i+1:06x}"}
               for i, o in enumerate(doc["objects"])]
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "design.svg"
        source.write_bytes(svg(dict(doc, objects=objects)))
        export(source, Path(tmp) / "out", find_cli())
        rows = landings((Path(tmp) / "out/design.dst").read_bytes())
    found = [[] for _ in objects]
    for block, _, p, _, _ in rows:
        found[block].append(p)
    return found


def matched(points, alone, group):
    """拿對照逐針比對，說出每針屬於哪一件；針路因換色而不同就回傳 None，不猜。"""
    other = [(p, i) for i in group for p in alone[i]]
    who = [None] * len(points)
    for a, b, size in SequenceMatcher(None, points, [p for p, _ in other], autojunk=False).get_matching_blocks():
        for k in range(size):
            who[a + k] = other[b + k][1]
    if who.count(None) > 0.02 * len(points) or set(who) - {None} != set(group):
        return None
    for k, i in enumerate(who):  # 對照在交界多了固定針，前後同一件的零星幾針可以補上
        if i is None:
            before = next((w for w in reversed(who[:k]) if w is not None), None)
            after = next((w for w in who[k:] if w is not None), None)
            who[k] = before if before == after else (before, after)
    return [w if isinstance(w, tuple) else (w,) for w in who]


def place(item, center):
    """最短（或最長）那一針的中點，畫布上的 mm。"""
    (x, y), (u, v) = item["spots"][0]
    return (x + u) / 20 + center[0], (y + v) / 20 + center[1]


def find(doc, folder, center=None):
    """center 是 DST 零點在畫布上的位置；不知道時，同色相連的幾件不硬分。"""
    objects = doc["objects"]
    groups = []
    for i, o in enumerate(objects):
        if not i or o["color"].upper() != objects[i - 1]["color"].upper():
            groups.append([])
        groups[-1].append(i)
    rows = landings((Path(folder) / "design.dst").read_bytes())
    result = dict(warnings=[], fill=0, lock=0)
    alone = None
    for b, group in enumerate(groups):
        mine = [r for r in rows if r[0] == b]
        if len(group) > 1 and center:
            points = [(x / 10 + center[0], y / 10 + center[1]) for _, _, (x, y), _, _ in mine]
            who = [tuple(group[j] for j in s) for s in owners(points, [objects[i] for i in group])]
            mixed = {key for key in set(who) if len(key) > 1 and who.count(key) > OVERLAP}
            if mixed:
                try:
                    alone = alone or solo(doc)
                    sure = matched([r[2] for r in mine], alone, group)
                except Exception:
                    sure = None  # 只是提醒，對照算不出來也不能擋預覽
                if sure:
                    who = [tuple(i for i in key if i is not None) for key in sure]
                else:
                    result.setdefault("unclear", []).extend([i + 1 for i in key] for key in sorted(mixed))
        else:
            who = [tuple(group)] * len(mine)
        long = {}
        for a, r, was, key in zip(mine, mine[1:], who, who[1:]):
            if was == key and r[3] is not None and all(objects[i]["kind"] == "satin" for i in key):
                mm = r[3]
                if mm > LONG_MM + 0.1:  # 剛好 10 mm 寬時，DST 取整會多出不到一格
                    long.setdefault(key, []).append((mm, r[1], a[2], r[2]))
        for key, rows_ in sorted(long.items()):
            result.setdefault("long", []).append(dict(
                objects=[i + 1 for i in key], count=len(rows_), longest_mm=round(max(rows_)[0], 1),
                records=[r[1] for r in rows_], spots=[r[2:] for r in sorted(rows_, reverse=True)]))
        spot = {r[1]: (a[2], r[2]) for a, r in zip(mine, mine[1:])}
        for key in sorted(set(who)):
            own = [r for r, w in zip(mine, who) if w == key]
            short = [r for r in own if r[3] is not None and r[3] < LIMIT_MM - 1e-9]
            result["lock"] += sum(r[4] for r in short)
            short = [r for r in short if not r[4]]
            if any(objects[i]["kind"] in FILLS for i in key) and len(short) <= len(own) * FILL_SHARE:
                result["fill"] += len(short)
            elif short:
                result["warnings"].append(dict(
                    objects=[i + 1 for i in key], count=len(short),
                    shortest_mm=round(min(r[3] for r in short), 2), records=[r[1] for r in short],
                    spots=[spot[r[1]] for r in sorted(short, key=lambda r: r[3])]))
    return result


def unclear(objects):
    return f"第 {'、'.join(map(str, objects))} 件疊在一起，無法判斷有沒有太長或太短的針"


def text(item):
    who = " 或 ".join(map(str, item["objects"]))
    if "longest_mm" in item:
        return f"第 {who} 件最長一針 {item['longest_mm']:g} mm，請設長針分割 7，或把方向線拉平"
    return f"第 {who} 件有 {item['count']} 針太短，最短 {item['shortest_mm']:g} mm"
