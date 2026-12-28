"""平包針起訖點：格式、舊檔不變、真的 Ink/Stitch 落針、兩個手法、定位視窗。

從 repo 根目錄執行。會開視窗，請用 quiet.py 包起來；--no-gui 可略過視窗。
座標都是回讀 DST 再換回設計座標（mm，左上為原點）。
"""

import hashlib
import json
import math
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from machine import node_name
from studio_core import blank, defaults, execute, render_preview, svg, validate
from studio_geometry import initial_rungs

RED = "#cc3344"
# 加入本功能前（e917d0d）的 SVG。SVG 與 Ink/Stitch 都沒變，DST 就不會變
SVG_BEFORE = json.loads("""{
 "advanced-demo.json": "95b8ed948fbd7ee0ffee978612952f69bc502e0ed5c0e7b95eef2dbb74918ccb",
 "badge-start.json": "3d17057ebc430d858cc65f69b41a3ab3253c047b3faee3697426a03dfd51bda2",
 "badge.json": "9f8e18fa24ac93efd177952e9e2b236708a187d25ef88a4910f8fcc1374b8d89",
 "example/advanced/circular/project.json": "db11aebff95fb047cb433f180f0fd66e17e7714097ff6532f0b0504f0685e6df",
 "example/advanced/contour/project.json": "7a5072802f354416c9021d26a2844e5d0d0d01a87724daeccdc8105d10e843f7",
 "example/advanced/dense/project.json": "95b8ed948fbd7ee0ffee978612952f69bc502e0ed5c0e7b95eef2dbb74918ccb",
 "example/advanced/fill/project.json": "32f5cd1f67e6d60bc629654aca0b3445f5dbc3a162a0cfbaac016b616ce18711",
 "example/advanced/reverse/project.json": "64b6601ea11afb906ffdf0bb1f42d8a0b26726c33ea529aa6fb2868b8e32da01",
 "example/advanced/ring/project.json": "498faaa6276031c97c4290721ab05223df06a2a887460c01574080bd8b86b6d3",
 "example/advanced/ripple/project.json": "7df62c77801aa4dfcb5ce6087da1654328b5f7e57b481a889d435e3229726e16",
 "example/advanced/short/project.json": "c54af13d9a26d337f5becd9f8981ff304e9f0a796d401dad0dcd1f9961bd4b45",
 "example/advanced/wide/project.json": "023cba624d7bab0bc0b48736112fd09dfc783c86690888deb2002141b6a8b247",
 "example/badge/after/project.json": "968c79297b505506cdf442b114974171e42e2c45082630636e082d020ff0a709",
 "example/badge/before/project.json": "9f8e18fa24ac93efd177952e9e2b236708a187d25ef88a4910f8fcc1374b8d89",
 "example/badge/plain/project.json": "3d17057ebc430d858cc65f69b41a3ab3253c047b3faee3697426a03dfd51bda2",
 "example/commands/after/project.json": "3306423197b56d8e0723bc3744fd7af403686d5a198b5b416906e0c7c7f8ba04",
 "example/commands/before/project.json": "d49cda28f33f1283195e49a63ff50aa8f60590af86fcb7b390a5b57595c9797d",
 "example/commands/routed/project.json": "51504944ebe2d620b25ea9cf9a6ce8344d9eb1f4db63661f016a01be995b064e",
 "example/commands/unsafe/project.json": "900ac5bca29710d07d572650d6e74547cb38be6cd4e84956e40b6e92cb419fdd",
 "example/production/A.json": "d49cda28f33f1283195e49a63ff50aa8f60590af86fcb7b390a5b57595c9797d",
 "example/production/B.json": "03e48a3e81a5609695188094ea7eb438ade7710d554405b147ed1b07d739f6d7",
 "example/rungs/auto/project.json": "e75db51b6877f34cdb66bc48a5acce8f04cb3b9f92f27b6e392ac5be48596e3e",
 "example/rungs/crossing/project.json": "618ab43910543ae445c0f78c9d49c5801a1292f3ad70bc368446b1842047e3cd",
 "example/rungs/fixed/project.json": "2c982c02366d618d96fac8f5ee9d8558606f2f5110598e0ec7c4a075dff1cff8",
 "example/rungs/movement/project.json": "bc7291f934554b4740108d58dd4a65449bc53a33c368a8cc9f9c43888a8a42d7",
 "example/rungs/offset/project.json": "7d737ddda541711534757e179e0a85a6e739cf1fb39fa4e07aeb08b7c11d1faf",
 "example/rungs/tilted/project.json": "b41989fad9338a29e790f238d222c0b2072dc9f40d040ef1ade64c73c31f0039",
 "example/rungs/wide/project.json": "151a4a0412e90413bbf414854315cfc1bb4bf31663e7db213f0c7b3a91c499cf",
 "example/svg/after/project.json": "4909665fd0bb05f78d5c1a542a6442c08e3e2525186dd1c23cff5c05df96ec7c",
 "example/svg/before/project.json": "7d963aa78aef2ed0e05578ba4916c7b5bca40e1ec47b6407cfdbd27da8af9930",
 "sample-badge.json": "d49cda28f33f1283195e49a63ff50aa8f60590af86fcb7b390a5b57595c9797d",
 "studio_demo.json": "c8e780672854f15b1e531c002504851b6e6d38fa5a8acf218e9d4b46d37af0de",
 "thread-badge.json": "1cb3edfba2a6b9f915fe2a3e426ec837121173127665094a4539545569e4eed5",
 "workstreams/04-emb/case-one/one.json": "b264e25f9f1a42a6ef2f1186732af87df210310a98e399b5cdfacdec97193961",
 "workstreams/05-windows/qa/QA/ridge-l8lnc2mq/edited.json": "dbf889adb7a3785f66a9c0897506b70064753bec46e362e59ff099b652629c2c",
 "workstreams/05-windows/qa/QA/ridge-l8lnc2mq/export/project.json": "dbf889adb7a3785f66a9c0897506b70064753bec46e362e59ff099b652629c2c",
 "workstreams/05-windows/qa/QA/ridge.json": "e43c40ff980edf83a70449cba4b11569cdbecd0322dd95cb08a397b01528f34a"
}""")
DST_BEFORE = json.loads("""{
 "badge.json": "cd13703365108126996721b7b7a1fa456c71cd50f3a80afcb61641e23a682a47",
 "sample-badge.json": "cb26668fc58e09f68ee7137df442755efce84d98a7ce7c6ca4d9364af9219a6c",
 "studio_demo.json": "586c41dbb260d5b13a7cc3eef644cbe0bcfce614c067f6bd9c0e45f839461512",
 "example/commands/after/project.json": "27c5d477dafba56ab001f34b92a95eec94827afa84c67a7d171d0d4dce83f105",
 "example/rungs/tilted/project.json": "47764a423261ac8d1235898355f7c9f5136736728852a64e3385541cc21ded17",
 "workstreams/05-windows/qa/QA/ridge.json": "794aaa7c468bc616efafa9120c0d0f85c1e0f8f5d129cab242b8b16feec1f2dc"
}""")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def satin(points, start=None, end=None, **more):
    o = dict(kind="satin", color=RED, points=points, params=defaults("satin"), **more)
    pins = {k: v for k, v in (("start", start), ("end", end)) if v is not None}
    return dict(o, commands=pins) if pins else o


