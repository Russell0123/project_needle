"""新版面：畫布不亂動、沒有被切到、綠色只有一顆、選單和快捷鍵都有效。

從 repo 根目錄用 quiet.py 執行；後面可加段落名稱只跑那幾段：steady menus shortcuts tools。
"""

import os
import sys
import tempfile
import tkinter as tk
from pathlib import Path
from unittest.mock import patch

import icons
import menus
import theme
from outline_check import WAVE, fill
from rung_ux_check import click, design, rung
from switch_check import POINTS, World, prepare
from windows_dpi_check import clipped_controls

TWO = dict(fill(), objects=fill()["objects"] + WAVE["objects"])


def scaled_app(dpi):
    from studio import Studio

    init = tk.Tk.__init__

    def scaled(root):
        init(root)
        root.tk.call("tk", "scaling", dpi / 72)

    with patch.object(tk.Tk, "__init__", scaled):
        return Studio()


def place(app):
    app.update()
    c = app.c
    return c.winfo_rootx() - app.winfo_rootx(), c.winfo_rooty() - app.winfo_rooty(), c.winfo_width(), c.winfo_height()


def shown(app):
    return {k: b for k, b in app.buttons.items() if b.winfo_exists() and b.winfo_ismapped()}


def look(app, name):
    """每個狀態都要成立的事。"""
    app.update()
    clipped = list(clipped_controls(app, app.winfo_screenwidth(), app.winfo_screenheight()))
    assert not clipped, (name, clipped)
    buttons = shown(app)
    green = [k for k, b in buttons.items() if str(b["bg"]) == theme.GREEN]
    assert len(green) <= 1, (name, green)
    if app.draft:
        assert "匯出 DST" not in green, name
    lit = [k for k in icons.TOOLS if app.buttons[k].on]
    assert lit == [app.current_tool()], (name, lit)
    f = app.dpi_factor
    for k in icons.TOOLS:
        edge = app.buttons[k].master
        assert (edge.winfo_width(), edge.winfo_height()) == (round(68*f), round(64*f)), (name, k)
    for bar, height in ((app.buttons["開啟"].master.master, 46), (app.options["選取"].master, 52),
                        (app.buttons["播放"].master.master, 46), (app.status.master, 28)):
        assert bar.winfo_height() == round(height*f), (name, height)
    assert app.rail.winfo_width() == round(84*f) and app.side.winfo_width() == round(286*f), name


def steady(app):
    """換工具、畫圖、加點、播放，畫布的位置和大小都一樣，也沒有東西被切掉。"""
    for size in ("預設", "最小"):
        if size == "最小":
            app.geometry("%dx%d" % app.minsize())
        app.saved = TWO
        app.update_doc(TWO, 0)
        spot = place(app)

        def same(name):
            assert place(app) == spot, (size, name, spot, place(app))
            look(app, (size, name))

        for name in ("選取", "節點", "平移"):
            app.use(name)
            same(name)
        app.use("節點")
        app.update()
        places = {k: b.winfo_rootx() for k, b in shown(app).items()}
        app.buttons["加點"].invoke()
        same("加點中")
        assert app.buttons["加點"]["text"].startswith("結束")
        assert {k: b.winfo_rootx() for k, b in shown(app).items()} == places, "加點時別的按鈕不能動"
        app.buttons["加點"].invoke()
        app.rows.selection_set("1")
        same("換物件")
        assert {k: b.winfo_rootx() for k, b in shown(app).items() if k in places
                and k not in ("填針", "輪廓", "圓形", "波紋", "平針", "三次繡", "鋸齒", "平包針")}.items() <= places.items()
        for kind in app.drawing_tools:
            app.start(kind)
            same(kind)
            assert app.buttons["＋一般"].winfo_ismapped() and not app.buttons["完成"].winfo_ismapped()
            for n in range(1, 6):
                app.draft = [[5, 5], [5, 9], [12, 5], [12, 9], [20, 5]][:n]
                app.draw()
                same((kind, n))
                assert app.buttons["完成"].winfo_ismapped() and app.step_label["text"]
                assert app.step_label.winfo_reqwidth() <= app.step_label.winfo_width(), app.step_label["text"]
            app.draft = []
            app.reset()
        app.rows.selection_set("0")
        app.update()
        app.hole()
        assert app.mode == "hole"
        same("畫洞")
        assert app.buttons["取消"].winfo_ismapped() and app.step_label["text"] == "洞，已點 0 點"
        app.reset()
        app.parts = [("#223344", [(-1, 0), (1, 0)])]
        app.draw()
        same("看針路")
        app.reset()
        app.use("選取")
    print("通過  %d%%：每種狀態畫布都不動，沒有東西被切掉" % round(app.dpi_factor * 100))


