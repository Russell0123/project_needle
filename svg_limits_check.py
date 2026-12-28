"""No Tk, external files, network, or CLI required."""

from svg_import import parse


def wrap(body):
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="40mm" height="30mm" viewBox="-10 -10 80 60">'
        + body
        + "</svg>"
    ).encode()


doc, w, h = parse(
    wrap("""<!-- original -->
<g inkscape:label="上層" inkscape:groupmode="layer">
<g id="a" style="fill:#d60"><rect width="10" height="20"/><polygon points="10,0 20,0 20,20"/></g>
<g style="fill:none;stroke:#123">
<line x1="-10" y1="-10" x2="70" y2="50"/>
<polyline points="10,10 10,12 14,14"/>
<path d="M0 0 H20 V10 L10 20 0 10 Z"/>
<path d="M 0 0 C 0 20 20 20 20 0"/>
</g></g>""")
)
a, b, c, d, e, f = doc["objects"]
assert a["svg_layer"] == "上層 / a" and a["points"] == [
    [5, 5],
    [10, 5],
    [10, 15],
    [5, 15],
]
assert b["color"] == "#DD6600" and b["kind"] == "fill"
assert c["points"] == [[0, 0], [40, 30]] and d["color"] == "#112233"
assert e["points"] == [[5, 5], [15, 5], [15, 10], [10, 15], [5, 10], [5, 5]]
assert [10, 12.5] in f["points"]
print(
    "PASS rect, polygon, line, polyline, closed HVL, cubic midpoint, negative origin, groups and inline paint"
)
bad = [
    "<text/>",
    "<use/>",
    "<image/>",
    "<script/>",
    "<style/>",
    "<defs/>",
    "<circle/>",
    '<g transform="scale(2)"/>',
    '<path d="M0 0 L1 2"/>',
    '<path d="M0 0 L1 2 M2 3 Z"/>',
    '<path d="M0 0 A2 2 0 0 1 3 3 Z"/>',
    '<path d="M0 0 l2 2 z"/>',
    '<polygon points="0,0 10,10 0,10 10,0"/>',
    '<rect width="10" height="10" stroke="#fff"/>',
    '<rect width="1" height="1" fill="url(#test)"/>',
    '<rect width="1" height="1" style="opacity:0"/>',
    '<rect width="100" height="20"/>',
    '<rect width="1" height="1"/>' * 65,
]
cases = [wrap(s) for s in bad] + [
    b"<!DOCTYPE svg>" + wrap(""),
    b'<?xml-stylesheet href="a"?>' + wrap(""),
    b"a" * 524289,
]
valid = wrap('<rect width="1" height="2"/>')
cases.extend([valid.replace(b"40mm", v) for v in [b"40px", b"30mm", b"51mm"]])
for raw in cases:
    try:
        parse(raw)
    except ValueError:
        continue
    raise AssertionError(raw[:250])
print("PASS rejected", len(cases), "unsupported or invalid inputs")
