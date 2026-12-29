"""畫到一半按別的功能：每顆按鈕都要有反應，有點才問，灰色要說原因，存檔不漏講。

從 repo 根目錄用 quiet.py 執行；後面可加段落名稱只跑那幾段，例如 answers window。
"""

import json
from concurrent.futures import Future
import os
import sys
import tempfile
import tkinter as tk
from pathlib import Path
from unittest.mock import patch

from outline_check import WAVE, fill

POINTS = [[5, 5], [12, 6]]
ASKS = ["選取", "節點", "打樣包", "工作單", "開啟", "匯入 SVG", "底圖", "重算預覽", "匯出 DST",
        "＋平包針", "＋逐針", "畫孔洞"]
FREE = ["鋼筆", "顯示參考底圖", "平移", "＋", "－", "適合視窗", "標註", "儲存", "另存", "＋一般", "取消"]


class World:
    """把會開檔案視窗或跑 Ink/Stitch 的地方換掉，其餘都是真的。"""

    def __init__(self, app, answer=None):
        self.app, self.answer, self.asked, self.outside = app, answer, [], []

    def __enter__(self):
        def ask(title, text, labels, focus, colors=None, off=()):
            self.asked.append((title, text, labels))
            return self.answer([x for x in labels if x not in off]) if self.answer else labels[-1]

        def outside(name, value):
            return lambda *a, **k: self.outside.append((name, k)) or value

        self.patches = [
            patch.object(self.app, "ask", ask),
            patch("studio.filedialog.askopenfilename", outside("選檔案", "")),
            patch("studio.filedialog.asksaveasfilename", outside("存檔案", "")),
            patch("studio.filedialog.askdirectory", outside("選資料夾", "")),
            patch("studio.colorchooser.askcolor", outside("選顏色", (None, None))),
            patch.object(self.app.pool, "submit", outside("計算", Future())),
        ]
        for p in self.patches:
            p.start()
        # 標註視窗會等人操作，換成記一筆
        self.mark = self.app.buttons["標註"].fn
        self.app.buttons["標註"].fn = outside("標註", None)
        return self

    def __exit__(self, *args):
        self.app.buttons["標註"].fn = self.mark
        for p in self.patches:
            p.stop()


def prepare(app, mode, n, doc=None):
    app.busy = False
    app.saved = app.doc
    app.draft = []
    app.reset()
    app.panning = False
    app.zoom, app.last_pen, app.last_line = 2, "pen", "run"
    app.update_doc(doc or fill(), 0)
    app.saved, app.history = app.doc, []
    app.future.clear()
    app.start(mode)
    app.draft = [p[:] for p in POINTS[:n]]
    app.draw()
    app.update()
    app.status.config(text="")


def press(b):
    """真的滑過去、按下、放開。"""
    b.event_generate("<Enter>")
    b.event_generate("<ButtonPress-1>")
    b.event_generate("<ButtonRelease-1>", state=0x100)
    if b.winfo_exists():
        b.event_generate("<Leave>")
    b.master.winfo_exists()


def use(app, label):
    """畫面上看得到就用滑鼠按，否則從選單選。"""
    b = app.buttons[label]
    press(b) if b.winfo_ismapped() else app.press_button(label)


def look(app, world):
    return (app.status["text"], app.mode, app.draft[:], app.panning, app.zoom, app.doc,
            len(world.asked), len(world.outside), app.ref_visible.get(), app.thread_open)


