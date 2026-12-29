"""方向線操作與針路提醒的畫面檢查。從 repo 根目錄用 quiet.py 執行。"""

import os
import math
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import short_stitch
from short_stitch_check import column, fake, satin
from studio_core import blank, execute, render_preview

LADDER = [[10, y] for y in (5, 15, 25, 35, 45)] + [[18, y] for y in (5, 15, 25, 35, 45)]


def design(count=2, lines=(), points=LADDER, **params):
    doc = blank()
    for i in range(count):
        doc = execute(doc, "add", kind="satin", color=f"#22{i}344", params=params,
                      points=[[x + 20*i, y] for x, y in points])
    return execute(doc, "rungs", index=0, lines=[list(map(list, x)) for x in lines])


def rung(y, tilt=0):
    return [[9, y], [19, y + tilt]]


def click(app, x, y, dx=0, dy=0):
    x, y = map(round, app.screen(x, y))
    for event, u, v in (("<Motion>", x, y), ("<Button-1>", x, y), ("<B1-Motion>", x+dx, y+dy),
                        ("<ButtonRelease-1>", x+dx, y+dy)):
        app.c.event_generate(event, x=u, y=v)
        app.update()


def lines(app):
    return app.doc["objects"][0].get("rungs", [])


def scroll_check(app):
    app.geometry("%dx%d" % app.minsize())
    app.update_doc(design(), 0)
    app.update()
    for step in ("加一條", "加一條", "刪除此條"):
        app.inspector.yview_moveto(1)
        app.update()
        was = app.inspector.canvasy(0)
        assert was > 0
        app.buttons[step].invoke()
        app.update()
        assert abs(app.inspector.canvasy(0) - was) < 45, (step, was, app.inspector.canvasy(0))
        b = app.buttons[step]
        top = b.winfo_rooty() - app.inspector.winfo_rooty()
        assert 0 <= top and top + b.winfo_height() <= app.inspector.winfo_height(), f"{step} 按完要還看得到"
    app.rows.selection_set("1")
    app.update()
    assert app.index == 1 and app.inspector.canvasy(0) == 0, "換物件要回頂端"
    print("通過  按方向線按鈕後右欄留在原地，換物件才回頂端")


def pick_check(app):
    orange = lambda j: app.c.itemcget(app.c.find_withtag(f"line{j}")[0], "fill") == "#ff7a00"

    def key(name="Delete"):
        app.c.focus_force()
        app.update()
        app.c.event_generate(f"<{name}>")
        app.update()

    three = [rung(12), rung(22), rung(32)]
    for way in ("Delete", "刪除此條"):
        app.update_doc(design(lines=three), 0)
        app.update()
        click(app, 14, 22.3)  # 差一點點也點得到
        assert app.rung == 1 and orange(1) and not orange(0) and app.rung_number.get() == "2"
        assert app.index == 0 and lines(app) == three and "第 2 條" in app.status["text"]
        key() if way == "Delete" else app.buttons[way].invoke()
        app.update()
        assert lines(app) == [three[0], three[2]] and len(app.doc["objects"]) == 2, way
        assert app.rung is None and app.status["text"].startswith("已刪第 2 條")
        key()  # 連按或按住 Delete，都不能把整件一起刪掉
        key()
        assert app.index == 0 and len(app.doc["objects"]) == 2 and len(lines(app)) == 2, way
        assert "要刪整件，請先點那件物件" in app.status["text"]
        app.undo()
        assert lines(app) == three
    click(app, 14, 12)
    app.buttons["刪除此條"].invoke()
    click(app, 14, 32)
    assert app.rung == 1
    app.undo()
    assert lines(app) == three and app.rung is None, "復原後編號重排，不能改成選到別條"
    app.rung_number.set("3")  # 改編號，畫布跟著變色
    assert app.rung == 2 and orange(2)
    app.rung_number.set("")
    assert app.rung is None and not orange(2)
    # 點端點只選中，不能讓線偷偷移動；真的拖才移動，移完仍選著
    odd = [rung(12), [[9.04, 22.03], [19, 22]]]
    app.update_doc(design(lines=odd), 0)
    app.update()
    click(app, 9.04, 22.03, 1, 1)
    assert app.rung == 1 and lines(app) == odd
    click(app, 19, 22, 0, 20)
    assert lines(app)[1][1][1] > 22.5 and app.rung == 1 and orange(1)
    # 點別的地方就取消；沒選線時 Delete 照舊刪物件
    click(app, 14, 17)
    assert app.rung is None and app.index == 0
    click(app, 14, 12)
    app.buttons["加一條"].invoke()
    assert app.rung is None, "加線後編號會重排，不能留著舊的選取"
    click(app, 14, 12)
    click(app, 5, 48)
    assert app.rung is None
    key()
    assert len(app.doc["objects"]) == 2, "點空白不算重新選物件"
    click(app, 14, 17)
    key()
    assert len(app.doc["objects"]) == 1 and not lines(app)
    # 刪線後，點物件或清單，Delete 才刪整件
    for where in ((14, 17), "清單", "換一件"):
        app.update_doc(design(lines=[rung(22), rung(32)]), 0)
        app.update()
        click(app, 14, 22)
        key()
        if where == "清單":
            x, y, w, h = app.rows.bbox("0")
            app.rows.event_generate("<ButtonPress-1>", x=x+5, y=y+5)
            app.rows.event_generate("<ButtonRelease-1>", x=x+5, y=y+5)
        elif where == "換一件":
            app.select_layer_object(1)
        else:
            click(app, *where)
        key()
        assert len(app.doc["objects"]) == 1, where
    # 只剩一條
    for way in ("Delete", "刪除此條", "按編號"):
        app.update_doc(design(lines=[rung(22)]), 0)
        app.update()
        assert app.rung_number.get() == "1"
        if way != "按編號":
            click(app, 14, 22)
        key() if way == "Delete" else app.buttons["刪除此條"].invoke()
        assert lines(app) == [] and len(app.doc["objects"]) == 2, way
    # 換物件要忘掉上一件的線
    both = execute(design(lines=three), "rungs", index=1, lines=[[[x+20, y] for x, y in r] for r in three])
    app.update_doc(both, 0)
    app.update()
    click(app, 14, 22)
    app.rows.selection_set("1")
    app.update()
    assert app.index == 1 and app.rung is None
    print("通過  點線選中變色，刪除鈕與 Delete 都刪那一條，剩一條也刪得掉")


