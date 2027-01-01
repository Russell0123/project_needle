import struct
from emb_contents import analyze, source, layout, best, windows, errors

groups,refs=analyze(source())
assert len(groups)==6 and sum(map(len,groups.values()))==15
for tag,g in groups.items():
    x,y=g["random1"],g["random3"]
    h,_=layout(x)
    i=h[19]+75
    assert x[:i]==y[:i] and x[i+8:]==y[i+8:] and x!=y
    assert all(len(z)==len(x) for z in g.values())
    for z in g.values():
        assert z[116:119]==b" 0 "
        assert z[h[20]:h[23]]==bytes.fromhex("030402050005020666050604020002")
        assert z[h[19]+44:h[19]+50]==b"Melco\0"
    for off in (8,h[19],h[11]+6,h[23]+4):
        bad=bytearray(x)
        bad[off]^=1
        try:
            layout(bad)
        except ValueError:
            continue
        raise AssertionError(off)
assert errors(refs["random1"],refs["random3"])[0]==0
for name,pts in refs.items():
    raw=b"abc"+b"".join(struct.pack("<hh",a,b) for a,b in pts)
    assert best(raw,pts)==len(pts) and windows(raw,pts)==len(pts)-2
    assert best(groups["base"][name],pts)<len(pts)*0.99
print("PASS 6 groups, 24 corrupt cases, 5 positive controls")
