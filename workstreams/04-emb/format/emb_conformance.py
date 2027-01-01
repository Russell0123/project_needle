"""JSON contract for independent readers. Never writes EMB."""
import argparse
from copy import deepcopy
import json
from pathlib import Path


def box(x,y,w,h):
    return [[x,y],[x+w,y],[x+w,y+h],[x,y+h]]


def tatami(x,w,color):
    return dict(method="tatami",color=color,spacing_mm=.40,underlay=False,
                max_length_mm=4,angle_deg=0,outline=box(x,0,w,20),holes=[])


def design(width,height,estimate,*objects):
    return dict(width_mm=width,height_mm=height,object_count=len(objects),
                objects=list(objects),estimated_stitches=estimate)


def expected():
    navy = "#153D70"
    plain = tatami(0,30,navy)
    hole = deepcopy(plain)
    hole["holes"] = [box(10,6,10,8)]
    satin = dict(method="satin",color=navy,spacing_mm=.40,underlay=False,
                 rails=[[[0,0],[30,0]],[[0,4],[30,4]]])
    return {
        "rectangle":design(30,20,400,plain),
        "two_colors":design(30,20,400,tatami(0,15,navy),tatami(15,15,"#C04B24")),
        "hole":design(30,20,360,hole),
        "satin":design(30,4,150,satin),
    }


def compare(case, actual):
    """Return all differences. The caller supplies normalized mm values."""
    errors = []

    def visit(want,got,path):
        if isinstance(want,dict) and isinstance(got,dict):
            for k in sorted(want.keys() | got.keys()):
                if k not in want or k not in got:
                    errors.append(f"{path}.{k}: unexpected or missing")
                else:
                    visit(want[k],got[k],f"{path}.{k}")
        elif isinstance(want,list) and isinstance(got,list):
            if len(want)!=len(got):
                errors.append(f"{path}: wrong list length")
            for i,(a,b) in enumerate(zip(want,got)):
                visit(a,b,f"{path}[{i}]")
        elif isinstance(want,(dict,list)) or isinstance(got,(dict,list)) or (
            isinstance(want,bool)!=isinstance(got,bool) or want!=got
        ):
            errors.append(f"{path}: expected {want!r}, got {got!r}")

    visit(expected()[case],actual,case)
    return errors


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("case",choices=expected())
    parser.add_argument("readback",nargs="?",type=Path)
    args = parser.parse_args()
    if args.readback is None:
        print(json.dumps(expected()[args.case],indent=2))
    else:
        errors = compare(args.case,json.loads(args.readback.read_text(encoding="utf-8-sig")))
        print("\n".join(errors) or "PASS")
        raise SystemExit(bool(errors))