def names_check(app):
    def shown():  # 換針法和線材資料是另外兩組，不在這裡查
        others = ("平針", "三次繡", "鋸齒", "平包針")
        found = [w for w in walk(app.panel) if w.winfo_class() == "Button" and "色" not in w["text"]
                 and w["text"] not in others and not w["text"].startswith("線材資料")]
        return [w["text"] for w in sorted(found, key=lambda w: (w.winfo_rooty(), w.winfo_rootx()))]

    def walk(w):
        for child in w.winfo_children():
            yield child
            yield from walk(child)

    app.update_doc(design(), 0)
    app.update()
    assert shown() == ["建立方向線", "加一條", "用每一對當方向線"], shown()
    app.buttons["用每一對當方向線"].invoke()
    app.update()
    assert shown() == ["加一條", "改用每一對（取代現有）", "刪除此條", "移除全部"], shown()
    app.buttons["移除全部"].invoke()
    assert not lines(app) and app.status["text"].startswith("已移除全部方向線")
    assert "起收針與移動" in app.buttons and "定位與移動" not in app.buttons
    app.buttons["起收針與移動"].invoke()
    app.update()
    titles = [w for w in app.winfo_children() if w.winfo_class() == "Toplevel" and w.title() == "起針與收針"]
    assert len(titles) == 1
    titles[0].destroy()
    print("通過  取代、移除全部都寫清楚，移除全部排最後；下排改叫「起收針與移動」")


WIDE = [[10, y] for y in (5, 15, 25, 35, 45)] + [[18.2, y] for y in (5, 15, 25, 35, 45)]


def tilted(rise, count=1, **params):
    return design(count, [[[9, 25-rise/2], [19.2, 25+rise/2]]] if rise else (), WIDE, **params)


