"""Read machine formats only. Coordinates and differences in mm."""
import argparse
import csv
from itertools import combinations, zip_longest
from math import hypot
import os
from pathlib import Path

import pyembroidery as pe

EXTENSIONS = {".pes", ".dst", ".tbf", ".exp"}


def normalize(stitches):
    points = []
    blocks = jumps = 0
    start = True
    for x, y, code in stitches:
        command = code & pe.COMMAND_MASK
        if command == pe.END:
            break
        if command in (pe.NEEDLE_SET, pe.COLOR_CHANGE):
            start = True
        elif command == pe.JUMP:
            jumps += 1
        elif command == pe.STITCH:
            if start:
                blocks += 1
                start = False
            points.append((x, y, blocks))
    if not points:
        raise ValueError("no stitches")
    x0, y0 = (min(p[0] for p in points), min(p[1] for p in points))
    mm = [((x-x0)/10, (y-y0)/10, b) for x,y,b in points]
    return dict(width=max(p[0] for p in mm), height=max(p[1] for p in mm),
                stitches=len(mm), blocks=blocks, jumps=jumps), mm


def read(path):
    if path.suffix.lower() not in EXTENSIONS:
        raise ValueError("unsupported format")
    return normalize(pe.read(str(path)).stitches)


def difference(a, b):
    left, right = a[0], b[0]
    dw, dh = [round(abs(left[k]-right[k]), 6) for k in ("width","height")]
    reliable = dw <= .2 and dh <= .2 and left["blocks"] == right["blocks"]
    rows = []
    for i, (p,q) in enumerate(zip_longest(a[1],b[1]),1):
        if p is None or q is None:
            rows.append((i, "missing_left" if p is None else "missing_right", "", "", ""))
            continue
        dx,dy = (round(q[j]-p[j],6) for j in (0,1))
        rows.append((i, "same_block" if p[2]==q[2] else "different_block",
                     dx,dy,round(hypot(dx,dy),6)))
    within = sum(r[1]=="same_block" and r[4]<=.1 for r in rows)
    return dict(dw=dw,dh=dh,reliable=reliable,within_01=within,total=len(rows),
                missing=abs(len(a[1])-len(b[1])),match_pct=round(100*within/len(rows),4)),rows


def save(path, rows, fields=None):
    with path.open("w",encoding="utf-8",newline="") as f:
        w = csv.DictWriter(f,fieldnames=fields or rows[0])
        w.writeheader()
        w.writerows(rows)


def run(root, out):
    groups, files, pairs = {}, [], []
    for path in sorted(root.rglob("*")):
        if path.suffix.lower() not in EXTENSIONS or not path.is_file():
            continue
        key = path.stem.lower().split("-")[0]
        name = path.relative_to(root).as_posix()
        data = read(path)
        groups.setdefault(key,{})[name] = data
        files.append(dict(design=key,file=name,**data[0]))
    if not files:
        raise ValueError("no reference files")
    out.mkdir(parents=True,exist_ok=True)
    save(out/"files.csv",files)
    with (out/"stitches.csv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["pair","stitch","status","dx","dy","distance"])
        for key, group in groups.items():
            for (x,a),(y,b) in combinations(group.items(),2):
                summary, rows = difference(a,b)
                idx = len(pairs)+1
                pairs.append(dict(pair=idx,design=key,left=x,right=y,**summary))
                writer.writerows((idx,*r) for r in rows)
    if not pairs:
        raise ValueError("no same-design pairs")
    save(out/"pairs.csv",pairs)
    save(out/"reliable.csv",[p for p in pairs if p["reliable"]], pairs[0])
    save(out/"matched.csv",[p for p in pairs if p["reliable"] and
                            100*p["within_01"] >= 99*p["total"]], pairs[0])
    print(len(files),"files",len(pairs),"pairs",sum(p["reliable"] for p in pairs),"reliable")
    return pairs


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root",nargs="?",default=os.getenv("EMB_SAMPLES"),type=Path)
    parser.add_argument("--out",type=Path,default=Path("output/emb-reference"))
    args = parser.parse_args()
    if not args.root:
        parser.error("supply root or EMB_SAMPLES")
    run(args.root,args.out)