def run(*points):
    return dict(kind="run", color=RED, points=[list(p) for p in points],
                params=dict(defaults("run"), step=2.8))


def design(*objects):
    return validate(dict(blank(), objects=list(objects)))


def column(x, ys, w=3):
    return [[x, y] for y in ys] + [[x + w, y] for y in ys]


def stitched(doc):
    """正式匯出一次，回傳 (同色落針, 跳針筆數, 最短針, 移動次數)。"""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "out"
        parts, center = render_preview(doc, out)
        jumps = json.loads((out / "audit.json").read_text(encoding="utf8"))["jumps"]
        raw = (out / "design.dst").read_bytes()
    assert center, "找不到畫布位置"
    pts = [(x + center[0], y + center[1]) for _, line in parts for x, y in line]
    short = min(math.dist(a, b) for _, line in parts for a, b in zip(line, line[1:]))
    return pts, len(jumps), short, len(parts) - 1, raw


def near(a, b, limit=0.12):
    return math.dist(a, b) <= limit


def show(p):
    return f"({p[0]:.1f}, {p[1]:.1f})"


def format_check():
    o = satin(column(10, (10, 20, 30)), 1, 5)
    assert design(o)["objects"][0]["commands"] == {"start": 1, "end": 5}
    assert [node_name(o, i) for i in (0, 2, 3, 5)] == ["第一側 01", "第一側 03", "第二側 01", "第二側 03"]
    assert node_name(dict(kind="fill", points=[[0, 0]] * 6), 4) == "05"
    line = run((5, 5), (20, 5))
    for bad in (dict(o, commands={"start": 6}), dict(o, commands={"end": -1}),
                dict(o, commands={"start": True}), dict(line, commands={"start": 0})):
        try:
            design(bad)
        except ValueError:
            continue
        raise AssertionError(f"應該拒絕 {bad['kind']} {bad['commands']}")
    for path, want in SVG_BEFORE.items():
        assert sha(svg(validate(load(path)))) == want, f"{path} 的 SVG 變了"
    print(f"通過  格式與拒絕案例；{len(SVG_BEFORE)} 份既有專案的 SVG 逐位元組不變")


