"""Run with quiet.py for real Ink/Stitch. Replay needs no CLI."""
from pathlib import Path
import sys
from uuid import uuid4
from satin_params_check import probe
from studio_core import blank, execute, svg, find_cli
from dst_audit import records


def sample(name):
    pts = {
        "strip": [[10,23],[40,23],[10,27],[40,27]],
        "leaf": [[10,24],[25,21],[40,24],[10,26],[25,29],[40,26]],
        "bend": [[8,12],[31,12],[31,40],[8,17],[26,17],[26,40]],
        "square": [[15,15],[35,15],[35,35],[15,35]],
    }
    fill = name in ("square","hole")
    d = execute(blank(),"add",kind="fill" if fill else "satin",color="#123456",
                points=pts.get(name,pts["square"]),params={"base":False} if fill else {})
    if name=="hole":
        d["objects"][0]["hole"]=[[22,22],[28,22],[28,28],[22,28]]
    return d


def cases():
    for name in ("strip","leaf","square","hole"):
        for v in (0,.2,.5):
            yield name+str(v), name, {"pull_compensation_mm":v}
        if name in ("square","hole"):
            yield name+"expand",name,{"expand_mm":.5}
    for inset in (0,30):
        yield "bend"+str(inset),"bend",{"short_stitch_distance_mm":.5,"short_stitch_inset":inset}


def read(path):
    pts = [b for _,k,a,b in records(path.read_bytes()) if k=="stitch"]
    x,y = zip(*pts)
    inside = sum(abs(u)<30 and abs(v)<30 for u,v in pts) if path.stem.startswith("hole") else "-"
    print(path.stem,len(pts),min(x),max(x),min(y),max(y),inside,flush=True)
    return pts


def check():
    for name in ("strip","leaf","square"):
        doc = sample(name)
        on = execute(doc,"set",params={"pull_mm":.2})
        assert b'inkstitch:pull_compensation_mm="0.2"' in svg(on)
        assert execute(on,"set",params={"pull_mm":0}) == doc
        assert b"pull_compensation_mm" not in svg(doc)
    for width,split,allowed in ((9,0,True),(9.1,0,False),(9.1,7,True),
                                (19,7,True),(19.1,7,False)):
        try:
            execute(blank(),"add",kind="satin",color="#123456",
                    points=[[5,10],[35,10],[5,10+width],[35,10+width]],
                    params={"pull_mm":.5,"split_mm":split})
        except ValueError as err:
            assert not allowed and ("20 mm" if split else "10 mm") in str(err), err
        else:
            assert allowed, width
    try:
        execute(sample("hole"),"set",params={"pull_mm":.2})
    except ValueError as err:
        assert "孔洞" in str(err)
    else:
        raise AssertionError("hole")
    print("PASS options, width limits, hole")


def gui():
    from studio import Studio
    from unittest.mock import patch
    with patch("studio.tempfile.TemporaryDirectory") as tmp:
        tmp.return_value.name = "output"
        app = Studio()
    try:
        for name in ("strip","square"):
            app.update_doc(sample(name),0)
            app.vars["pull_mm"].set("0.2")
            assert app.apply()
            assert app.doc["objects"][0]["params"]["pull_mm"] == .2
            app.vars["pull_mm"].set("0")
            assert app.apply()
            assert "pull_mm" not in app.doc["objects"][0]["params"]
            print("PASS GUI",name)
    finally:
        app.pool.shutdown()
        app.destroy()


def run(root, replay):
    print("case stitches xmin xmax ymin ymax (0.1 mm) inside-hole")
    results = {}
    for key,name,params in cases():
        doc = sample(name)
        if name != "hole" and "pull_compensation_mm" in params:
            source = svg(execute(doc,"set",params={"pull_mm":params["pull_compensation_mm"]}))
        else:
            # Backend-only controls, including unsafe hole probes.
            attrs = "".join(f' inkstitch:{k}="{v}"' for k,v in params.items())
            source = svg(doc).replace(b"<path ",b"<path"+attrs.encode()+b" ")
        if not replay:
            probe(find_cli(),root/(key+".svg"),source)
        results[key] = read(root/(key+".dst"))
    for name,axis,limits in (("strip",1,[20,22,25]),("leaf",1,[40,42,45]),
                             ("square",0,[100,104,107])):
        for v,limit in zip((0,.2,.5),limits):
            coords = [p[axis] for p in results[name+str(v)]]
            assert (min(coords),max(coords)) == (-limit,limit), (name,v)
    for v in (0,.2,.5):
        assert any(abs(x)<30 and abs(y)<30 for x,y in results["hole"+str(v)]) == bool(v)
    assert results["bend0"] != results["bend30"]


if __name__=="__main__":
    check()
    if "--gui" in sys.argv:
        gui()
    else:
        root = Path(sys.argv[1]) if len(sys.argv)>1 else Path("output")/("pull-"+uuid4().hex)
        root.mkdir(parents=True,exist_ok=True)
        print(root,flush=True)
        run(root,len(sys.argv)>1)
