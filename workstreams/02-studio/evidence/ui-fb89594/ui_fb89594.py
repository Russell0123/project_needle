"""Run from the extracted Studio root, with a real X display or Xvfb."""

import sys, subprocess
from pathlib import Path
from unittest.mock import patch
from copy import deepcopy

sys.path.insert(0, str(Path.cwd()))
from studio import Studio

out = Path(__file__).resolve().parent
fixture = out / "badge-ui.svg"
fixture.write_text(
    """<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="50mm" height="50mm" viewBox="0 0 50 50">
<g id="a" inkscape:label="布章"><path id="top" fill="#DB7731" d="M 7 9 L 25 3 L 43 9 Z"/></g>
<g id="b" inkscape:label="裝飾"><path id="base" fill="#27486B" d="M 7 42 H 43 L 39 46 H 11 Z"/></g>
<g id="c" inkscape:label="布章"><path id="frame" fill="#0D8A80" fill-rule="evenodd" d="M 7 12 H 43 V 39 H 7 Z M 16 19 H 34 V 32 H 16 Z"/></g>
</svg>""",
    encoding="utf8",
)
a = Studio()
a.geometry("1256x924")
errors = []
a.report_callback_exception = lambda *e: errors.append(e)


def flush():
    a.update()
    assert not errors, errors


def snap(name):
    flush()
    subprocess.run(
        ["import", "-window", str(a.winfo_id()), str(out / (name + ".png"))], check=True
    )


def select(combo, n, target):
    combo.current(n)
    combo.event_generate("<<ComboboxSelected>>")
    flush()
    assert a.index == target and a.rows.curselection() == (target,)


def assert_node(i, pt):
    x, y, u, v = a.c.coords("node" + str(i))
    px, py = a.screen(*pt)
    assert abs((x + u) / 2 - px) < 0.1 and abs((y + v) / 2 - py) < 0.1


def drag(i, start, end):
    assert_node(i, start)
    for action, pt in (
        ("<Motion>", start),
        ("<Button-1>", start),
        ("<B1-Motion>", end),
        ("<ButtonRelease-1>", end),
    ):
        x, y = map(round, a.screen(*pt))
        a.c.event_generate(action, x=x, y=y)
        flush()
    assert_node(i, end)


try:
    flush()
    assert a.winfo_ismapped()
    print(sys.version.split()[0], a.tk.call("info", "patchlevel"), a.title())
    with (
        patch("studio.filedialog.askopenfilename", return_value=str(fixture)),
        patch("studio.messagebox.askokcancel", return_value=True),
    ):
        a.buttons["匯入 SVG"].invoke()
        flush()
    assert a.layer_groups == [[0, 2], [1]], a.status["text"]
    original = deepcopy(a.doc)
    assert original["objects"][2]["hole"] == [[16, 19], [34, 19], [34, 32], [16, 32]]
    print("PASS 3 objects, 2 layers, frame hole", original["objects"][2]["hole"])
    select(a.layer, 1, 1)
    select(a.layer, 0, 0)
    select(a.layer_member, 1, 2)
    assert a.doc == original and a.layer_summary["text"] == "本層物件：2"
    print("PASS", a.layer.get(), a.layer_member.get(), a.rows.curselection())
    snap("01-selected")
    for i, field, end in [(4, "hole", [20, 22]), (0, "points", [10, 14])]:
        expected = deepcopy(original)
        start = expected["objects"][2][field][0]
        expected["objects"][2][field][0] = end
        drag(i, start, end)
        assert a.doc == expected
        snap("02-inner" if i == 4 else "03-outer")
        a.buttons["復原"].invoke()
        flush()
        assert a.doc == original and a.index == 2 and a.layer_member.current() == 1
        assert_node(i, start)
        print(
            "PASS", field, start, "->", end, "undo restores entire document and handle"
        )
    snap("04-undo")
    a.buttons["復原"].invoke()
    flush()
    assert not a.doc["objects"] and a.layer_member.instate(["disabled"])
    print("PASS undo import, member disabled")
finally:
    a.saved = a.doc
    a.close()
