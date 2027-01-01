import csv
from emb_inventory import Path, source, inventory, contents, streams, samples

root = source()
rows = list(inventory(root))
with Path(__file__).with_name("inventory.csv").open(encoding="utf8") as f:
    assert list(csv.DictReader(f)) == [{k:str(v) for k,v in r.items()} for r in rows]
assert len(rows)==15 and all(len(r["design_sha256"])==64 for r in rows)
for p, refs in samples(root):
    assert {".dst",".tbf"} <= {q.suffix.lower() for q in refs}
    data = streams(p.read_bytes())["Contents"]
    try:
        contents(bytes([data[0]^1])+data[1:])
    except ValueError:
        continue
    raise AssertionError("bad length accepted")
print("PASS 15 inventory, pairs, corrupt lengths")
