"""所有按鈕共用的滑過、按住反應；裝一次就管到每個視窗。

Windows 的 Tk 滑過時不會換色。這裡在滑過時把按鈕設成 active，用 activebackground 上色，
平常的底色完全不動，所以別處更新底色也不會把反應洗掉。
"""

import tkinter as tk

DARK = ("#3d566a", "#16202a")  # (滑過, 按住)
LIGHT = ("#c3d8e2", "#a5c3d1")
COLORS = {
    "#142f46": DARK, "#142e42": DARK, "#202932": DARK, "#30404d": DARK,
    "#dce8ec": LIGHT, "#dce5ec": LIGHT, "#ffffff": LIGHT, "#f0f0f0": LIGHT,
    "#c5e8f6": ("#aedcf0", "#a5c3d1"),  # 使用中
    "#087b72": ("#066a62", "#04524c"), "#00655d": ("#066a62", "#04524c"),
}


def shades(widget, color):
    rgb = [v // 257 for v in widget.winfo_rgb(color)]
    key = "#%02x%02x%02x" % tuple(rgb)
    if key in COLORS:
        return COLORS[key]
    # 線色色塊、黃色提醒：留著原本的顏色，只變亮或變暗
    dark = 299*rgb[0] + 587*rgb[1] + 114*rgb[2] < 140000
    goal, steps = (255, (0.18, 0.32)) if dark else (0, (0.1, 0.2))
    return tuple("#%02x%02x%02x" % tuple(round(v + (goal-v)*k) for v in rgb) for k in steps)


def sync(widget):
    """改過顏色或狀態後叫一次，讓反應跟上；灰色的不動。"""
    if not isinstance(widget, tk.Widget) or widget["state"] == "disabled":
        return
    over = getattr(widget, "over", False)
    hover, down = shades(widget, widget["bg"])
    widget.config(state="active" if over else "normal", activeforeground=widget["fg"],
                  activebackground=down if getattr(widget, "down", False) else hover)


def install(root):
    def handler(**change):
        def handle(event):
            w = event.widget
            if isinstance(w, tk.Widget):  # 指令可能已經把按鈕關掉
                for name, value in change.items():
                    setattr(w, name, value)
                try:
                    sync(w)
                except tk.TclError:
                    pass
        return handle

    for kind in ("Button", "Checkbutton", "Radiobutton"):
        for sequence, change in (("<Enter>", dict(over=True)), ("<Leave>", dict(over=False)),
                                 ("<ButtonPress-1>", dict(down=True)), ("<ButtonRelease-1>", dict(down=False)),
                                 ("<Unmap>", dict(over=False, down=False))):
            root.bind_class(kind, sequence, handler(**change), add="+")