def long_check():
    """真的 Ink/Stitch 匯出。10 mm 以內不叫，拉斜超過就叫，設分割 7 就好了。"""
    ten = [[10, y] for y in (5, 25, 45)] + [[20, y] for y in (5, 25, 45)]
    with tempfile.TemporaryDirectory() as tmp:
        def found(name, doc):
            folder = Path(tmp) / name
            for obj in doc["objects"]:
                obj["color"] = "#223344"  # 同色相連，兩件之間的移動不能算成一針
            _, center = render_preview(doc, folder)
            assert "最長一針" not in (folder / "audit.json").read_text(encoding="utf8")
            return short_stitch.find(doc, folder, center).get("long", []), center

        for name, doc in (("平", tilted(0)), ("微斜", tilted(6)), ("剛好 10", design(1, points=ten)),
                          ("分割", tilted(11, split_mm=7)), ("兩件", design(2, points=WIDE))):
            assert found(name, doc)[0] == [], name
        got = {}
        for name, doc in (("斜", tilted(11)), ("斜兩件", tilted(11, 2)), ("很斜", tilted(18))):
            (item,), center = found(name, doc)
            x, y = short_stitch.place(item, center)
            assert item["objects"] == [1] and abs(x-14.1) < 1 and 15 < y < 35, (name, item["objects"], x, y)
            assert short_stitch.text(item).endswith("請設長針分割 7，或把方向線拉平")
            got[name] = item["longest_mm"]
        assert 11 < got["斜"] < 12.1 and got["斜"] == got["斜兩件"], got
        # 超過 12.1 mm 在 DST 拆成跳針加落針，仍要算成一針
        fake(Path(tmp), [(0, 0), (70, 30, "J"), (70, 30)])
        item, = short_stitch.find(tilted(0), tmp, (14, 25))["long"]
        assert item["longest_mm"] == round(math.hypot(14, 6), 1), item
    print(f"通過  平包針最長一針超過 10 mm 才提醒（實測 {got}），設長針分割 7 就不再出現")


def preview(app):
    app.reset()
    app.buttons["重算預覽"].invoke()
    end = time.time() + 90
    while app.busy and time.time() < end:
        app.update()
        time.sleep(0.03)
    app.update()
    assert app.parts, app.status["text"]


def circled(app, x, y):
    """大圈的中心要在這一針上。"""
    a, b, c, d = app.c.coords(app.c.find_withtag("spot")[-1])
    u, v = app.screen(x, y)
    return math.dist(((a+c)/2, (b+d)/2), (u, v)) < 6 and c-a == 28


def spot_check(app):
    doc = tilted(11, 2)
    doc["objects"].append(dict(satin(column(2, (10, 20, 25, 30, 40)), 2, 9), color="#010203"))
    app.update_doc(doc, 0)
    app.update()
    preview(app)
    assert not app.c.find_withtag("spot") and app.warning.winfo_ismapped()
    assert app.warning["text"] == "1 件太長、1 件太短，先看第 1 件", app.warning["text"]
    app.warning.invoke()
    app.update()
    assert app.parts and app.index == 0 and app.c.find_withtag("spot") and app.c.find_withtag("stitches")
    assert app.status["text"].startswith("第 1 件最長一針 12 mm，請設長針分割 7，或把方向線拉平，位置 X 1"), app.status["text"]
    assert len(app.c.find_withtag("spot")) == 2, "長針只圈最長那一針"
    assert len(app.c.find_withtag("spot-line")) == app.shorts["long"][0]["count"] > 9
    app.magnify(6)
    app.dx, app.dy = 9000, 9000  # 放大後那一針在畫面外，也要找得到
    app.warning.invoke()
    app.update()
    short, = app.shorts["warnings"]
    x, y = short_stitch.place(short, app.stitch_center)
    assert app.parts and app.index == 2 and app.rows.selection() == ("2",) and circled(app, x, y)
    text = app.status["text"]
    assert text == f"{short_stitch.text(short)}，位置 X {x:.1f}、Y {y:.1f} mm" and "試繡" not in text, text
    u, v = app.screen(x, y)
    assert 0 < u < app.c.winfo_width() and 0 < v < app.c.winfo_height()
    app.fit()
    app.reset()  # 返回編輯後再點，會回到預覽
    app.update()
    assert not app.c.find_withtag("spot")
    app.warning.invoke()
    app.update()
    assert app.parts and app.c.find_withtag("spot")
    preview_again = app.doc
    preview(app)
    assert app.doc == preview_again and not app.c.find_withtag("spot"), "重算後舊圈要清掉"
    # 只提醒，不擋匯出；照建議設分割就不再出現
    with tempfile.TemporaryDirectory() as out, patch("studio.filedialog.askdirectory", return_value=out):
        app.output()
        assert list(Path(out).glob("Studio-*/design.dst"))
    app.update_doc(tilted(11, split_mm=7), 0)
    app.update()
    preview(app)
    assert not app.warning.winfo_ismapped(), app.warning["text"]
    app.reset()
    print("通過  點提醒留在預覽並圈出那一針，只說位置和長度；不擋匯出")


CHECKS = [scroll_check, pick_check, names_check, spot_check]


def main():
    from studio import Studio

    long_check()
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, APPDATA=tmp):
        app, errors = Studio(), []
        app.report_callback_exception = lambda *e: errors.append(e)
        try:
            app.update()
            for check in CHECKS:
                check(app)
                assert not errors, errors
        finally:
            app.saved, app.draft, app.mode = app.doc, [], None
            app.close()
    print("全部通過")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
