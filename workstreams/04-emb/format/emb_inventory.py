"""Inventory the flat, small CFB sample files. No design payload decoding."""
import csv, hashlib, json, os, struct, sys, zlib
from pathlib import Path


def streams(blob):
    def uint(data, off):
        return struct.unpack_from("<I", data, off)[0]

    def words(data):
        return [x[0] for x in struct.iter_unpack("<I", data)]

    if blob[:8] != bytes.fromhex("d0cf11e0a1b11ae1") or uint(blob,44)>109:
        raise ValueError("Unsupported CFB")
    size = 1 << blob[30]
    if size not in (512,4096) or blob[32]!=6:
        raise ValueError("Sector size")
    def sector(i):
        return blob[(i+1)*size:(i+2)*size]

    fat = words(b"".join(sector(i) for i in words(blob[76:512])[:uint(blob,44)]))
    def chain(i, table=fat, get=sector):
        seen, data = set(), bytearray()
        while i != 0xfffffffe:
            if i in seen or i >= len(table):
                raise ValueError("Invalid chain")
            seen.add(i)
            part = get(i)
            if not part:
                raise ValueError("Missing sector")
            data.extend(part)
            i = table[i]
        return bytes(data)

    directory = chain(uint(blob,48))
    mini = words(chain(uint(blob,60))) if uint(blob,64) else []
    pool = chain(uint(directory,116))[:uint(directory,120)]
    result = {}
    for i in range(128,len(directory),128):
        d = directory[i:i+128]
        if d[66]!=2:
            continue
        name = d[:d[64]-2].decode("utf-16le")
        start,n = uint(d,116),uint(d,120)
        raw = (chain(start,mini,lambda j:pool[64*j:64*j+64])
               if n<uint(blob,56) else chain(start))
        if len(raw)<n or name in result:
            raise ValueError(name)
        result[name]=raw[:n]
    return result


def contents(data):
    n = struct.unpack_from("<I", data)[0]
    dec = zlib.decompressobj()
    raw = dec.decompress(data[4:], 16777217)
    if not dec.eof or dec.unused_data or len(raw)!=n or n>16777216:
        raise ValueError((n,len(raw),len(dec.unused_data)))
    return raw


def samples(root):
    files = sorted(p for p in root.rglob("*") if p.is_file())
    for p in files:
        if p.suffix.lower()==".emb":
            design = p.stem.lower().split("-")[0]
            yield p, [q for q in files if q.stem.lower().split("-")[0]==design
                      and q.suffix.lower()!=".emb"]


def inventory(root):
    for p, refs in samples(root):
        s=streams(p.read_bytes())
        d=s.get("DesignDocument")
        yield dict(file=p.relative_to(root).as_posix(),
                   version_tag=p.stem.split("-")[2:][0] if p.stem.count("-")>=2 else "unspecified",
                   aux_hex=s.get("AUX_INFO",b"").hex(),
                   streams=json.dumps({k:len(v) for k,v in s.items()},ensure_ascii=False),
                   contents_bytes=len(contents(s["Contents"])) if "Contents" in s else "",
                   design_bytes=len(d) if d is not None else "",
                   design_sha256=hashlib.sha256(d).hexdigest() if d is not None else "",
                   references=";".join(q.relative_to(root).as_posix() for q in refs))


def source():
    return Path(sys.argv[1] if len(sys.argv)>1 else os.environ["EMB_SAMPLES"])


if __name__=="__main__":
    rows=list(inventory(source()))
    with Path(__file__).with_name("inventory.csv").open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows))
