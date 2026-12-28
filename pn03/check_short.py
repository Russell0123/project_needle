"""Read actual DST penetrations independently, plus a grid sweep."""
import math
import tempfile
from pathlib import Path

import pyembroidery as emb
from needle import export, split


def audit():
    obj = dict(id="tiny", color="#123456", kind="run",
               points=[[25, 25], [25.4, 25.4]], step=0.2)
    with tempfile.TemporaryDirectory() as tmp:
        export(dict(version=1, units="mm", objects=[obj]), Path(tmp))
        pattern = emb.read_dst(str(Path(tmp) / "design.dst"))
    points = [(x, y) for x, y, c in pattern.stitches if c == emb.STITCH]
    longest = max(map(math.dist, points, points[1:])) / 10
    print("DST grid", points, "max mm", longest)
    assert points[0] == (0, 0) and points[-1] == (4, 4)
    assert longest <= obj["step"]
    count = 0
    for dx in range(-18, 19):
        for dy in range(-18, 19):
            for limit in (2, 2.1, 3, 5, 10, 20, 25, 30, 50):
                for start in ((0, 0), (-1, 1), (1, 0), (0, -1)):
                    end = (start[0] + dx, start[1] + dy)
                    path = [start, *split(start, end, limit)]
                    assert path[-1] == end
                    assert all(0 < math.dist(a, b) <= limit
                               for a, b in zip(path, path[1:]))
                    count += 1
    print("PASS grid", count)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    audit()
