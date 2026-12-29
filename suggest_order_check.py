"""「針路」選單的「建議繡的順序」：先說明、按套用才改、一次復原。

    python ../../control/quiet.py python -B -X utf8 suggest_order_check.py

用隱藏桌面開 Studio，不跑 Ink/Stitch。
"""
import json
import time
from copy import deepcopy
from unittest.mock import patch

import route_order
from layout_check import scaled_app
from route_order_check import RED, box, design, pair, scattered


def run(app, answer):
    """從選單按下去，回傳問了什麼；answer 是使用者按的按鈕。"""
    asked = []

    def ask(title, text, labels, focus, colors=None, off=()):
        asked.append((title, text, labels, deepcopy(app.doc)))
        return answer if answer in labels else labels[-1]

    menu, i = app.menus.places["建議順序"]
    with patch.object(app, "ask", ask):
        menu.invoke(i)
        until = time.monotonic() + 20
        while app.busy and time.monotonic() < until:
            app.update()
            time.sleep(0.02)
        app.update()
    assert not app.busy, "算完要能繼續操作"
    return asked


def load(app, doc, index=0):
    app.reset()
    app.update_doc(deepcopy(doc), index)
    app.history, app.future = [], []
    app.update()


def main():
    app = scaled_app(96)
    try:
        titles = [app.menus.bar.entrycget(k, "label") for k in range(app.menus.bar.index("end") + 1)]
        menu, i = app.menus.places["建議順序"]
        assert menu is app.menus.menus["針路"] and menu.entrycget(i, "label") == "建議繡的順序…" and "針路" in titles

        load(app, blank := design())
        assert not run(app, "套用") and app.doc == blank and "先畫一件物件" in app.status["text"]
        print("通過  空白設計會說明原因")

        load(app, scattered, 1)
        plan = route_order.suggest(scattered)
        for answer in ("不改", "關掉視窗"):
            (title, text, labels, seen), = run(app, answer)
            assert labels == ("套用", "不改") and seen == scattered, "按套用以前不可改設計"
            assert f"少 {plan['before']['jump_mm'] - plan['after']['jump_mm']:.1f} mm" in text and "改成第" in text
            assert json.dumps(app.doc) == json.dumps(scattered) and not app.history
        print("通過  先說省多少、改哪幾件；不改或關掉視窗，設計完全不變")

        chosen = app.doc["objects"][app.index]
        run(app, "套用")
        assert app.doc == route_order.apply(scattered, plan) != scattered and len(app.history) == 1
        assert app.doc["objects"][app.index] == chosen, "選取的還是同一件"
        after = deepcopy(app.doc)
        app.undo()
        assert json.dumps(app.doc) == json.dumps(scattered) and app.index == 1 and not app.history, "一次就全部復原"
        app.redo()
        assert app.doc == after
        print("通過  套用後一次 Ctrl+Z 全部復原，也能重做")

        (_, text, labels, _), = run(app, "知道了")
        assert labels == ("知道了",) and text.startswith("沒有更好的順序") and app.doc == after
        load(app, pair())
        (_, text, labels, _), = run(app, "套用")
        assert labels == ("知道了",) and "露在別的顏色上面" in text and app.doc == pair() and not app.history
        print("通過  沒有更好的順序，或會露出連接線，都直接說並維持原樣")

        load(app, scattered)
        with patch.object(route_order, "suggest", side_effect=RuntimeError("壞了")):
            assert not run(app, "套用") and "設計沒有改" in app.status["text"] and app.doc == scattered
        slow = route_order.suggest

        def late(doc):
            time.sleep(0.3)
            return slow(doc)

        with patch.object(route_order, "suggest", late):
            app.after(100, lambda: app.update_doc(design(("fill", RED, box(5, 5))), 0))
            assert not run(app, "套用") and "設計已變更" in app.status["text"] and len(app.doc["objects"]) == 1
        print("通過  算不出來，或計算中設計變了，都不會套用")

        # 不換掉 ask，真的開一次問題視窗，按 Esc
        load(app, scattered)
        seen = []

        def close():
            found = [w for w in app.winfo_children() if w.winfo_class() == "Toplevel" and w.title() == "建議繡的順序"]
            if not found or not found[0].winfo_viewable():
                app.after(100, close)
                return
            window = found[0]
            window.update()  # 等焦點進到問題視窗
            seen.append((window.winfo_height(), app.winfo_screenheight()))
            window.event_generate("<Escape>")
            seen.append(not window.winfo_exists())
            if window.winfo_exists():
                window.destroy()  # 沒關成也要關，不然會一直等人按

        app.after(100, close)
        app.menus.places["建議順序"][0].invoke(app.menus.places["建議順序"][1])
        until = time.monotonic() + 20
        while (app.busy or not seen) and time.monotonic() < until:
            app.update()
            time.sleep(0.02)
        assert seen and seen[0][0] < seen[0][1] and seen[1] and app.doc == scattered and not app.history
        print("通過  真的問題視窗按 Esc 等於不改")
    finally:
        app.destroy()
    print("PASS suggest_order")


if __name__ == "__main__":
    main()
