"""Run each CLI batch via quiet.py. Independent cases, no shared DST origin."""
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from studio_core import execute, blank, svg, find_cli
from ink.export import export

ROOT = Path("output/corners499")
OUTER = [[10,25],[20,15],[30,15],[40,25],[30,35],[20,35]]
SHAPES = {
    "diamond":[(0,-1),(1,0),(0,1),(-1,0)],
    "circle":[(math.cos(i*math.pi/16),math.sin(i*math.pi/16)) for i in range(32)],
    "triangle":[(0,-1),(1,1),(-1,1)],
    "square":[(-1,-1),(1,-1),(1,1),(-1,1)],
    "concave":[(-1,-1),(1,-1),(1,0),(0,0),(0,1),(-1,1)],
}


def main_cases():
    for name, shape in SHAPES.items():
        for size in (5,10):
            for angle in (0,45,90):
                doc = execute(blank(),"add",kind="fill",color="#123456",points=OUTER,
                              params={"angle":angle,"max":4})
                doc["objects"][0]["hole"] = [[round(25+x*size/2,6) for x in p] for p in shape]
                yield f"{name}-{size}-{angle}",doc,{}


def cases():
    yield from main_cases()
    d = dict((k,d) for k,d,_ in main_cases())["diamond-10-0"]
    for name,attrs in [("no-base",{"fill_underlay":"false"}),
                       ("inset",{"fill_underlay_inset_mm":1}),
                       ("travel",{"running_stitch_length_mm":.5}),
                       ("path",{"underpath":"false","underlay_underpath":"false"}),
                       ("short",{"max_stitch_length_mm":1}),
                       ("pitch",{"row_spacing_mm":.25})]:
        yield name,d,attrs


def generate(item):
    name,doc,attrs = item
    folder = ROOT/name
    if (folder/"threads.txt").exists():
        return
    import re
    source = svg(doc).decode()
    for k,v in attrs.items():
        source = re.sub(f' inkstitch:{k}="[^"]+"',"",source)
        source = source.replace("<path ",f'<path inkstitch:{k}="{v}" ')
    src = ROOT/(name+".svg")
    src.write_text(source,encoding="utf8")
    export(src,folder,find_cli())
    print(name,flush=True)


def metrics(doc,raw):
    from collections import Counter
    from dst_audit import records
    from studio_geometry import inside, edges, edge_distance
    from route_audit import penetrates
    hole = doc["objects"][0]["hole"]
    pts = []
    depth = 0
    hits = []
    for n,k,a,b in records(raw):
        if k!="stitch":
            continue
        a,b = [tuple(25+x/10 for x in p) for p in (a,b)]
        pts.append(b)
        if a!=b and penetrates(a,b,hole):
            hits.append(n)
            # Depth within 0.005 mm by 1-Lipschitz distance to boundary.
            count = math.ceil(math.dist(a,b)*100)
            for i in range(count+1):
                p = tuple(x+(y-x)*i/count for x,y in zip(a,b))
                if inside(p,hole):
                    depth = max(depth,min(edge_distance(p,u,v) for u,v in edges(hole)))
    tips = max(min(math.dist(p,t) for p in pts) for t in (OUTER[0],OUTER[3]))
    return round(depth,4),round(tips,4),max(Counter(pts).values()),hits


def measure():
    from hole_detour import finish
    from sample_pack import package
    from io import BytesIO
    for name,doc,attrs in cases():
        src = ROOT/name
        if not (src/"threads.txt").exists():
            print(name,"missing")
            continue
        raw = (src/"design.dst").read_bytes()
        before = metrics(doc,raw)
        if attrs:
            print(name,before)
            continue
        dest = ROOT/"replay"/name
        dest.mkdir(parents=True,exist_ok=True)
        for f in ("design.dst","design.svg","threads.txt"):
            (dest/f).write_bytes((src/f).read_bytes())
        report = finish(doc,dest)
        try:
            package(doc,dest,BytesIO())
            status = "PASS"
        except ValueError as exc:
            status = report.get("detour_error",str(exc))
        after = metrics(doc,(dest/"design.dst").read_bytes())
        print(name,before[:3],after[:3],len(report["hole_blockers"]),status,flush=True)


if __name__=="__main__":
    ROOT.mkdir(parents=True,exist_ok=True)
    if sys.argv[1:] == ["--measure"]:
        measure()
        raise SystemExit
    jobs = list(cases())
    batch = int(sys.argv[1])
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(generate,jobs[batch*9:batch*9+9]))
