"""畫好的物件加點、刪點。平包針一律左右一對，方向線與起收針跟著走。

「哪一圈」一律用數字：0 是外圈，1 起是第幾個洞（True 等於 1）。
"""

import math

from studio_geometry import sample

NEAR = 0.4  # mm；離隔壁的點比這更近就不加


def loops(obj):
    """每個洞；單洞存在 hole，多洞存在 holes。"""
    return obj.get("holes") or ([obj["hole"]] if obj.get("hole") else [])


def which(obj, hole=0):
    """第幾圈的點列，直接改就會改到物件。"""
    if not hole:
        return obj["points"]
    rings = loops(obj)
    if not 1 <= hole <= len(rings):
        raise ValueError(f"沒有第 {hole:d} 個洞，這一件有 {len(rings)} 個")
    return rings[hole-1]


def split(obj, node):
    """畫面上的第幾個白點 → (哪一圈, 那一圈的第幾點)。"""
    for ring, line in enumerate([obj["points"], *loops(obj)]):
        if node < len(line):
            return ring, node
        node -= len(line)
    raise ValueError("沒有這個點")


def join(obj, ring, k):
    """split 的反向。"""
    return k + sum(map(len, [obj["points"], *loops(obj)][:ring]))


def label(obj, node):
    """給人看的名稱。"""
    n = len(obj["points"])
    ring, k = split(obj, node)
    if ring:
        return f"孔洞{f' {ring} ' if len(loops(obj)) > 1 else ''}第 {k+1} 點"
    if obj["kind"] == "satin":
        k = node % (n//2) + 1
        return f"左 {k}／右 {k}"
    return f"第 {node+1} 點"


def tracks(obj, hole=False):
    """要一起改的點列；平包針是左右兩列，其他只有一列。"""
    pts = which(obj, hole)
    if obj["kind"] == "satin":
        n = len(pts)//2
        return [pts[:n], pts[n:]]
    return [pts]


def shut(obj, rows):
    """頭尾同一點的圈：(最後一點重複第一點, 沒重複但首尾自動相連)。"""
    twin = len(rows[0]) > 3 and all(r[0] == r[-1] for r in rows)
    return twin, obj["kind"] in ("fill", "contour", "circular", "ripple") and not twin


def curve(row, smooth):
    """(取樣點, 每段幾格)。"""
    line = sample(row, smooth)
    return line, (len(line)-1)//(len(row)-1)


def at(row, smooth, pos):
    """第 pos 段位置（2.5 是第 3 段的中間）的座標。"""
    line, per = curve(row, smooth)
    x = min(max(pos*per, 0), len(line)-1)
    i = min(int(x), len(line)-2)
    return [a + (b-a)*(x-i) for a, b in zip(line[i], line[i+1])]


def locate(obj, point):
    """離 point 最近的邊線：(距離 mm, 哪一圈, 位置, 第幾側)。"""
    best = None
    for hole in range(1 + len(loops(obj))):
        rows = tracks(obj, hole)
        ring = shut(obj, rows)[1] or hole
        for side, row in enumerate(rows):
            line, per = curve(row + row[:1] if ring else row, not hole and obj.get("smooth", False))
            for i, ((x, y), (u, v)) in enumerate(zip(line, line[1:])):
                size = (u-x)**2 + (v-y)**2
                t = min(1, max(0, ((point[0]-x)*(u-x) + (point[1]-y)*(v-y))/size)) if size else 0
                far = math.hypot(point[0]-x-t*(u-x), point[1]-y-t*(v-y))
                if best is None or far < best[0]:
                    best = far, hole, (i+t)/per, side
    return best


def drift(old, new):
    """曲線加一點後，新邊線離原來最多幾 mm。"""
    far = 0
    for was, now in zip(tracks(old), tracks(new)):
        line = sample(was, old.get("smooth", False))
        for x, y in sample(now, new.get("smooth", False)):
            best = math.inf
            for (a, b), (c, d) in zip(line, line[1:]):
                size = (c-a)**2 + (d-b)**2
                t = min(1, max(0, ((x-a)*(c-a) + (y-b)*(d-b))/size)) if size else 0
                best = min(best, math.hypot(x-a-t*(c-a), y-b-t*(d-b)))
            far = max(far, best)
    return far


def hit(line, row, smooth):
    """方向線穿過這一側的位置，和 at() 的 pos 同單位。"""
    pts, per = curve(row, smooth)
    (x, y), (u, v) = line
    dx, dy = u-x, v-y
    for i, ((a, b), (c, d)) in enumerate(zip(pts, pts[1:])):
        ex, ey = c-a, d-b
        det = dx*ey - dy*ex
        if abs(det) < 1e-12:
            continue
        s = ((a-x)*ey - (b-y)*ex)/det
        t = ((a-x)*dy - (b-y)*dx)/det
        if -1e-9 <= s <= 1+1e-9 and -1e-9 <= t <= 1+1e-9:
            return (i + min(1, max(0, t)))/per
    raise ValueError("方向線沒有穿過兩側")


def carry(obj, before, after, smooth, was, moves):
    """方向線跟著新的兩側走；所在那段已經不在的就移除。"""
    kept = []
    for line in obj.get("rungs", []):
        old = [hit(line, row, was) for row in before]
        new = [move(pos) for move, pos in zip(moves, old)]
        if None in new:
            continue
        if not shut(obj, after)[0]:  # 剛好落在新的頭尾時往內收一點，要跨過兩側才算數
            end = len(after[0]) - 1
            new = [0.05 if pos < 0.001 else end-0.05 if pos > end-0.001 else pos for pos in new]
        p, q = [at(row, was, pos) for row, pos in zip(before, old)]
        a, b = [at(row, smooth, pos) for row, pos in zip(after, new)]
        size = math.dist(a, b)
        if max(math.dist(p, a), math.dist(q, b)) > 0.001 and size:
            ends = []
            for end, cross, here, there in ((line[0], p, a, b), (line[1], q, b, a)):
                out = math.dist(end, cross)/size
                for shrink in (1, .5, .25, .05):  # 伸出去的部分不能超出畫布
                    spot = [round(m + shrink*out*(m-o), 5) for m, o in zip(here, there)]
                    if all(0 <= v <= 50 for v in spot):
                        break
                ends.append(spot)
            line = ends
        kept.append(line)
    if kept:
        obj["rungs"] = kept
    else:
        obj.pop("rungs", None)


def store(obj, hole, rows, index):
    """寫回點列；index 把舊編號換成新編號，None 表示那一點沒了。"""
    old = len(tracks(obj, hole)[0])
    line = [p for row in rows for p in row]
    if hole:
        if "holes" in obj:
            obj["holes"][hole-1] = line
        else:
            obj["hole"] = line
        return
    obj["points"] = line
    commands = dict(obj.get("commands", {}))
    for key in ("start", "end"):
        if key in commands:
            side, i = divmod(commands[key], old)
            i = index(i)
            if i is None:
                del commands[key]
            else:
                commands[key] = side*len(rows[0]) + i
    if commands:
        obj["commands"] = commands
    else:
        obj.pop("commands", None)


def insert(obj, pos, hole=False):
    """在第 pos 段位置加一點，回傳新點在該列的編號。"""
    rows = tracks(obj, hole)
    twin, ring = shut(obj, rows)
    ring = ring or hole
    last = len(rows[0]) - (0 if ring else 1)
    if not 0 <= pos < last:
        raise ValueError("請點在邊線上")
    smooth = not hole and obj.get("smooth", False)
    k, t = int(pos), pos - int(pos)
    made, gaps = [], []
    for row in rows:
        whole = row + row[:1] if ring else row
        p = [round(v, 4) for v in at(whole, smooth, pos)]
        gaps.append(min(math.dist(p, whole[k]), math.dist(p, whole[k+1])))
        made.append(row[:k+1] + [p] + row[k+1:])
    if max(gaps) < NEAR or not min(gaps) or smooth and not 0.15 <= t <= 0.85:  # 曲線在擠在一起的點之間會打結
        raise ValueError("離隔壁的點太近，請點在兩點中間")
    if obj["kind"] == "satin":
        def move(x):
            if x <= k:
                return x
            if x < pos:
                return k + (x-k)/t
            return k+1 + (x-pos)/(1-t) if x < k+1 else x+1
        carry(obj, rows, made, smooth, smooth, [move, move])
    store(obj, hole, made, lambda i: i + (i > k))
    return k+1


def remove(obj, node, hole=False):
    """刪一點；平包針刪左右一對。"""
    rows = tracks(obj, hole)
    n = len(rows[0])
    twin, ring = shut(obj, rows)
    j = node % n
    if twin:
        j %= n-1
    count = n-1 if twin else n
    least = 3 if twin or ring or hole else 2
    if count <= least:
        raise ValueError(f"最少要留 {least} 對點，不能再刪。" if obj["kind"] == "satin"
                         else f"{'孔洞' if hole else '這一件'}最少要留 {least} 點，不能再刪。")
    was = not hole and obj.get("smooth", False)
    made = []
    for row in rows:
        row = row[:-1] if twin else row
        row = row[:j] + row[j+1:]
        made.append(row + row[:1] if twin else row)
    smooth = was and len(made[0]) > 2
    if obj["kind"] == "satin":
        def mover(row):
            line, per = curve(row, was)

            def size(k):
                part = line[k*per:(k+1)*per+1]
                return sum(math.dist(a, b) for a, b in zip(part, part[1:]))

            first, second = (n-2 if twin else None) if j == 0 else j-1, j if j < n-1 else None

            def move(x):
                k = min(int(x), n-2)
                if k not in (first, second):
                    return x - (k > j or j == 0)
                if first is None or second is None:
                    return None  # 頭尾那一段整段不見了
                a, b = size(first), size(second)
                part = (x-k)*a if k == first else a + (x-k)*b
                return (n-3 if j == 0 else j-1) + part/(a+b)
            return move
        carry(obj, rows, made, smooth, was, [mover(row) for row in rows])

    def index(i):
        if (i % (n-1) if twin else i) == j:
            return None
        return len(made[0])-1 if twin and i == n-1 else i - (i > j)

    store(obj, hole, made, index)
    if was and not smooth:
        obj["smooth"] = False  # 剩兩點就是直線
