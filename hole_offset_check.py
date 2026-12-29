"""#581 synthetic cases only. No machine files from simulated points."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from itertools import product
from math import ceil, dist
from pathlib import Path
import argparse
import csv

from dst_audit import records
from hole_corners_check import ROOT, main_cases, metrics
from hole_detour import ring
from ink.export import export
from route_audit import interior, penetrates
from studio_core import find_cli, svg
from studio_geometry import edges, edge_distance

OUT = Path("output/corners581")
CASES = {n:d for n,d,_ in main_cases()}


def probe(name, inset, outside):
    folder = OUT / f"{name}-{inset}-{int(outside)}"
    attrs = f' inkstitch:fill_underlay_inset_mm="{inset/10}"'
    if outside:
        attrs += ' inkstitch:underpath="false" inkstitch:underlay_underpath="false"'
    source = svg(CASES[name]).replace(b"<path ", b"<path"+attrs.encode()+b" ")
    if not (folder/"threads.txt").exists():
        src = folder.with_suffix(".svg")
        src.write_bytes(source)
        export(src,folder,find_cli())
    assert (folder/"design.svg").read_bytes()==source
    return (folder/"design.dst").read_bytes()


def gap(hole, lines):
    # Maximum edge-to-thread distance. All layers included, not visual coverage.
    near = [(a,b) for a,b in lines if a!=b and
            all(min(x,y)<=65 and max(x,y)>=-65 for x,y in zip(a,b))]
    worst = 0
    for a,b in edges(hole):
        n = ceil(dist(a,b)/2)
        for i in range(n):
            p = tuple(x+(y-x)*i/n for x,y in zip(a,b))
            worst = max(worst,min(edge_distance(p,u,v) for u,v in near))
    return round(worst/10,3)


def simulate(name,raw):
    obj = CASES[name]["objects"][0]
    hole = ring(obj["hole"])
    outer = ring(obj["points"])
    limit = obj["params"]["max"]*10
    events = list(records(raw))
    original = [(a,b) for _,kind,a,b in events if kind=="stitch"]

    @lru_cache(None)
    def unsafe(p):
        return interior(p,hole)

    @lru_cache(None)
    def crosses(a,b):
        return penetrates(a,b,hole)

    def around(p,r):
        x,y = map(round,p)
        return product(range(x-r,x+r+1),range(y-r,y+r+1))

    def usable(p):
        return not unsafe(p) and interior(p,outer)

    # Only shift an interior needle between consecutive ordinary stitches.
    shifted = {}
    for i,(_,k,a,b) in enumerate(events[:-1]):
        if k=="stitch" and events[i+1][1]=="stitch" and unsafe(b):
            options = []
            for radius in (2,5):
                options = [p for p in around(b,radius) if dist(p,b)<=radius and usable(p)]
                if options:
                    break
            if options:
                c = events[i+1][3]
                shifted[i] = min(options,key=lambda p: (dist(p,b),dist(a,p)+dist(p,c),p))

    tips = {p for v in hole for p in around(v,1) if usable(p)}
    # A turn directly at a corner can create a tiny stitch. Try nudging
    # one endpoint instead, checking the neighbouring stitch as well.
    for i in range(1,len(events)-1):
        _,k,a,b = events[i]
        if k!="stitch":
            continue
        a,b = shifted.get(i-1,a),shifted.get(i,b)
        if not crosses(a,b):
            continue
        choices = []
        for j,u,v in ((i-1, shifted.get(i-2,events[i-1][2]),b),
                      (i,a,shifted.get(i+1,events[i+1][3]))):
            if events[j][1]!="stitch" or events[j+1][1]!="stitch":
                continue
            old = events[j][3]
            for p in around(old,2):
                if dist(old,p)>2 or min(dist(p,u),dist(p,v))<3:
                    continue
                if usable(p) and not crosses(u,p) and not crosses(p,v):
                    choices.append((dist(p,old),j,p))
        if choices:
            _,j,p = min(choices)
            shifted[j] = p
    lines = []
    turns = cuts = splits = 0
    for i,(_,k,a,b) in enumerate(events):
        if k!="stitch":
            continue
        a,b = shifted.get(i-1,a),shifted.get(i,b)
        if crosses(a,b) or dist(a,b)>limit:
            # One external turn or split an overlong quantized stitch in two.
            mid = tuple((x+y)/2 for x,y in zip(a,b))
            crossing = crosses(a,b)
            candidates = tips.union(around(mid,4)) if crossing else set(around(mid,1))
            choices = []
            for p in candidates:
                lengths = dist(a,p),dist(p,b)
                if min(lengths)<3 or max(lengths)>limit or sum(lengths)>dist(a,b)+10:
                    continue
                if usable(p) and not crosses(a,p) and not crosses(p,b):
                    choices.append((sum(lengths),max(lengths),p))
            if choices:
                p = min(choices)[2]
                lines.extend([(a,p),(p,b)])
                turns += int(crossing)
                splits += int(not crossing)
                continue
            cuts += int(crossing)  # unresolved; never assume a jump trims
        lines.append((a,b))
    def hits(seq):
        return sum(unsafe(b) or crosses(a,b) for a,b in seq)
    def longest(seq):
        return round(max(dist(a,b) for a,b in seq)/10,4)
    polygon = [tuple(map(float,p)) for p in hole]
    def depth(seq):
        maximum = 0
        for a,b in seq:
            if not crosses(a,b) and not unsafe(b):
                continue
            n = max(1,ceil(dist(a,b)*10))
            for i in range(n+1):
                p = tuple(x+(y-x)*i/n for x,y in zip(a,b))
                if interior(p,polygon):
                    maximum = max(maximum,min(edge_distance(p,u,v) for u,v in edges(polygon)))
        return round(maximum/10,4)
    return dict(case=name,raw_hits=hits(original),hits=hits(lines),shift=len(shifted),
                move_mm=round(max((dist(p,events[i][3]) for i,p in shifted.items()),default=0)/10,3),
                turns=turns,unresolved=cuts,splits=splits,raw_max=longest(original),
                max_mm=longest(lines),gap_before=gap(polygon,original),gap_after=gap(polygon,lines),
                stack=max(Counter(b for _,b in lines).values()),raw_depth=depth(original),
                depth=depth(lines),jumps=sum(k=="jump" and crosses(a,b) and any(
                    ev[1]=="stitch" for ev in events[:i-1]) for i,k,a,b in events),
                tip_mm=metrics(CASES[name],raw)[1])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scan",action="store_true")
    parser.add_argument("--matrix",type=int,choices=range(11))
    parser.add_argument("--outside",action="store_true")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True,parents=True)
    if args.scan:
        jobs = [("diamond-10-0",i,j) for i in range(11) for j in (False,True)]
        label = "scan"
    elif args.matrix is not None:
        jobs = [(n,args.matrix,args.outside) for n in CASES]
        label = f"matrix-{args.matrix}-{int(args.outside)}"
    else:
        jobs = [(n,None,False) for n in CASES]
        label = "baseline"

    def run(job):
        name,inset,outside = job
        raw = (ROOT/name/"design.dst").read_bytes() if inset is None else probe(*job)
        row = simulate(name,raw)
        if inset is None:
            base = row["gap_before"]
        else:
            old = (ROOT/name/"design.dst").read_bytes()
            poly = [tuple(map(float,p)) for p in ring(CASES[name]["objects"][0]["hole"])]
            base = gap(poly,[(a,b) for _,k,a,b in records(old) if k=="stitch"])
        return dict(inset=inset,outside=outside,raw_gap_delta=round(row["gap_before"]-base,3),
                    gap_delta=round(row["gap_after"]-base,3),**row)

    with ThreadPoolExecutor(3) as pool, (OUT/(label+".csv")).open("w",newline="") as f:
        for i,row in enumerate(pool.map(run,jobs)):
            if not i:
                writer = csv.DictWriter(f,fieldnames=row.keys())
                writer.writeheader()
            writer.writerow(row)
            f.flush()
            print(*row.values(),flush=True)
    with (OUT/(label+".csv")).open() as f:
        rows = list(csv.DictReader(f))
    ok = [r for r in rows if not int(r["hits"]) and not int(r["jumps"])
          and float(r["max_mm"])<=4 and float(r["gap_delta"])<=0]
    print("geometry candidates (not approval)",len(ok),"/",len(rows))
    if args.scan:
        for outside in ("False","True"):
            native = [int(r["inset"])/10 for r in rows if r["outside"]==outside
                      and not int(r["raw_hits"]) and not int(r["jumps"])
                      and float(r["raw_max"])<=4 and float(r["raw_gap_delta"])<=0]
            print("outside",outside,"native minimum mm",min(native,default=None))
            good = [int(r["inset"])/10 for r in ok if r["outside"]==outside]
            print("outside",outside,"minimum with simulated reroute mm",min(good,default=None))


if __name__=="__main__":
    main()