def everything(app):
    """0、1、2 點時每顆按鈕都按一次，沒有一顆沒反應。"""
    count = 0
    for n in range(3):
        for label in list(app.buttons):
            prepare(app, "pen", n)
            b = app.buttons[label]
            if not b.winfo_exists() or label == "結束":  # 結束會真的關掉
                continue
            state = b["state"]
            with World(app) as world:
                before = look(app, world)
                use(app, label)
                app.update()
                after = look(app, world)
            where = n, label, state
            assert after != before, (where, "按了沒反應")
            count += 1
            if state == "disabled":
                assert app.status["text"] == app.why(label) and after[1:] == before[1:], where
                assert not world.asked, where
            if label in ASKS:
                assert state == "normal", (where, "畫圖中不該變灰")
                assert len(world.asked) == bool(n), (where, world.asked)
                if n:  # 選了「繼續畫」：點、縮放、工具都不變，也沒有去做別的事
                    assert after[1:6] == before[1:6] and not world.outside, where
            if label in FREE:
                assert state == "normal" and not world.asked, where
        for label in ASKS + FREE:
            assert label in app.buttons, label
    print(f"通過  畫 0、1、2 點時共按 {count} 次，每次都有反應")


def answers(app):
    for label in ASKS:
        for word in ("完成", "取消"):
            prepare(app, "pen", 2)
            with World(app, lambda labels: next((x for x in labels if x.startswith(word)), labels[-1])) as world:
                use(app, label)
            where = label, word
            assert len([a for a in world.asked if a[0] == "還沒畫完"]) == 1, (where, "只能問一次")
            assert len(app.doc["objects"]) == 1 + (word == "完成"), where
            assert not app.draft and app.mode != "pen", where
            wanted = {"＋平包針": "satin"}.get(label)
            wanted = "hole" if label == "畫孔洞" else wanted
            if (label, word) == ("畫孔洞", "完成"):  # 剛完成的線不能畫洞，要說原因
                wanted = None
                assert app.status["text"] == "先選取填針物件"
            assert app.mode == wanted, (where, app.mode, "要接著做原本按的事")
            if label in ("匯入 SVG", "底圖"):
                assert world.outside, where
            if label in ("重算預覽", "匯出 DST"):
                assert app.busy, where
                app.busy = False
            if word == "取消" and label != "開啟":
                app.busy = False
                app.update_state()
                app.undo()
                assert app.mode == "pen" and app.draft == POINTS, (where, "復原要能找回草稿")
    # 快捷鍵走同一個詢問
    for keys in ("<Control-o>", "<Control-Return>", "<Control-e>"):
        prepare(app, "pen", 2)
        app.focus_force()
        with World(app) as world:
            app.event_generate(keys)
            app.update()
        assert len(world.asked) == 1 and app.draft == POINTS, keys
    # 檔案選單的兩項
    for i in ("打樣包", "工作單"):
        prepare(app, "pen", 2)
        with World(app) as world:
            app.press_button(i)
        assert len(world.asked) == 1 and app.draft == POINTS, i
    # 點清單裡別的物件
    two = dict(fill(), objects=fill()["objects"] + WAVE["objects"])
    for word, index, n in (("繼續", 0, 2), ("取消", 1, 2), ("完成", 1, 3)):
        prepare(app, "pen", 2, two)
        with World(app, lambda labels: next(x for x in labels if x.startswith(word))) as world:
            app.select_layer_object(1)
        assert len(world.asked) == 1 and app.index == index and len(app.doc["objects"]) == n, word
        assert (app.mode == "pen") == (word == "繼續"), word
    # 平移中按鋼筆，是回來接著畫
    prepare(app, "pen", 1)
    with World(app) as world:
        press(app.buttons["平移"])
        press(app.buttons["鋼筆"])
    assert not world.asked and app.mode == "pen" and not app.panning and len(app.draft) == 1
    print("通過  完成並切換、取消並切換、繼續畫、快捷鍵、檔案選單、平移後回來")


def fails(app):
    """完成時檢查沒過：留在畫圖，不做原本按的事。"""
    prepare(app, "satin", 0, WAVE)
    app.satin_input.order.set("rails")
    app.draft = [[5, 5], [15, 5], [5, 15], [15, 15], [25, 15]]  # 左右點數不同，按完成才檢查
    app.draw()
    points = app.draft[:]
    with World(app, lambda labels: labels[0]) as world:
        press(app.buttons["匯出 DST"])
    assert world.asked[0][2][0] == "完成並切換"
    assert app.mode == "satin" and app.draft == points and not app.busy and not world.outside
    assert "點數要一樣" in app.status["text"], app.status["text"]
    print("通過  完成沒過檢查就留在畫圖，不會偷偷切走")