def tools(app):
    """選取只選物件，節點才拖得動點；點兩下的行為。"""
    app.update_doc(TWO, 0)
    app.use("選取")
    app.update()
    handles = lambda: [i for i in app.c.find_all() if any(t.startswith("node") for t in app.c.gettags(i))]
    assert not handles(), "選取工具不顯示點"
    x, y = WAVE["objects"][0]["points"][0]
    before = app.doc
    click(app, x+.5, y+.5, 30, 30)
    assert app.doc == before and app.index == 1 and app.node is None, "選取工具拖不動點，只選物件"

    app.update_doc(design(lines=[rung(22)]), 0)
    app.update()
    click(app, 14, 22, 20, 20)
    assert app.rung is None and app.doc == design(lines=[rung(22)]), "選取工具也選不到方向線"
    app.use("節點")
    click(app, 14, 22)
    assert app.rung == 0
    app.use("選取")
    assert app.rung is None
    app.update_doc(TWO, 0)
    app.select_layer_object(1)
    app.update()
    before = app.doc

    def twice(px, py):
        at = dict(zip("xy", map(round, app.screen(px, py))))
        for event in ("<Motion>", "<Button-1>", "<ButtonRelease-1>", "<Button-1>", "<ButtonRelease-1>"):
            app.c.event_generate(event, **at)
            app.update()

    twice(x+.5, y+.5)
    assert app.editing == "節點" and app.index == 1 and app.doc == before and handles()
    app.update_doc(fill(), 0)
    app.update()
    shape = fill()["objects"][0]["points"]
    (ax, ay), (bx, by) = shape[:2]
    twice((ax+bx)/2, (ay+by)/2)
    assert len(app.doc["objects"][0]["points"]) == len(shape)+1, "邊線上點兩下加一個點"
    app.update_doc(fill(), 0)
    app.use("選取")
    app.update()
    twice(2, 48)
    assert app.editing == "選取" and app.doc == fill(), "空白處點兩下沒事"
    app.update_doc(WAVE, 0)
    for act in (app.buttons["加一條"].invoke, app.add_points):
        app.use("選取")
        act()
        assert app.editing == "節點", "改形狀的功能要自動切到節點"
    app.use("選取")
    app.start("run")
    app.draft = [p[:] for p in POINTS]
    app.draw()
    app.buttons["完成"].invoke()
    assert app.current_tool() == "鋼筆" and not app.mode, "畫完停在鋼筆"
    # 選單的刪除和 Delete 鍵一樣：選中點就只刪點
    menu, i = app.menus.places["刪除"]
    app.update_doc(TWO, 0)
    app.use("節點")
    app.select_layer_object(1)
    app.pick_node(1)
    n = len(app.doc["objects"][1]["points"])
    menu.invoke(i)
    assert len(app.doc["objects"]) == 2 and len(app.doc["objects"][1]["points"]) == n-2, app.status["text"]
    app.use("選取")
    app.select_layer_object(1)
    menu.invoke(i)
    assert len(app.doc["objects"]) == 1
    # 平移時不顯示可拖的點；平移中取消再復原，回來就能接著點
    app.update_doc(TWO, 0)
    app.use("節點")
    app.use("平移")
    assert not handles()
    app.start("pen")
    app.draft = [p[:] for p in POINTS]
    app.use("平移")
    app.reset()
    app.undo()
    assert app.mode == "pen" and app.draft == POINTS and not app.panning and app.current_tool() == "鋼筆"
    app.draft = []
    app.reset()
    # 按鈕改名時，選單跟著改
    words = lambda label: app.menus.places[label][0].entrycget(app.menus.places[label][1], "label")
    app.parts = [("#223344", [(n % 9, 0) for n in range(5000)])]
    app.draw()
    assert words("重算預覽") == app.buttons["重算預覽"]["text"] == "返回編輯"
    app.play()
    assert words("播放") == app.buttons["播放"]["text"] == "暫停"
    app.stop()
    assert words("播放") == app.buttons["播放"]["text"] == "播放"
    app.reset()
    assert words("重算預覽") == app.buttons["重算預覽"]["text"] == "重算預覽"
    app.use("選取")
    print("通過  選取、節點、點兩下、自動切換")


