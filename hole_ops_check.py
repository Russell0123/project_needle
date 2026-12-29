"""Run offline, or use quiet.py with --dst to compare against d2e4111."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from hole_ops import pick
from outline import near, rings
from studio_core import blank, execute, render, svg, validate
from studio_geometry import holes


def box(x, y, size=4):
    return [[x, y], [x+size, y], [x+size, y+size], [x, y+size]]


def obj(doc):
    return doc["objects"][0]


def refused(doc, op, text, **args):
    try:
        execute(doc, op, **args)
    except ValueError as exc:
        assert text in str(exc), exc
        return str(exc)
    else:
        raise AssertionError((op, args))


def traced(lines, loops):
    """外圍排第一，每一圈剛好描一次；起點可換，點和前後順序不可變。"""
    def turns(loop):
        return sorted(loop[k:] + loop[:k] for k in range(len(loop)))
    return turns(lines[0][:-1]) == turns(loops[0]) and sorted(turns(x[:-1]) for x in lines) == sorted(map(turns, loops))


def crossings(lines, boxes):
    """圈與圈之間的直線，有幾條穿過方形的洞；獨立取點計算，沿著邊走不算。"""
    count = 0
    for one, two in zip(lines, lines[1:]):
        path = [[p + (q-p)*k/2000 for p, q in zip(one[-1], two[0])] for k in range(2001)]
        count += any(x[0]+.01 < p < x[2]-.01 and x[1]+.01 < q < x[3]-.01
                     for x in ([*b[0], *b[2]] for b in boxes) for p, q in path)
    return count


def by_number(obj):
    """原本的做法：照洞的編號描。用來確認例子真的會橫越。"""
    lines = []
    for loop in [obj["points"], *holes(obj)]:
        loop = near(loop, lines[-1][-1]) if lines else loop
        lines.append(loop + loop[:1])
    return lines


def outlines():
    base = execute(blank(), "add", kind="fill", points=box(1, 1, 48), color="#112233")
    grid = [box(6 + 14*x, 6 + 14*y, 8) for y in range(3) for x in range(3)]
    row = [[[x, y], [x+6, y], [x+6, y+h], [x, y+h]] for x, y, h in ((8, 6, 12), (20, 10, 34), (34, 20, 12))]
    for name, loops in (("九宮格", grid), ("一排三洞", row)):
        shape = obj(execute(base, "holes", holes=loops))
        assert crossings(by_number(shape), loops), f"{name}：舊做法應該會橫越，例子才有用"
        lines = rings(shape, True)
        assert traced(lines, [shape["points"], *loops]) and not crossings(lines, loops), name
    # 沒有洞、一個洞、怎麼走都會橫越：和原本完全相同
    tall = [[[x, y], [x+6, y], [x+6, y+h], [x, y+h]] for x, y, h in ((8, 20, 12), (20, 4, 40), (34, 20, 12))]
    for loops in ([], [box(32, 32)], [box(5, 5)], tall):
        shape = obj(execute(base, "holes", holes=loops))
        assert rings(shape, True) == by_number(shape), loops
        assert rings(shape) == by_number(obj(base))
    assert crossings(by_number(shape), tall)
    print("PASS outlines never cross holes")


def check():
    base = execute(blank(), "add", kind="fill", points=box(1, 1, 48), color="#112233")
    a, b, c = box(32, 32), box(18, 18), box(5, 5)
    single = execute(base, "hole", points=a)
    assert single == execute(base, "add_hole", points=a)
    assert execute(single, "hole", points=[]) == base
    assert execute(single, "delete_hole", hole=1) == base
    assert execute(single, "node", node=0, point=[31, 32], hole=True)["objects"][0]["hole"][0] == [31, 32]
    two = execute(single, "add_hole", points=b)
    assert execute(two, "delete_hole", hole=2) == single
    doc = execute(two, "add_hole", points=c)
    assert doc["version"] == 3 and holes(obj(doc)) == [a, b, c]
    snapshot = json.dumps(doc, indent=2)
    history = [doc]
    deleted = execute(doc, "delete_hole", hole=2)
    assert holes(obj(deleted)) == [a, c]
    restored = history.pop()
    assert json.dumps(restored, indent=2) == snapshot
    for design in (base, single, deleted, restored):
        with tempfile.TemporaryFile(mode="w+", encoding="utf8") as f:
            json.dump(design, f, indent=2)
            f.seek(0)
            assert validate(json.load(f)) == design
    refused(doc, "delete_hole", "選取", hole=0)
    refused(doc, "hole", "指定", points=[])
    refused(doc, "add_hole", "3 點", points=a[:2])
    full = base
    for i in range(20):
        full = execute(full, "add_hole", points=box(3+8*(i%5), 3+8*(i//5)))
    assert len(holes(obj(full))) == 20
    assert refused(full, "add_hole", "最多 20 個洞", points=box(3, 40)) == "最多 20 個洞"
    print("PASS add/delete, snapshot, storage, 20 limit")
    moved = execute(doc, "node", hole=2, node=1, point=[23, 18])
    assert holes(obj(moved)) == [a, [b[0], [23, 18], *b[2:]], c]
    more = execute(doc, "insert", hole=2, pos=3.5)
    assert holes(obj(more)) == [a, b+[[18, 20]], c]
    assert execute(more, "remove", hole=2, node=4) == doc
    less = execute(doc, "remove", hole=3, node=1)
    assert holes(obj(less)) == [a, b, [c[0], *c[2:]]]
    refused(less, "remove", "最少要留 3 點", hole=3, node=0)
    for op in ("node", "insert", "remove"):
        refused(doc, op, "選取", hole=4, node=0, pos=.5, point=[0, 0])
    assert json.dumps(doc, indent=2) == snapshot
    print("PASS targeted move/insert/remove")
    assert pick(obj(base), [8, 8], 1) is None
    assert pick(obj(single), [34, 34], 0) == 1
    assert pick(obj(doc), [20, 20], 0) == 2
    assert pick(obj(doc), [4.5, 7], .5) == 3
    assert pick(obj(doc), [4.5, 7], .49) is None
    assert pick(obj(doc), [12, 12], 12) == 3
    lines = rings(obj(doc), True)
    assert traced(lines, [obj(doc)["points"], a, b, c]) and not crossings(lines, [a, b, c])
    assert all(line[0] == line[-1] for line in lines)
    print("PASS pick and chained outlines")


def legacy(dst):
    source = subprocess.check_output(["git", "show", "d2e4111:studio_core.py"])
    old = {"__name__": "baseline", "__file__": str(Path("studio_core.py").resolve())}
    exec(compile(source, "baseline", "exec"), old)
    count = 0
    for name in subprocess.check_output(["git", "ls-files", "*.json"]).decode().splitlines():
        doc = json.loads(Path(name).read_text("utf-8-sig"))
        if not isinstance(doc, dict) or doc.get("version") != 2 or not doc.get("objects"):
            continue
        assert json.dumps(old["validate"](doc), indent=2) == json.dumps(validate(doc), indent=2), name
        assert old["svg"](doc) == svg(doc), name
        if dst:
            with tempfile.TemporaryDirectory() as root:
                a, b = Path(root)/"old", Path(root)/"new"
                old["render"](doc, a)
                render(doc, b)
                assert (a/"design.dst").read_bytes() == (b/"design.dst").read_bytes(), name
        count += 1
    assert count >= 37, count
    print("PASS legacy", count, "JSON SVG", "DST" if dst else "")


if __name__ == "__main__":
    check()
    outlines()
    legacy("--dst" in sys.argv)
