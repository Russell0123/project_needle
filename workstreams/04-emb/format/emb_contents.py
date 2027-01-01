"""Structural checks and reference comparisons, offsets in inflated Contents."""
from datetime import datetime, timedelta
import math
import struct
import pyembroidery as pe
from emb_inventory import samples, streams, contents, source


def record(data, i, end, depth=0):
    if depth>40 or i+12>end:
        raise ValueError("record bounds")
    key, kind, count = struct.unpack_from("<6sHI",data,i)
    i += 12
    if kind==6:
        for _ in range(count):
            i=record(data,i,end,depth+1)
    elif kind in (1,2,3,4,5):
        i += count*(0,4,4,8,1,2)[kind]
    else:
        raise ValueError("unknown type")
    if i>end:
        raise ValueError("record overflow")
    return i


def layout(x):
    h=struct.unpack_from("<29I",x)
    if not (h[:3]==(0x193866de,116,len(x)) and h[3]==h[4]
            and h[6]==116 and h[9]==116+h[7] and h[19]==h[9]+h[10]
            and h[11]==h[19]+531 and h[20]==h[11]+h[12]
            and h[23]==h[20]+h[21] and h[14]==h[17]
            and h[14]+h[15]<=len(x)):
        raise ValueError("header")
    for start,end in [(h[19],h[11]),(h[23]+4,h[14])]:
        if int.from_bytes(x[start:start+4],"little")!=end-start-4 or record(x,start+4,end)!=end:
            raise ValueError("tree")
    count=x[h[11]]
    if h[12]!=1+9*count+30 or any(struct.unpack_from("<I",x,h[11]+6+9*i)[0]!=i for i in range(count)):
        raise ValueError("index table")
    start=h[19]+75
    timestamp=datetime(1601,1,1)+timedelta(microseconds=int.from_bytes(x[start:start+8],"little")//10)
    return h,timestamp


def stitches(p):
    return [(round(a),round(b)) for a,b,c in pe.read(str(p)).stitches if c&255==pe.STITCH]


def errors(a,b):
    if len(a)!=len(b) or not a:
        raise ValueError("not paired")
    d=[math.dist(u,v)/10 for u,v in zip(a,b)]
    return sum(v<=0.1 for v in d),max(d)


def windows(x, pts):
    # Count exact contiguous runs of three absolute stitch pairs in decimillimetres.
    return sum(any(struct.pack("<"+fmt*6,*(z for a,b in pts[i:i+3] for z in (a,sign*b))) in x
                   for fmt in ("h","i") for sign in (1,-1)) for i in range(len(pts)-2))


def best(x,pts):
    """Best aligned hit count over all byte starts, int16/int32 LE, both Y signs."""
    high=0
    for fmt in ("<hh","<ii"):
        size=struct.calcsize(fmt)
        for sign in (1,-1):
            hits={}
            for i,(a,b) in enumerate(pts):
                for dx,dy in ((0,0),(1,0),(-1,0),(0,1),(0,-1)):
                    pattern=struct.pack(fmt,a+dx,sign*(b+dy))
                    pos=x.find(pattern,i*size)
                    while pos>=0:
                        start=pos-i*size
                        if start+size*len(pts)>len(x):
                            break
                        hits[start]=hits.get(start,0)+1
                        pos=x.find(pattern,pos+1)
            high=max(high,max(hits.values(),default=0))
    return high


def trees(data, start, end):
    """Candidate length-framed trees, no interpretation of opaque gaps."""
    i=start
    while i+16<=end:
        stop=i+4+struct.unpack_from("<I",data,i)[0]
        if i+16<=stop<=end:
            try:
                if record(data,i+4,stop)==stop:
                    yield (i,stop)
                    i=stop
                    continue
            except ValueError:
                pass
        i+=1


def analyze(root):
    groups, refs = {}, {}
    for p, files in samples(root):
        name=p.stem.lower().split("-")[0]
        s=streams(p.read_bytes())
        x=contents(s["Contents"])
        h,t=layout(x)
        split=h[14]+h[15]
        print("candidate spans",list(trees(x,h[14],split)),list(trees(x,split,len(x))))
        if s["AUX_INFO"][5:9]!=x[12:16]:
            raise ValueError("AUX")
        tag=p.stem.lower().partition("wilcom")[2] or "base"
        groups.setdefault(tag,{})[name]=x
        if name not in refs:
            pair={q.suffix.lower():stitches(q) for q in files
                  if q.stem.lower()==name+"-wilcom" and q.suffix.lower() in (".dst",".tbf")}
            refs[name]=pair[".dst"]
            a,b=refs[name],pair[".tbf"]
            print(name,len(a),len(b),errors(a[1:] if len(a)==len(b)+1 and a[0]==(0,0) else a,b))
        pts=refs[name]
        print(tag,len(x),t,"triples",windows(x,pts),"best",best(x,pts),
              best(x,pts[1:]) if name=="spiralbox" else "")
    for tag,g in groups.items():
        dif=[i for i,(a,b) in enumerate(zip(g["random1"],g["random3"])) if a!=b]
        print(tag,"1 vs 3",dif,"all",sum(len(set(v))>1 for v in zip(*g.values())))
    print("DST 1 vs 3",errors(refs["random1"],refs["random3"]))
    return groups,refs


if __name__=="__main__":
    analyze(source())
