"""中心線加寬度，算出平包針的左右兩側。單位 mm，y 向下。

物件多存一欄 centerline = {"points": 中心線, "width": 寬度, "left": 左側佔幾成}。
points 照舊存算好的兩側，所以產針、匯出和舊版程式都不必認得這一欄。
兩側和中心線對不上（有人動過節點），就當一般平包針。left 先固定 0.5，留給不等分用。
"""

import math

from studio_geometry import check_geometry, intersects, rails_for, sample

STEP = 24  # sample() 每段切 24 份
NODE_MM = 2.5  # 曲線上兩側節點的間距上限；再疏，寬度誤差會超過 0.1 mm
LOW, HIGH = 0.5, 20  # 曲線會有約 0.02 mm 起伏，下限要比平包針的 0.4 寬一點
MITER = 1.5  # 折線轉角最多寬到設定的 1.5 倍（約轉 96 度）


def dense(line, smooth):
    """(密點, 每段幾份, 每幾份放一個節點)。節點數只看中心線，改寬度時編號不變。"""
    if not smooth or len(line) < 3:
        return line, 1, 1
    pts = sample(line, True)
    longest = max(sum(math.dist(a, b) for a, b in zip(pts[i:i+STEP], pts[i+1:i+STEP+1]))
                  for i in range(0, len(pts)-1, STEP))
    parts = next((k for k in (2, 3, 4, 6, 8, 12) if longest / k <= NODE_MM), 12)
    return pts, STEP, STEP // parts


def normals(pts, smooth):
    """每點往左側一單位的位移。左是整條線在畫面上偏左（橫線則偏上）的那邊。"""
    dirs = []
    for a, b in zip(pts, pts[1:]):
        size = math.dist(a, b)
        if size < 1e-6:
            raise ValueError("中心線有重複的點，請退回重點")
        dirs.append(((b[0]-a[0])/size, (b[1]-a[1])/size))
    dx, dy = pts[-1][0]-pts[0][0], pts[-1][1]-pts[0][1]
    flip = -1 if (dy > 0 if abs(dy) >= abs(dx) else dx < 0) else 1
    result = []
    for i in range(len(pts)):
        a, b = dirs[max(0, i-1)], dirs[min(i, len(dirs)-1)]
        x, y = a[0]+b[0], a[1]+b[1]
        size = math.hypot(x, y)
        # 折線轉角要推遠一點，兩邊的直段才會剛好是設定的寬度
        far = 1 if smooth else 2 / size if size > 1e-6 else math.inf
        result.append((flip*y/size*far, -flip*x/size*far) if size > 1e-6 else (math.inf, 0))
    return result


def build(center, smooth):
    """不檢查，直接算：(兩側節點, 密點, 兩側密點, 每段幾份)。"""
    pts, per, every = dense(center["points"], smooth)
    norm = normals(pts, per > 1)
    width, left = center["width"], center["left"]
    sides = [[[p[0]+n[0]*d, p[1]+n[1]*d] for p, n in zip(pts, norm)]
             for d in (width*left, width*(left-1))]
    nodes = [[round(v, 5) for v in p] for side in sides for p in side[::every]]
    return nodes, pts, sides, per


def crossing(center, smooth):
    """中心線自己交叉或頭尾相接時回傳 (原因, 哪幾段)。"""
    pts, per, _ = dense(center["points"], smooth)
    last = len(pts) - 2
    if len(pts) > 3 and math.dist(pts[0], pts[-1]) < 0.4:
        return "起點和終點接在一起。這一版還不能做封閉的一圈，請留開口，或拆成兩件", [0, last // per]
    boxes = [(min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]))
             for a, b in zip(pts, pts[1:])]
    for i, (l, r, t, b) in enumerate(boxes):
        for j in range(i+2, len(boxes)):
            u, v, w, x = boxes[j]
            if l <= v and u <= r and t <= x and w <= b and intersects(pts[i], pts[i+1], pts[j], pts[j+1]):
                a, c = i // per + 1, j // per + 1
                where = f"第 {a} 段和第 {c} 段" if a != c else f"第 {a} 段自己"
                return f"中心線在{where}交叉。這一版還不能繞圈，請在交叉前拆成兩件", [a-1, c-1]
    return None