def real_check(pool):
    bent = [[10, 10], [8, 20], [10, 30], [10, 40], [14, 10], [13, 20], [15, 30], [14, 40]]
    curve = satin(bent, smooth=True)
    curve["rungs"] = initial_rungs(curve)
    jobs = {}
    for i in range(8):  # 每個節點都輪流當起點和終點
        jobs[f"平滑加方向線 {i}"] = dict(curve, commands={"start": i, "end": (i + 3) % 8})
    jobs["同一點起訖"] = satin(bent, 1, 1)
    jobs["中心底針"] = dict(satin(bent, 6, 1), params=dict(defaults("satin"), center=True))
    jobs["週期數"] = dict(satin(bent, 5, 2), cycles=60)
    for (name, o), (pts, *_) in zip(jobs.items(), pool.map(lambda o: stitched(design(o)), jobs.values())):
        a, b = o["points"][o["commands"]["start"]], o["points"][o["commands"]["end"]]
        assert near(pts[0], a) and near(pts[-1], b), (name, pts[0], a, pts[-1], b)
        ys = [p[1] for p in pts]
        assert min(ys) < 10.3 and max(ys) > 39.7, (name, "沒有縫滿")
    print(f"通過  {len(jobs)} 種平包針，首末落針都在指定節點 0.12 mm 內，且整條縫滿")
    old = dict(zip(DST_BEFORE, pool.map(lambda p: stitched(validate(load(p)))[-1], DST_BEFORE)))
    for path, raw in old.items():
        assert sha(raw) == DST_BEFORE[path], f"{path} 的 DST 變了"
    print(f"通過  {len(old)} 份既有專案重新匯出，DST 逐位元組不變")


def letters_check(pool):
    """第 58 集：矮的 i 接高的 l。先固定上起下收，再把接點搬到兩個字母的側邊。"""
    i, l = column(12, (20, 25, 30)), column(17, (10, 20, 25, 30, 40))
    cases = {
        "固定頭尾": (satin(i, 0, 5), satin(l, 0, 9)),
        "自動": (satin(i), satin(l)),
        "指定側邊": (satin(i, 0, 4), satin(l, 2, 9)),
        "只改後一件": (satin(i, 0, 5), satin(l, 2, 9)),
    }
    got = dict(zip(cases, pool.map(lambda c: stitched(design(*c)), cases.values())))
    for name, (pts, jumps, short, moves, _) in got.items():
        n = next(k for k, p in enumerate(pts) if p[0] > 16)
        got[name] += (pts[n - 1], pts[n])
        print(f"      {name}：跳針 {jumps} 筆、移動 {moves} 次，最短針 {short:.2f} mm，"
              f"i 收在 {show(pts[n - 1])}，l 起於 {show(pts[n])}，全件 {show(pts[0])} → {show(pts[-1])}")
    fixed, auto, pinned = (got[k] for k in ("固定頭尾", "自動", "指定側邊"))
    assert fixed[3] == 1 and pinned[3] == 0 and pinned[1] < fixed[1], "指定後要少一次移動"
    assert near(pinned[5], (15, 25)) and near(pinned[6], (17, 25)) and near(pinned[0][-1], (20, 40))
    assert auto[3] == 0 and got["只改後一件"][3] == 1  # COMMANDS.md 的提醒要成立
    print("通過  兩個字母：指定側邊後少一次移動，接點在指定節點")


