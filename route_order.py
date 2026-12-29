"""建議物件的繡製順序與走線方向，目標是少跳針、少換色。只給建議，不改原檔。

    python route_order.py 專案.json          # 印出建議
    python route_order.py 專案.json --json   # 給程式讀

數字是從圖形估算的，實際跳針以 Ink/Stitch 產出的 DST 為準。
"""

import math
from copy import deepcopy

from labels import object_label
from outline import SOURCES, rings, tidy
from route_audit import penetrates
from studio_core import validate
from studio_geometry import edges, holes, inside, intersects, sample
from thread_plan import assignments

JUMP = 3.0  # mm；同色接點相距這麼多就會跳針（Ink/Stitch 3.3.0 實測，見 COMMANDS.md）
MARGIN = 0.5  # mm；邊緣相距這麼近就當作重疊，上下順序不動
THREAD = 0.4  # mm；線的粗細，細線旁邊這麼近就算壓到
CLOSED_GAP = 1.0  # mm；線條首尾相距這麼近就當作圍起來的一圈
MIN_GAIN = 1.0  # mm；次數都沒少時，總長至少要省這麼多才值得改
BUDGET = 400_000  # 搜尋量上限（檢查過的接點數）。不用時間，結果才會每次相同


# ---- 圖形 ----

