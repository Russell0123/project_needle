"""Synthetic rail pairs, backend probe and independent DST measurements."""
import argparse
from statistics import median
import math
from pathlib import Path
from uuid import uuid4

from satin_params_check import probe
from studio_core import find_cli, blank, execute, svg
from studio_geometry import pair_rungs
from dst_audit import records


def extend(a, b):
    return [[round(x + .35*(x-y), 5) for x, y in zip(p, q)]
            for p, q in ((a, b), (b, a))]


def shapes():
    for n in [0, 1, 2, 3, 5, 8, 20]:
        lines = [extend([x-0.5, 23], [x+0.5, 27])
                 for x in (5+40*(i+1)/(n+1) for i in range(n))]
        yield f"count{n}", [[5,23],[45,23]], [[5,27],[45,27]], lines
    for name, a, b in [
        ("S", [[6,21],[14,15],[25,22],[34,29],[44,23]],
              [[6,25],[16,19],[23,26],[36,33],[44,27]]),
        ("L", [[8,12],[31,12],[31,40]], [[8,17],[26,17],[26,40]]),
        ("O", *[[[round(25+r*math.cos(i*math.pi/8),5),
                  round(25+r*math.sin(i*math.pi/8),5)] for i in range(17)] for r in (12,8)]),
    ]:
        yield name+"0", a, b, []
        yield name+"1", a, b, [extend(p,q) for p,q in zip(a[1:-1], b[1:-1])]
        # Extra controls deliberately offset along one rail, not redundant
        # with Ink/Stitch's automatic matching of corresponding vertices.
        def at(rail, t):
            i = int(t)
            return [x+(y-x)*(t-i) for x,y in zip(rail[i],rail[i+1])]
        lines = [extend(at(a,i+.45), at(b,i+.60)) for i in range(len(a)-1)]
        yield name+"2", a, b, lines


def design(a,b,lines):
    d = execute(blank(), "add", kind="satin", points=a+b, color="#123456")
    return execute(d, "rungs", lines=lines)


def validate():
    _,a,b,_ = next(shapes())
    line = [[25,21],[25,29]]
    for lines, reason in [([line[::-1]], "顛倒"), ([[[25,21],[25,24]]], "兩側"),
                          ([line, [[24,21],[26,29]]], "交叉")]:
        try:
            design(a,b,lines)
        except ValueError as e:
            assert f"第 {len(lines)} 條" in str(e) and reason in str(e), e
        else:
            raise AssertionError(reason)
    for name,a,b,lines in shapes():
        doc = design(a,b,lines)
        pairs = pair_rungs(doc["objects"][0])
        assert len(pairs) == len(a)-(a[0]==a[-1])
        assert svg(design(a,b,pairs)).count(b" M ") >= len(pairs)


def gui():
    from unittest.mock import patch
    from studio import Studio
    import json
    with patch("studio.tempfile.TemporaryDirectory") as tmp:
        tmp.return_value.name = "output"
        app = Studio()
    try:
        for name in ("auto","fixed","tilted","wide"):
            src = Path("example/rungs")/name/"project.json"
            app.update_doc(json.loads(src.read_bytes()),2)
            out = Path("output")/(uuid4().hex+".json")
            assert app.write(out)
            assert out.read_bytes() == src.read_bytes(), name
            out.unlink()
        _,a,b,_ = next(shapes())
        app.update_doc(design(a,b,[]),0)
        app.update()
        def current():
            return app.doc["objects"][0].get("rungs",[])
        for i in range(20):
            app.buttons["加一條"].invoke()
            assert len(current()) == i+1
        old = current()
        app.buttons["刪除此條"].invoke()
        assert current() == old[1:]
        app.buttons["改用每一對（取代現有）"].invoke()
        app.update()
        assert len(current()) == 2
        for k in (0,1):
            x,y = current()[0][k]
            for event,dx in zip(("<Motion>","<Button-1>","<B1-Motion>","<ButtonRelease-1>"),(0,0,1,1)):
                px,py = app.screen(x+dx,y)
                app.c.event_generate(event,x=round(px),y=round(py))
                app.update()
            assert abs(current()[0][k][0]-x-1)<.15, current()
        print("PASS legacy JSON, add/delete/pairs/drag both")
    finally:
        app.pool.shutdown()
        app.destroy()


def measure(path, targets, center):
    rows = list(records(path.read_bytes()))
    strokes = [(i,a,b) for i,k,a,b in rows if k=="stitch" and math.dist(a,b)>=20]
    # Use the same physical neighbourhood before and after editing.
    angles = []
    for line in targets:
        target = [(sum(axis)/2-c)*10 for axis,c in zip(zip(*line),center)]
        def distance(step):
            _,a,b = step
            return math.dist(target, [(x+y)/2 for x,y in zip(a,b)])
        near = sorted(strokes,key=distance)[:5]
        angles.append([math.degrees(math.atan2(v-y,u-x)) % 180
                       for _,(x,y),(u,v) in near])
    spacing = [math.dist(a,c)/10 for (i,a,_),(j,_,c) in zip(strokes,strokes[1:])
               if j==i+1]
    return (sum(k=="stitch" for _,k,_,_ in rows), angles,
            round(min(spacing),3),round(max(spacing),3))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--tilted", type=Path)
    parser.add_argument("--gui", action="store_true")
    args = parser.parse_args()
    validate()
    if args.gui:
        gui()
        raise SystemExit
    folder = args.replay or Path.cwd()/"output"/("rungs-"+uuid4().hex)
    folder.mkdir(parents=True, exist_ok=True)
    print(folder, flush=True)
    results = {}
    controls = {n[0]:lines for n,a,b,lines in shapes() if n in ("S2","L2","O2")}
    for name,a,b,lines in shapes():
        if not args.replay:
            probe(find_cli(), folder/(name+".svg"), svg(design(a,b,lines)))
        root = args.tilted if args.tilted and name in ("S2","L2","O2") else folder
        center = [(min(axis)+max(axis))/2 for axis in zip(*(a+b))]
        row = measure(root/(name+".dst"),controls.get(name[0],lines),center)
        results[name] = row
        print(name,row[0],row[2:],flush=True)
    for name, row in results.items():
        if name.startswith("count") and name!="count0":
            assert row[0] != results["count0"][0] and row[3] > .5
    for letter in "SLO":
        assert results[letter+"0"] != results[letter+"2"]

        before,after = [results[letter+i][1] for i in "02"]
        turns = [round(abs(median((y-x+90)%180-90 for x in a for y in b)),2)
                 for a,b in zip(before,after)]
        print(letter,"turns (degrees)",turns)
        assert len(turns)==len(controls[letter]) and max(turns)>3