def window(app):
    """真的詢問視窗。"""
    seen, grey = [], []

    def during(act):
        def run():
            box = next(w for w in app.winfo_children() if w.winfo_class() == "Toplevel")
            box.update()
            text = [w["text"] for w in box.winfo_children() if w.winfo_class() == "Label"]
            row = next(w for w in box.winfo_children() if w.winfo_class() == "Frame")
            buttons = {b["text"]: b for b in row.winfo_children()}
            seen.append((" ".join(text), list(buttons)))
            grey.append([k for k, b in buttons.items() if b["state"] == "disabled"])
            x, y = box.winfo_rootx(), box.winfo_rooty()
            assert app.winfo_rootx() < x and x+box.winfo_width() < app.winfo_rootx()+app.winfo_width()
            assert app.winfo_rooty() < y and y+box.winfo_height() < app.winfo_rooty()+app.winfo_height()
            try:
                act(box, buttons)
            finally:
                if box.winfo_exists():
                    box.destroy()  # 檢查沒過也要關窗，不然會一直等人按
        return run

    def ask(n, act, mode="pen"):
        prepare(app, mode, n)
        zoom = app.zoom, app.scale
        app.after(100, during(act))
        app.buttons["＋逐針"].invoke()
        assert (app.zoom, app.scale) == zoom
        return seen[-1]

    text, labels = ask(2, lambda box, b: b["繼續畫"].invoke())
    assert labels == ["完成並切換", "取消並切換", "繼續畫"] and "鋼筆還沒畫完，要怎麼做？" in text
    assert app.mode == "pen" and app.draft == POINTS
    ask(2, lambda box, b: box.event_generate("<Escape>"))
    assert app.mode == "pen" and app.draft == POINTS
    ask(2, lambda box, b: box.destroy())  # 按視窗右上角的 X
    assert app.mode == "pen" and app.draft == POINTS
    ask(2, lambda box, b: b["完成並切換"].invoke())
    assert app.current_tool() == "鋼筆" and app.last_pen == "manual" and len(app.doc["objects"]) == 2
    text, labels = ask(1, lambda box, b: b["取消並切換"].invoke())
    assert labels[0] == "完成並切換" and grey[-1] == ["完成並切換"] and "還差 1 點才能完成" in text, (text, labels)
    assert app.current_tool() == "鋼筆" and app.last_pen == "manual" and len(app.doc["objects"]) == 1
    text, labels = ask(2, lambda box, b: b["繼續畫"].invoke(), "fill")
    assert "填針" in text and "至少要 3 點，還差 1 點才能完成" in text and grey[-1] == ["完成並切換"], text
    def enter(box, b):
        assert box.focus_get() is b["繼續畫"]
        box.focus_get().event_generate("<Return>")
    ask(1, enter)
    assert app.mode == "pen" and app.draft == POINTS[:1], "點不夠時 Enter 是繼續畫"
    print("通過  詢問視窗在 Studio 裡，Esc 和 X 等於繼續畫，不能完成就說還差幾點")