def closest(p, a, b):
    """線段 ab 上離 p 最近的點。"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    size = dx * dx + dy * dy
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / size)) if size else 0
    return (a[0] + t * dx, a[1] + t * dy)


def along(a, b, step):
    """a 到 b 每隔不超過 step 取一點，含兩端。"""
    count = max(1, math.ceil(math.dist(a, b) / step))
    return [(a[0] + (b[0] - a[0]) * k / count, a[1] + (b[1] - a[1]) * k / count) for k in range(count + 1)]


def nearest(lines_a, lines_b):
    """兩組折線最近的一對點，回傳 (距離, 甲點, 乙點)。交叉時距離為 0。"""
    best = (math.inf, None, None)
    for a, b in lines_a:
        for c, d in lines_b:
            if a != b and c != d and intersects(a, b, c, d):
                return 0.0, tuple(a), tuple(a)
            for p, q in ((a, closest(a, c, d)), (b, closest(b, c, d)),
                         (closest(c, a, b), c), (closest(d, a, b), d)):
                far = math.dist(p, q)
                if far < best[0] - 1e-9:
                    best = (far, tuple(p), tuple(q))
    return best


def hull(points):
    pts = sorted({tuple(p) for p in points})
    if len(pts) < 3:
        return pts
    halves = []
    for line in (pts, pts[::-1]):
        half = []
        for p in line:
            while len(half) > 1 and (
                (half[-1][0] - half[-2][0]) * (p[1] - half[-2][1])
                <= (half[-1][1] - half[-2][1]) * (p[0] - half[-2][0])
            ):
                half.pop()
            half.append(p)
        halves += half[:-1]
    return halves


class Shape:
    """一件物件會繡到的範圍，以及可能的起針、收針位置。"""

    def __init__(self, obj):
        kind, points, params = obj["kind"], obj["points"], obj["params"]
        pins = obj.get("commands", {})
        self.reach = params["width"] / 2 if kind == "zigzag" else params.get("pull_mm", 0)
        self.gaps = holes(obj)
        self.areas = []
        if kind in SOURCES:
            loops = rings(obj)
            self.areas = loops
        else:
            line = points + points[:1] if kind == "ripple" else sample(points, obj.get("smooth", False))
            loops = [tidy(line)]
            if kind == "manual":
                self.areas = [hull(points)]  # 手動針點可能是逐針排出來的面
            elif len(points) > 2 and math.dist(line[0], line[-1]) <= CLOSED_GAP:
                self.areas = [loops[0]]
        self.lines = [pair for loop in loops for pair in zip(loop, loop[1:])]
        self.border = self.lines + [pair for gap in self.gaps for pair in edges(gap)]
        spots = [p for pair in self.border for p in pair]
        self.box = [f(p[k] for p in spots) for f in (min, max) for k in (0, 1)]
        # 可以從哪裡開始、在哪裡結束：一個定點，或邊上任一處（Ink/Stitch 自己挑近的）
        def spot(p):
            return [(tuple(p), tuple(p))]
        if kind in SOURCES:
            self.start, self.end = (
                spot(points[pins[key]]) if key in pins else self.lines for key in ("start", "end")
            )
        else:
            self.start, self.end = spot(points[0]), spot(points[-1])
            if kind == "ripple":  # 波紋從第一點往中間繞
                self.end = spot([sum(v) / len(v) for v in zip(*points)])
        # 實際的首末針可能落在哪裡（Ink/Stitch 3.3.0 真 DST 量過，見 route_order_dst.py --ends）
        self.first, self.last = (self.maybe(kind, params, side) for side in ("start", "end"))
        # 使用者動過起收點或剪線的物件，方向也不動
        self.can_reverse = kind in ("run", "bean") and not pins and points[0] != points[-1]
        self.fixed = [key for key in ("start", "end") if key in pins]
        self.auto = kind in SOURCES
        self.kind = kind

    def maybe(self, kind, params, side):
        """首針或末針可能的位置。平針、三次繡、逐針和指定的起收點量到都是準的，只有一點。"""
        ends = getattr(self, side)
        point = ends[0][0]
        if ends is self.lines:  # 自動起收點：Ink/Stitch 自己挑，輪廓填法甚至會停在另一頭，整圈都算
            return [q for a, b in self.lines for q in along(a, b, 0.5)]
        if kind == "zigzag":  # 針落在左右兩側，不在中線上；停在哪一側看長度
            a, b = self.lines[0] if side == "start" else self.lines[-1][::-1]
            size = math.dist(a, b) or 1
            x, y = (b[1] - a[1]) / size * self.reach, (a[0] - b[0]) / size * self.reach
            return along((point[0] - x, point[1] - y), (point[0] + x, point[1] + y), 0.5)
        if kind == "ripple" and side == "end":  # 停在最裡面那一圈上，離中心不超過一圈的間距
            far = max(math.dist(point, p) for pair in self.lines for p in pair) / params["lines"]
            return [point] + [(point[0] + far * r * math.cos(t * math.pi / 8), point[1] + far * r * math.sin(t * math.pi / 8))
                              for r in (0.5, 1) for t in range(16)]
        return [point]

    def covers(self, p):
        return any(len(a) > 2 and inside(p, a[:-1] if a[0] == a[-1] else a) for a in self.areas) and not any(
            inside(p, gap) for gap in self.gaps
        )


    def under(self, p, sure):
        """p 這裡有沒有這件的線。

        sure=True 是一定蓋得住，用來判斷連接線看不看得到；False 是可能有線，用來判斷有沒有壓到。
        """
        if self.auto:  # 面以邊緣為界，只是貼著不算；一整圈的平包針中間是空的
            if sure and any(math.dist(p, closest(p, a, b)) <= THREAD / 2 for a, b in self.lines):
                return True  # 沿著自己的邊走，和邊上的線疊在一起
            return (sum(inside(p, a[:-1] if a[0] == a[-1] else a) for a in self.areas) % 2 == 1
                    and not any(inside(p, gap) for gap in self.gaps))
        if not sure and self.kind in ("manual", "ripple") and self.covers(p):
            return True
        slack = self.reach + THREAD / 2
        left, top, right, bottom = self.box
        if not (left - slack <= p[0] <= right + slack and top - slack <= p[1] <= bottom + slack):
            return False
        last = len(self.lines) - 1
        for k, (a, b) in enumerate(self.lines):
            near = closest(p, a, b)
            far = math.dist(p, near)
            if far <= THREAD / 2:
                return True
            # 寬度只在線的兩側，頭尾外面沒有線；轉角外側不一定蓋得到，只當作可能有
            if far <= slack and (near not in (tuple(a), tuple(b)) or square(p, a, b)
                                 or not sure and (near == tuple(a) and k or near == tuple(b) and k < last)):
                return True
        return False


def square(p, a, b):
    """p 是不是正好在線段端點的正側邊。"""
    size = math.dist(a, b)
    along = ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / size if size else -1
    return -1e-6 <= along <= size + 1e-6


def overlap(a, b):
    """兩件的先後會影響成品就算重疊；邊緣很近、一件圍住另一件也算。"""
    margin = MARGIN + a.reach + b.reach
    if any(a.box[k] - margin > b.box[k + 2] or b.box[k] - margin > a.box[k + 2] for k in (0, 1)):
        return False
    return (
        b.covers(a.lines[0][0])
        or a.covers(b.lines[0][0])
        or nearest(a.border, b.border)[0] <= margin
    )


# ---- 估算 ----

class Plan:
    """一份專案的估算與限制。order 是原物件索引的排列。"""

    def __init__(self, doc):
        self.objects = doc["objects"]
        self.shapes = [Shape(o) for o in self.objects]
        n = self.count = len(self.objects)
        # 同色又同線材才算同一卷線。線材要用整個色段的，單件可能沒填
        self.threads = []
        rows = iter(assignments(doc))
        for i, obj in enumerate(self.objects):
            if not i or obj["color"].upper() != self.objects[i - 1]["color"].upper():
                rgb, row = next(rows)
            self.threads.append((rgb, tuple(sorted(row.items()))))
        self.gaps = [gap for shape in self.shapes for gap in shape.gaps]
        self.above = [
            [j for j in range(i + 1, n) if overlap(self.shapes[i], self.shapes[j])] for i in range(n)
        ]
        self.below = [[i for i in range(j) if j in self.above[i]] for j in range(n)]
        self.links = {}
        self.spent = 0

    def allowed(self, order):
        place = {x: k for k, x in enumerate(order)}
        if any(place[i] > place[j] for i in range(self.count) for j in self.above[i]):
            return False
        # 色碼相同但線材不同的兩件相鄰會被併成一段
        return not any(
            self.threads[a][0] == self.threads[b][0] and self.threads[a] != self.threads[b]
            for a, b in zip(order, order[1:])
        )

    def link(self, a, back_a, b, back_b):
        """從 a 收針到 b 起針：((穿過孔洞, 跳針, 長度), 收針點, 起針點)。"""
        key = a, back_a, b, back_b
        if key not in self.links:
            one, two = self.shapes[a], self.shapes[b]
            far, p, q = nearest(one.start if back_a else one.end, two.end if back_b else two.start)
            jump = far >= JUMP or self.threads[a] != self.threads[b]
            crossing = far > 0 and any(penetrates(p, q, gap) for gap in self.gaps)
            self.links[key] = (int(crossing), int(jump), far if jump else 0.0), p, q
        return self.links[key]

    def walk(self, order, turn=True):
        """這個順序下最好的走線方向，回傳 (代價, 反轉的物件)。"""
        self.spent += len(order)
        ways = {}
        for k, x in enumerate(order):
            new = {}
            for back in (False, True) if turn and self.shapes[x].can_reverse else (False,):
                options = []
                for was, (cost, path) in ways.items():
                    step = self.link(order[k - 1], was, x, back)[0]
                    options.append((tuple(c + s for c, s in zip(cost, (*step, int(back)))), path + (back,)))
                new[back] = min(options) if k else ((0, 0, 0.0, int(back)), (back,))
            ways = new
        cost, path = min(ways.values())
        return cost, {x for x, back in zip(order, path) if back}

    def exposed(self, order, back=()):
        """同色兩件之間短到不會跳針的連接線，有哪幾條可能看得到、又壓在別的顏色上。

        起收針的位置不一定準，所以每個可能的位置都看；有一種會露出來就算。
        """
        return [(a, b) for k, (a, b) in enumerate(zip(order, order[1:]), 1)
                if self.threads[a] == self.threads[b] and self.shows(order, k, a in back, b in back)]

    def joint(self, order, pair, back=()):
        """這兩件怎麼接。每一項都相同，連接線才確定和原本一樣。"""
        k = order.index(pair[1])
        one, two = (self.shapes[x] for x in pair)
        # 自動起收點會跟著前一件走，前一件也是自動的就再往前看
        first = k - 1
        while first and self.shapes[order[first]].auto:
            first -= 1
        chain = tuple((x, x in back) for x in order[first:k + 1])
        # 附近的物件是先繡還是後繡，會改變線壓在誰上面、有沒有被蓋住
        near = lambda x: all(shape.box[i] - JUMP - shape.reach - x.reach <= x.box[i + 2]
                             and x.box[i] - JUMP - shape.reach - x.reach <= shape.box[i + 2]
                             for shape in (one, two) for i in (0, 1))
        return chain, frozenset(x for x in order[:k] if near(self.shapes[x]))

    def shows(self, order, k, back_a, back_b):
        """order 裡第 k 件和前一件之間的連接線會不會露出來。"""
        a, b = order[k - 1], order[k]
        one, two = self.shapes[a], self.shapes[b]
        # 收縮補償會讓針落到邊外，兩件實際上更近
        limit = JUMP + sum(x.reach for x in (one, two) if x.auto)
        if any(one.box[i] - limit - one.reach - two.reach > two.box[i + 2]
               or two.box[i] - limit - one.reach - two.reach > one.box[i + 2] for i in (0, 1)):
            return False
        ends, starts = one.first if back_a else one.last, two.last if back_b else two.first
        # 取樣點之間可能更近，所以也算對面整條邊上最近的那一點
        far = lambda shape, spots: shape.lines if shape.auto and len(spots) > 1 else list(zip(spots, spots[1:]))
        near = lambda p, lines: min((closest(p, *e) for e in lines), key=lambda q: math.dist(p, q))
        here, there = far(one, ends), far(two, starts)
        if there:
            pairs = [(p, near(p, there)) for p in ends]
        else:
            pairs = [(p, starts[0]) for p in ends]
        if here:
            pairs += [(near(q, here), q) for q in starts]
        if not (two.auto and there) or two.kind == "satin":  # 填針固定從離上一針最近的邊開始，其他不一定
            pairs += [(p, q) for p in ends for q in starts]
        seen = set()
        for p, q in pairs:
            if 0 < math.dist(p, q) < limit - 1e-6:
                for spot in along(p, q, 0.1):
                    key = round(spot[0] * 5), round(spot[1] * 5)  # 0.2 mm 內看一次就夠
                    if key in seen:
                        continue
                    seen.add(key)
                    below = next((x for x in reversed(order[:k])
                                  if self.shapes[x].under(spot, self.threads[x] == self.threads[a])), None)
                    if (below is not None and self.threads[below] != self.threads[a]
                            and not any(self.shapes[x].auto and self.shapes[x].under(spot, True) for x in order[k:])):
                        return True
        return False

    def report(self, order, turn=True):
        cost, back = self.walk(order, turn)
        changes = sum(self.threads[a] != self.threads[b] for a, b in zip(order, order[1:]))
        return dict(color_changes=changes, jumps=cost[1], jump_mm=round(cost[2], 3), hole_crossings=cost[0]), back


NUMBERS = ("color_changes", "jumps", "jump_mm", "hole_crossings")


def excess(new, old):
    """比原本差的程度；全都沒變差才是 0。"""
    return sum(max(0, new[k] - old[k] - 1e-6) for k in NUMBERS)


def rank(new, old):
    return (excess(new, old), new["color_changes"], new["jumps"], round(new["jump_mm"], 3), new["hole_crossings"])


def better(new, old):
    if excess(new, old):
        return False
    return (
        new["color_changes"] < old["color_changes"]
        or new["jumps"] < old["jumps"]
        or new["hole_crossings"] < old["hole_crossings"]
        or new["jump_mm"] <= old["jump_mm"] - MIN_GAIN
    )


def greedy(plan, first):
    """從 first 開始，同色優先、就近接下一件。"""
    order, left = [], set(range(plan.count))
    while left:
        ready = [x for x in sorted(left) if not any(b in left for b in plan.below[x])]
        if not order:
            if first not in ready:
                return None
            pick = first
        else:
            last = order[-1]
            ready = [x for x in ready if plan.threads[x][0] != plan.threads[last][0]
                     or plan.threads[x] == plan.threads[last]]
            if not ready:
                return None
            plan.spent += len(ready)
            pick = min(ready, key=lambda x: (
                plan.threads[x] != plan.threads[last],
                min(plan.link(last, a, x, b)[0] for a in ways(plan, last) for b in ways(plan, x)),
                x,
            ))
        order.append(pick)
        left.remove(pick)
    return order


def ways(plan, x):
    return (False, True) if plan.shapes[x].can_reverse else (False,)


def search(plan, before):
    """先試幾種起頭，再反覆搬動一件或一整段，直到沒有更好或用完額度。"""
    keep = list(range(plan.count))
    starts = [keep]
    for first in keep:
        if plan.spent > BUDGET / 4:
            break
        found = greedy(plan, first)
        if found and found not in starts:
            starts.append(found)

    def score(order):
        numbers, back = plan.report(order)
        return (*rank(numbers, before), len(back), order)

    pool = sorted(score(s) for s in starts if plan.allowed(s))[:3]
    if not any(p[-1] == keep for p in pool):
        pool.append(score(keep))
    best = pool[0]
    for current in pool:
        moved = True
        while moved and plan.spent < BUDGET:
            moved = False
            order = current[-1]
            for size in range(1, plan.count):
                for at in range(plan.count - size + 1):
                    rest = order[:at] + order[at + size:]
                    for to in range(len(rest) + 1):
                        if to == at or plan.spent >= BUDGET:
                            continue
                        plan.spent += 1
                        trial = rest[:to] + order[at:at + size] + rest[to:]
                        if plan.allowed(trial):
                            new = score(trial)
                            if new < current:
                                current, moved = new, True
                                break
                    if moved:
                        break
                if moved:
                    break
        best = min(best, current)
    return best[-1]


# ---- 對外 ----

def suggest(doc):
    """回傳建議，不改傳入的專案。索引都從 0 起算，座標是設計 mm。

    changed 為 False 時，order 就是原順序。exposed 是放棄的順序會多露出幾條連接線，0 是沒有這回事。
    """
    doc = validate(deepcopy(doc))
    keep = list(range(len(doc["objects"])))
    if not keep:
        empty = dict.fromkeys(NUMBERS, 0)
        return dict(changed=False, order=[], objects=[], before=empty, after=dict(empty), locked=[], exposed=0)
    plan = Plan(doc)
    before, _ = plan.report(keep, turn=False)
    order, back = keep, set()
    after, exposed = before, 0
    if len(keep) > 1:
        trial = search(plan, before)
        numbers, turned = plan.report(trial)
        if plan.allowed(trial) and better(numbers, before):
            # 原本就有、接法也完全沒變的不算新增；其他只要可能露出來，就維持原順序
            old = {plan.joint(keep, pair) for pair in plan.exposed(keep)}
            exposed = sum(plan.joint(trial, pair, turned) not in old for pair in plan.exposed(trial, turned))
            if not exposed:  # 會多露出連接線，就維持原順序
                order, back, after = trial, turned, numbers
    steps = []
    for k, x in enumerate(order):
        shape = plan.shapes[x]
        start = plan.link(order[k - 1], order[k - 1] in back, x, x in back)[2] if k else None
        end = plan.link(x, x in back, order[k + 1], order[k + 1] in back)[1] if k + 1 < len(order) else None
        if not shape.auto:
            start, end = [side[0][0] for side in (shape.start, shape.end)][:: -1 if x in back else 1]
        else:
            if "start" in shape.fixed:
                start = shape.start[0][0]
            if "end" in shape.fixed:
                end = shape.end[0][0]
        steps.append(dict(
            object=x,
            reverse=x in back,
            # None 是整份的頭尾，沒有鄰件可以靠近，由 Ink/Stitch 決定
            start=start and [round(v, 3) for v in start],
            end=end and [round(v, 3) for v in end],
            fixed=shape.fixed,
        ))
    return dict(
        changed=order != keep or bool(back),
        order=order,
        objects=steps,
        before=before,
        after=after,
        locked=[[i, j] for i in keep for j in plan.above[i]],
        exposed=exposed,
    )


def apply(doc, plan):
    """套用建議，回傳新專案。填針與平包針的起收點維持自動，Ink/Stitch 會自己挑近的。"""
    new = deepcopy(doc)
    new["objects"] = []
    for step in plan["objects"]:
        obj = deepcopy(doc["objects"][step["object"]])
        if step["reverse"]:
            obj["points"].reverse()
        new["objects"].append(obj)
    return validate(new)


def moved(plan):
    """真的換了位置的物件；其他件只是跟著往前或往後讓。"""
    best = []
    for x in plan["order"]:  # 最長的一串維持原本先後，剩下的就是被搬動的
        best.append(max((b for b in best if b[-1] < x), key=len, default=[]) + [x])
    stay = set(max(best, key=len, default=[]))
    return [x for x in plan["order"] if x not in stay]


def explain(doc, plan, most=8):
    """給使用者看的說明：會省多少、改哪幾件。"""
    if not plan["changed"]:
        if plan["exposed"]:
            return (f"維持現在的順序。\n\n有一種順序移動比較短，但可能會多出 {plan['exposed']} 條連接線，"
                    "露在別的顏色上面，所以不建議。")
        return "沒有更好的順序，現在的就可以。"
    old, new = plan["before"], plan["after"]
    lines = []
    if new["jump_mm"] < old["jump_mm"]:
        lines.append(f"移動距離 {old['jump_mm']:.1f} → {new['jump_mm']:.1f} mm，少 {old['jump_mm']-new['jump_mm']:.1f} mm")
    lines += [f"{name} {old[key]} → {new[key]} 次" for key, name in (
        ("jumps", "跳針"), ("color_changes", "換色"), ("hole_crossings", "跨過洞")) if new[key] < old[key]]
    place = {x: k for k, x in enumerate(plan["order"], 1)}
    name = lambda x: object_label(doc["objects"][x], x + 1, 20)
    steps = [f"{name(x)}：第 {x+1} 件改成第 {place[x]} 件" for x in moved(plan)]
    steps += [f"{name(s['object'])}：從另一頭開始繡" for s in plan["objects"] if s["reverse"]]
    if len(steps) > most:
        steps[most-1:] = [f"…還有 {len(steps)-most+1} 項"]
    return "\n".join(["會省下（估算）：", *lines, "", "要改的：", *steps, "", "套用後按一次 Ctrl+Z 可以全部復原。"])


def text(plan):
    old, new = plan["before"], plan["after"]
    lines = [
        f"{name} {old[key]:g} → {new[key]:g}"
        for key, name in (("jumps", "跳針"), ("jump_mm", "跳針總長 mm"), ("color_changes", "換色"),
                          ("hole_crossings", "跨孔移動"))
    ]
    if not plan["changed"]:
        return "維持原順序。估算：" + "，".join(lines)
    order = "、".join(f"{s['object'] + 1}{'（反轉）' if s['reverse'] else ''}" for s in plan["objects"])
    return f"建議順序：{order}\n估算：" + "，".join(lines)


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("--json", action="store_true")
    opt = parser.parse_args()
    result = suggest(json.loads(opt.project.read_text(encoding="utf8")))
    print(json.dumps(result, ensure_ascii=False, indent=2) if opt.json else text(result))