def menu_items(app):
    """每一項執行一次，走的就是同名按鈕；灰色時說原因。"""
    count, seen = 0, set()
    with patch.object(app, "press_button") as pressed:
        for title, items in menus.LAYOUT:
            for item in filter(None, items):
                text, label, keys = item
                menu, i = app.menus.places[label]
                assert label in app.buttons and label not in seen, label
                seen.add(label)
                if label == "顯示參考底圖":
                    was = app.ref_visible.get()
                    menu.invoke(i)
                    assert app.ref_visible.get() != was
                    menu.invoke(i)
                elif label == "刪除":
                    assert menu.entrycget(i, "accelerator") == "Delete"  # 做的事在 tools 段測
                else:
                    assert menu.entrycget(i, "accelerator") == keys
                    menu.invoke(i)
                    pressed.assert_called_with(label)
                count += 1
    missing = set(app.buttons) - seen - set(app.drawing_tools.values())
    print("  只有按鈕、不在選單：", "、".join(sorted(missing)))
    # 灰色狀態和按鈕一致，滑到時說原因
    for doc, index in ((fill(), 0), (WAVE, 0), (dict(fill(), objects=[]), -1)):
        app.update_doc(doc, index)
        app.update()
        for label, (menu, i) in app.menus.places.items():
            grey = app.buttons[label]["state"] == "disabled"
            assert (str(menu.entrycget(i, "foreground")) == theme.OFF) == grey, label
            app.menus.before = None
            with patch.object(app.menus, "app", app):
                real = app.tk
                menu.activate(i)
                app.menus.explain(menu, menu)
            assert app.status["text"] == (app.why(label) if grey else app.purpose(label)), (label, app.status["text"])
            assert real is app.tk
            if grey:
                app.status.config(text="")
                menu.invoke(i)
                assert app.status["text"] == app.why(label), label
    app.update_doc(WAVE, 0)
    assert app.menus.places["曲線／折線"][0].entrycget(app.menus.places["曲線／折線"][1], "label") == "改成折線"
    app.buttons["曲線／折線"].invoke()
    assert app.menus.places["曲線／折線"][0].entrycget(app.menus.places["曲線／折線"][1], "label") == "改成曲線"
    print(f"通過  {count} 個選單項目都接到同一個功能，灰色都說得出原因")


def shortcuts(app):
    def key(name, widget=None):
        (widget or app.c).focus_force()
        app.update()
        (widget or app.c).event_generate(name)
        app.update()

    for name, method in (("<Control-o>", "open"), ("<Control-s>", "save"), ("<Control-Shift-S>", "save_as"),
                         ("<Control-Return>", "preview"), ("<Control-e>", "output")):
        prepare(app, "run", 0)
        app.reset()
        with World(app) as world:
            key(name)
        if method in ("open", "save_as"):
            assert world.outside[0][0] == {"open": "選檔案", "save_as": "存檔案"}[method], name
        elif method == "save":
            assert world.outside and world.outside[0][0] == "存檔案", name
        else:
            assert app.busy, name
            app.busy = False
            app.update_state()
    app.zoom = 3
    key("<Control-0>")
    assert app.zoom == 1
    app.start("run")
    app.draft = [p[:] for p in POINTS]
    app.draw()
    key("<Escape>")
    assert not app.mode
    app.undo()
    key("<Return>")
    assert not app.mode and len(app.doc["objects"]) == 2
    key("<Control-z>")
    assert app.mode == "run" or len(app.doc["objects"]) == 1
    app.draft = []
    app.reset()
    with patch.object(app.buttons["標註"], "fn") as mark:
        key("<F8>")
    mark.assert_called_once()
    with patch.object(app.menus, "popup") as popup:
        key("<Alt-x>")
    popup.assert_called_once_with("檔案", "匯出 DST")
    calls = []
    real = app.menus.app.tk

    class Tk:
        def call(self, *args):
            calls.append(args)

    with patch.object(app.menus, "app", type("A", (), dict(tk=Tk(), winfo_rootx=lambda s: 100, winfo_rooty=lambda s: 50))()):
        app.menus.popup("檔案", "匯出 DST")
    menu, i = app.menus.places["匯出 DST"]
    assert calls == [("tk_popup", menu, 100, 50 + menu.yposition(i), i)] and real is app.tk
    print("通過  快捷鍵逐個有效，Alt+X 打開檔案選單並停在匯出 DST")


STEPS = dict(steady=steady, tools=tools, menus=menu_items, shortcuts=shortcuts)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    names = sys.argv[1:] or list(STEPS)
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, APPDATA=tmp):
        for dpi in (96, 144) if "steady" in names else (144,):
            app, errors = scaled_app(dpi), []
            app.report_callback_exception = lambda *e: errors.append(e)
            try:
                app.update()
                for name in names:
                    if name == "steady" or dpi == 144:
                        STEPS[name](app)
                        assert not errors, errors
            finally:
                app.busy, app.mode, app.draft = False, None, []
                app.update_doc(app.doc, 0)
                app.saved = app.doc
                app.close()
    print("全部通過")
