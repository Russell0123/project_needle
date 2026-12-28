"""Fixture-only independent DST audit. No embroidery library imports."""

import csv
import re
import sys
import subprocess
import tempfile
from pathlib import Path
from export import export, convert

root = Path(__file__).resolve().parents[1]
colors = ["#143a52", "#f4a137", "#168578"]
boxes = [(-250, -250, 250, 250), (50, -180, 160, -70), (-210, -110, 210, 140)]


def read(path):
    data = path.read_bytes()
    assert len(data) > 515 and (len(data) - 512) % 3 == 0
    assert data[-3:] == bytes.fromhex("0000f3")
    blocks = [[]]
    x = y = 0
    # Each bit contributes a signed distance in 0.1 mm.
    for offset in range(512, len(data) - 3, 3):
        a, b, c = data[offset : offset + 3]
        if (a, b, c) == (0, 0, 195):
            blocks.append([])
            continue
        assert c & 195 in (3, 131)
        for byte, weight in [(a, 1), (b, 3), (c & 60, 9)]:
            x += weight * sum(
                v for i, v in enumerate([1, -1, 9, -9]) if byte & (1 << i)
            )
            y += weight * sum(
                v for i, v in enumerate([9, -9, 1, -1], 4) if byte & (1 << i)
            )
        if c < 128:
            blocks[-1].append((x, y))
    assert len(blocks) == 3
    for block, box in zip(blocks, boxes):
        xs, ys = zip(*block)
        assert (min(xs), min(ys), max(xs), max(ys)) == box
    return blocks


def check(temp, cli):
    results = {}
    for stage, pitch in [("before", "0.5"), ("after", "1")]:
        base = root / "example" / "pn03" / stage
        ink = root / "example" / "ink" / stage
        source = base / "design.json"
        svg = convert(source)
        assert svg == (ink / "design.svg").read_bytes()
        if stage == "before":
            original = svg
        else:
            assert (
                original.replace(b'row_spacing_mm="0.5"', b'row_spacing_mm="1"')
                == svg
                != original
            )
        if cli:
            out = temp / stage
            generated = temp / ("pn03-" + stage)
            cmd = [
                sys.executable,
                root / "pn03" / "needle.py",
                root / "pn03" / "demo.json",
                generated,
            ]
            if stage == "after":
                cmd += ["--edit", "sun", "pitch", pitch]
            subprocess.run(cmd, check=True)
            assert (generated / "design.json").read_bytes() == source.read_bytes()
            assert read(generated / "design.dst") == read(base / "design.dst")
            export(generated / "design.json", out, cli)
            assert read(out / "design.dst") == read(ink / "design.dst")
            ink = out
        with (base / "threads.csv").open() as f:
            assert [r["rgb"].lower() for r in csv.DictReader(f)] == colors
        threads = (ink / "threads.txt").read_text(encoding="utf8")
        assert re.findall(r"#[0-9a-fA-F]{6}", threads.lower())[:3] == colors
        for backend, folder in [("PN03", base), ("Ink/Stitch", ink)]:
            blocks = read(folder / "design.dst")
            results[backend, stage] = blocks
            counts = list(map(len, blocks))
            print(backend, stage, "50x50 mm", *colors, counts, sum(counts))
    for backend in ["PN03", "Ink/Stitch"]:
        a, b = [results[backend, s] for s in ["before", "after"]]
        assert a[::2] == b[::2] and len(a[1]) > len(b[1])
    print("PASS", "CLI + fixtures" if cli else "fixtures only")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) > 2:
        raise SystemExit("python ink/check.py [inkstitch-executable]")
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp), sys.argv[1] if len(sys.argv) == 2 else None)