def reasons(app):
    """不管什麼時候，灰色按鈕滑過和按下去都說同一句原因。"""
    def sweep(where):
        app.update()
        found = 0
        for label, b in app.buttons.items():
            if b["state"] == "disabled" if b.winfo_exists() else False:
                assert app.why(label) != "現在不能用", (where, label)
            if b.winfo_exists() and b.winfo_ismapped() and b["state"] == "disabled":
                b.event_generate("<Enter>")
                text = app.why(label)
                assert text and text != "現在不能用", (where, label)
                assert app.tip.winfo_ismapped() or app.update() or app.tip.winfo_ismapped(), (where, label)
                assert app.tip["text"] == text, (where, label, app.tip["text"])
                app.status.config(text="")
                b.event_generate("<ButtonPress-1>")
                assert app.status["text"] == text, (where, label)
                b.event_generate("<ButtonRelease-1>", state=0x100)
                b.event_generate("<Leave>")
                found += 1
        assert found, where
        return found

    count = 0
    prepare(app, "pen", 1)
    count += sweep("畫圖")
    assert app.why("完成") == "至少要 2 點，還差 1 點"
    assert app.why("播放") == "先完成目前畫的"
    assert app.why("起收針與移動") == "先完成或取消目前畫的"
    assert app.why("針路檢查") == "先重算預覽"
    app.reset()
    app.update()
    app.buttons["刪除"].event_generate("<Enter>")
    assert app.tip.winfo_manager()
    app.start("pen")
    app.update()
    assert not app.tip.winfo_manager(), "按鈕收走後，提示不能留在畫面上"
    app.buttons["刪除"].event_generate("<Enter>")
    assert not app.tip.winfo_manager()
    app.reset()
    for name, doc in (("平包針", WAVE), ("填針", fill())):
        app.update_doc(doc, 0)
        count += sweep(name)
    app.index = -1
    app.draw()
    count += sweep("沒選物件")
    assert app.why("刪除") == "先選一件物件"
    app.busy = True
    app.update_state()
    count += sweep("計算中")
    assert app.why("開啟") == "正在計算，請稍等"
    app.busy = False
    app.update_doc(dict(app.doc, objects=[]), 0)
    count += sweep("空白")
    # 快捷鍵按到灰色的功能也要講
    app.focus_force()
    for keys, label in (("<Control-z>", "復原"), ("<Control-y>", "重做"), ("<space>", "播放"), ("<Delete>", "刪除")):
        app.history, app.draft = [], []
        app.future.clear()
        app.update_state()
        app.status.config(text="")
        app.c.focus_force()
        app.c.event_generate(keys)
        app.update()
        assert app.status["text"] == app.why(label), (keys, app.status["text"])
    print(f"通過  灰色按鈕 {count} 次，滑過和按下都說得出原因")


def saving(app, folder):
    """畫到一半存檔：存已完成的，並講明沒完成的沒存；點還在。"""
    for n in (0, 1, 2):
        prepare(app, "pen", n)
        app.path = Path(folder) / f"{n}.json"
        with World(app) as world:
            press(app.buttons["儲存"])
        kept = json.loads(app.path.read_text(encoding="utf8"))
        assert kept["objects"] == json.loads(json.dumps(app.doc["objects"])) and len(kept["objects"]) == 1
        assert app.mode == "pen" and app.draft == POINTS[:n] and not world.asked
        assert ("目前畫的還沒完成" in app.status["text"]) == bool(n), app.status["text"]
        assert ("未儲存" in app.state_label["text"]) == bool(n), app.state_label["text"]
        with World(app) as world:
            use(app, "另存")
        assert ("不會存進檔案" in world.outside[0][1]["title"]) == bool(n)
    app.path = None
    print("通過  畫到一半可以存檔，會講明沒完成的沒存進去，點還在")


def check(app, folder):
    errors = []
    app.report_callback_exception = lambda *e: errors.append(e)
    steps = (everything, answers, fails, window, reasons, lambda app: saving(app, folder))
    for name, step in zip(("everything", "answers", "fails", "window", "reasons", "saving"), steps):
        if not sys.argv[1:] or name in sys.argv[1:]:
            step(app)
            assert not errors, errors


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, APPDATA=tmp):
        from studio import Studio

        app = Studio()
        try:
            check(app, tmp)
        finally:
            app.busy, app.mode, app.draft = False, None, []
            app.update_doc(app.doc, 0)
            app.saved = app.doc
            app.close()
    print("全部通過")
