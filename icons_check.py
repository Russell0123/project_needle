"""工具圖示與 App 圖示：尺寸、顏色、彼此分得出來、真的掛上視窗。

會開視窗：python ../../control/quiet.py python -B -X utf8 icons_check.py [--shot 資料夾]
"""

import itertools
import sys
import time
import tkinter as tk
from pathlib import Path

from PIL import ImageColor

import icons
import review_feedback


def capture(root):
    """剛開的視窗可能還沒畫好，最多等兩秒。"""
    for _ in range(20):
        root.update()
        try:
            return review_feedback.capture(root)
        except OSError:
            time.sleep(0.1)
    return review_feedback.capture(root)


def ink(image):
    return {i for i, a in enumerate(image.getchannel("A").getdata()) if a > 128}


def image_check():
    for factor, size in ((1, 26), (1.25, 32), (1.5, 39), (2, 52)):
        shapes = {}
        for name in icons.TOOLS:
            for state, color in icons.COLORS.items():
                image = icons.tool_image(name, state, factor)
                assert image.size == (size, size), (name, factor, image.size)
                assert {p[:3] for p in image.getdata() if p[3]} == {ImageColor.getrgb(color)}, (name, state)
                left, top, right, bottom = image.getchannel("A").getbbox()
                assert min(left, top) >= 1 and max(right, bottom) <= size - 1, f"{name} 被切到 {image.getbbox()}"
                assert max(right-left, bottom-top) > size * 0.6, f"{name} 太小"
            shapes[name] = ink(image)
            assert 0.06 < len(shapes[name]) / size**2 < 0.4, f"{name} 只有線條，不是整塊"
        for a, b in itertools.combinations(shapes, 2):
            same = len(shapes[a] & shapes[b]) / len(shapes[a] | shapes[b])
            assert same < 0.5, f"{a}、{b} 太像"
    assert icons.TOOLS == ("選取", "節點", "鋼筆", "平移")
    for size in (16, 24, 32, 48, 256):
        image = icons.app_image(size)
        assert image.size == (size, size) and image.getpixel((0, 0))[3] < 128, "圓角要透明"
        pixels = [p for p in image.getdata() if p[3] > 200]
        assert image.getpixel((size // 5, size // 4))[:3] == ImageColor.getrgb(icons.GREEN)
        white = sum(min(p[:3]) > 200 for p in pixels) / size**2
        assert 0.05 < white < 0.35, (size, white)
    print("通過  四個工具、三種顏色、四種縮放；App 圖示五種大小")


def window_check(folder):
    for factor in (1, 1.5):
        root = tk.Tk()
        try:
            def px(n):
                return round(n * factor)

            root.configure(bg="#d8e2df")
            icons.set_app_icon(root)
            assert len(root.app_icons) == 6 and root.tk.call("wm", "iconphoto", root._w, "-default", *root.app_icons) == ""
            root.icons = icons.tools(root, factor)
            for column, (state, color) in enumerate(icons.COLORS.items()):
                for row, name in enumerate(icons.TOOLS):
                    on = state == "active"
                    box = tk.Frame(root, width=px(68), height=px(64), bg="white" if on else "#d8e2df",
                                   highlightthickness=1, highlightbackground=icons.GREEN if on else "#d8e2df")
                    box.grid(row=row, column=column, padx=px(8), pady=px(3))
                    box.pack_propagate(False)
                    tk.Label(box, image=root.icons[name, state], text=name, compound="top", fg=color, bg=box["bg"],
                             font=("Microsoft JhengHei UI", -px(13), "bold" if on else "normal")).pack(expand=True)
            shown = [icons.ImageTk.PhotoImage(icons.app_image(n), master=root) for n in (16, 24, 32, 48, 128)]
            for row, image in enumerate(shown):
                tk.Label(root, image=image, bg="white").grid(row=row, column=4, padx=px(12), pady=px(3))
            root.update()
            shot = capture(root)
            assert ImageColor.getrgb(icons.GREEN) in set(shot.getdata())
            if folder:
                shot.save(folder / f"icons-{factor*100:.0f}.png")
        finally:
            root.destroy()
    print("通過  100%、150% 真的畫在視窗上，App 圖示已掛上")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    image_check()
    folder = Path(sys.argv[sys.argv.index("--shot") + 1]) if "--shot" in sys.argv else None
    window_check(folder)
    print("PASS icons")