def trouble(center, smooth):
    """這個寬度做不出來時回傳 (原因, 哪幾段)，做得出來回傳 None。"""
    nodes, pts, sides, per = build(center, smooth)
    width = center["width"]
    n = len(nodes) // 2
    if per == 1:
        for i in range(1, n-1):
            if math.dist(nodes[i], nodes[i+n]) > width * MITER + 1e-6:
                return "corner", [i-1, i]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        for side in sides:
            u, v = side[i], side[i+1]
            # 內側走不到中心線的一成，就是擠成一團；變負數是倒著走，會打結
            if (v[0]-u[0])*(b[0]-a[0]) + (v[1]-u[1])*(b[1]-a[1]) < 0.1*math.dist(a, b)**2:
                return "bend", [i // per]
    for i, p in enumerate(nodes):
        if not all(0 <= v <= 50 for v in p):
            return "outside", [min(i % n * (len(pts)-1) // (n-1) // per, len(center["points"])-2)]
    obj = dict(kind="satin", points=nodes, smooth=smooth, params={"split_mm": 7})
    actual = widths(obj)
    if max(actual) > HIGH:
        return "wide", [min(actual.index(max(actual)) * (len(pts)-1) // (len(actual)-1) // per,
                            len(center["points"])-2)]
    try:
        check_geometry(obj)
    except ValueError:
        return "overlap", overlap(sides, per)
    return None


def widths(obj):
    a, b = rails_for(obj)
    return [round(math.dist(p, q), 5) for p, q in zip(a, b)]


def overlap(sides, per):
    """找出色帶自己疊到的兩段。"""
    ring = [(p, i // per) for i, p in enumerate(sides[0])]
    ring += [(p, max(0, i-1) // per) for i, p in reversed(list(enumerate(sides[1])))]
    edges = [(a, b, s) for (a, s), (b, _) in zip(ring, ring[1:]+ring[:1])]
    for i, (a, b, s) in enumerate(edges):
        for c, d, t in edges[i+2:]:
            if s != t and intersects(a, b, c, d):
                return sorted((s, t))
    return list(range((len(sides[0])-1) // per))


def explain(center, smooth, split=0):
    """給人看的 (說明, 哪幾段)；沒問題是 ("", [])。段從 0 起算，說明裡從 1 起算。"""
    line = center["points"]
    smooth = smooth and len(line) > 2
    if len(line) < 2:
        return "至少點兩點。", []
    for i, (a, b) in enumerate(zip(line, line[1:]), 1):
        if math.dist(a, b) < 0.1:
            return f"第 {i} 點和第 {i+1} 點重疊，請退回重點。", [i-1]
    width = center["width"]
    if type(width) not in (int, float) or not LOW <= width <= HIGH:
        return f"寬度 mm 需介於 {LOW} 和 {HIGH}", []
    try:
        found = crossing(center, smooth)
        if found:
            return found[0] + "。", found[1]
        found = trouble(center, smooth)
    except ValueError as exc:
        return f"{exc}。", []
    if not found:
        most = max(widths(dict(points=build(center, smooth)[0], smooth=smooth)))
        if not split and most > 10:
            return f"最寬處 {most:.1f} mm，超過 10 mm，開啟長針分割即可，請設為 7。", []
        return "", []
    kind, parts = found
    names = "、".join(str(i+1) for i in parts)
    if kind == "corner":
        return f"第 {names} 段之間的轉角太尖，角落會比設定寬很多。請改用平滑曲線，或在轉角多點一點。", parts
    reason = {"bend": f"第 {names} 段彎太急，內側會打結", "overlap": f"第 {names} 段靠太近，會疊在一起",
              "outside": f"第 {names} 段超出畫布",
              "wide": f"第 {names} 段實際會超過 {HIGH} mm"}[kind]
    low, high = round(LOW*10), math.ceil(width*10) - 1  # 以 0.1 mm 為單位找最大可行寬度
    if high < low or trouble(dict(center, width=LOW), smooth):
        return reason + "，降低寬度也不夠。請把這幾段的點拉開。", parts
    while low < high:
        middle = (low + high + 1) // 2
        if trouble(dict(center, width=middle/10), smooth):
            high = middle - 1
        else:
            low = middle
    return f"{reason}。寬度請降到 {low/10:g} mm 以下，或把這裡的點拉開。", parts


def rails(obj):
    """由中心線算兩側節點；做不出來就說原因，不悄悄改形狀。"""
    center, smooth = obj["centerline"], obj.get("smooth", False)
    message, _ = explain(center, smooth, obj["params"].get("split_mm"))
    if message:
        raise ValueError(message)
    return build(center, smooth)[0]


def check(center):
    if (not isinstance(center, dict) or center.keys() != {"points", "width", "left"}
            or not isinstance(center["points"], list) or len(center["points"]) < 2
            or any(len(p) != 2 or not all(type(v) in (int, float) and 0 <= v <= 50 for v in p)
                   for p in center["points"])
            or type(center["width"]) not in (int, float)):
        raise ValueError("中心線資料不完整")
    if center["left"] != 0.5:
        raise ValueError("這一版只支援中心線左右各半")


def matches(obj):
    """兩側還是不是由中心線算出來的那樣。"""
    try:
        nodes = build(obj["centerline"], obj.get("smooth", False))[0]
    except (ValueError, OverflowError):
        return False
    return len(nodes) == len(obj["points"]) and all(
        abs(a-b) < 1e-4 for p, q in zip(nodes, obj["points"]) for a, b in zip(p, q))


def resize(obj, width):
    """整條改寬度。方向線跟著中心線等比例伸縮，起收針節點編號不變。"""
    center = obj["centerline"]
    ratio = width / center["width"]
    obj["centerline"] = dict(center, width=width)
    try:
        obj["points"] = rails(obj)
    except ValueError as exc:  # 畫完後拉點就不再是中心線，別建議這條路
        raise ValueError(str(exc).replace("，或把這裡的點拉開", "")) from None
    pts = dense(center["points"], obj.get("smooth", False))[0]
    for line in obj.get("rungs", []):
        a, b = line
        middle = [(a[0]+b[0])/2, (a[1]+b[1])/2]
        for u, v in zip(pts, pts[1:]):
            if intersects(a, b, u, v):
                t = side(u, v, a) / ((side(u, v, a) - side(u, v, b)) or 1)
                middle = [p+(q-p)*t for p, q in zip(a, b)]
                break
        line[:] = [[round(min(50, max(0, m+(p-m)*ratio)), 5) for p, m in zip(end, middle)] for end in line]


def side(a, b, p):
    return (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0])


def reshape(obj, smooth):
    """曲線、折線互換後重算兩側，起收針換到最接近的節點。"""
    old = len(obj["points"]) // 2
    obj["smooth"] = smooth
    obj["points"] = rails(obj)
    new = len(obj["points"]) // 2
    for key in ("start", "end"):
        i = obj.get("commands", {}).get(key)
        if i is not None:
            obj["commands"][key] = i // old * new + round(i % old * (new-1) / (old-1))