def leaf_check(pool):
    """第 61 集：平針走到尖端，再蓋平包針；接縫落在指定那一側。"""
    leaf = [[24.75, 11], [23.5, 16], [22, 22], [21.5, 30], [25.25, 11], [26.5, 16], [28, 22], [28.5, 30]]
    cases = {"自動": None, "左側": 0, "右側": 4}
    got = pool.map(lambda s: stitched(design(run((25, 40), (25, 10)), satin(leaf, s))), cases.values())
    side = {}
    for name, (pts, jumps, short, moves, _) in zip(cases, got):
        tip = min(range(len(pts)), key=lambda k: pts[k][1])
        side[name] = pts[tip + 1]
        assert moves == 0 and near(pts[tip], (25, 10))
        print(f"      {name}：尖端 {show(pts[tip])} 接到 {show(pts[tip + 1])}，跳針 {jumps} 筆，最短針 {short:.2f} mm，"
              f"末針 {show(pts[-1])}")
    assert near(side["左側"], leaf[0]) and near(side["右側"], leaf[4]), side
    assert near(side["自動"], (25, 11)), side
    print("通過  尖葉尖：接縫落在指定那一側，自動時落在正中間")


def window_check(root):
    from studio import Studio

    app, errors = Studio(), []
    app.report_callback_exception = lambda *e: errors.append(e)
    try:
        i, l = column(12, (20, 25, 30)), column(17, (10, 20, 25, 30, 40))
        app.update_doc(design(satin(i), satin(l)), 1)
        app.update()

        def click(label):
            app.buttons[label].invoke()
            app.update()
            assert not errors, errors

        def pins(start, end):
            click("定位與移動")
            for key, want in (("start", start), ("end", end)):
                box = app.pin_boxes[key]
                box.current(next(k for k, v in enumerate(box["values"]) if v.startswith(want)))
            click("套用命令")

        before = deepcopy(app.doc)
        pins("第一側 03", "第二側 05")
        assert app.doc["objects"][1]["commands"] == {"start": 2, "end": 9}, app.status["text"]
        assert app.doc["objects"][0] == before["objects"][0]
        path = root / "pins.json"
        with patch("studio.filedialog.asksaveasfilename", return_value=str(path)):
            click("另存")
        with patch("studio.filedialog.askopenfilename", return_value=str(path)):
            click("開啟")
        assert app.doc["objects"][1]["commands"] == {"start": 2, "end": 9}
        app.rows.selection_set("1")
        app.update()
        click("重算預覽")
        end = time.time() + 90
        while app.busy and time.time() < end:
            app.update()
            time.sleep(0.03)
        app.update()
        assert app.parts, app.status["text"]
        with patch("studio.filedialog.askdirectory", return_value=str(root)):
            app.exports.invoke("打樣包")
        import zipfile

        with zipfile.ZipFile(next(root.glob("*.zip"))) as z:
            text = z.read("README.txt").decode("utf-8-sig")
        assert "物件 2 設計要求（兩側節點從 1 起算） 開始 第一側 03 結束 第二側 05" in text, text
        pins("自動", "自動")
        assert app.doc == before
        click("復原")
        assert app.doc["objects"][1]["commands"] == {"start": 2, "end": 9}
        app.saved = app.doc
        assert not errors, errors
    finally:
        app.saved = app.doc
        app.close()
    print("通過  定位視窗：選兩側節點、另存重開、預覽、打樣包說明、改回自動、復原")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    format_check()
    with ThreadPoolExecutor(6) as pool:
        real_check(pool)
        letters_check(pool)
        leaf_check(pool)
    if "--no-gui" not in sys.argv:
        with tempfile.TemporaryDirectory() as tmp:
            window_check(Path(tmp))
    print("全部通過")
