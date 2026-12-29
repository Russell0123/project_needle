"""所有按鈕共用的滑過、按住反應；裝一次就管到每個視窗。

Windows 的 Tk 滑過時不會換色。這裡在滑過時把按鈕設成 active，用 activebackground 上色，
平常的底色完全不動，所以別處更新底色也不會把反應洗掉。
"""

import tkinter as tk

# 白字的綠色按鈕往白色靠會看不清，直接指定 (滑過, 按住)
FIXED = {"#087b72": ("#066a62", "#04524c"), "#00655d": ("#066a62", "#04524c")}


def shades(widget, back, ink):
    """由目前的底色往字色靠近，得到 (滑過, 按住)；換配色也會自動跟著變。"""
    base, goal = ([v // 257 for v in widget.winfo_rgb(c)] for c in (back, ink))
    key = "#%02x%02x%02x" % tuple(base)
    return FIXED.get(key) or tuple(
        "#%02x%02x%02x" % tuple(round(v + (g-v)*k) for v, g in zip(base, goal)) for k in (0.12, 0.24))


def sync(widget):
    """改過顏色或狀態後叫一次，讓反應跟上；灰色的不動。"""
    if not isinstance(widget, tk.Widget) or widget["state"] == "disabled":
        return
    over = getattr(widget, "over", False)
    hover, down = shades(widget, widget["bg"], widget["fg"])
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
