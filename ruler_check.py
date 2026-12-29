"""毫米尺規：位置對得上白布、間距隨縮放變、拖動後停在邊上、數字不重疊。

會開視窗：python ../../control/quiet.py python -B -X utf8 ruler_check.py [--shot 資料夾]
"""

import sys
import time
import tkinter as tk
from pathlib import Path

import ruler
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


def numbers(c, axis):
    """[(幾 mm, 數字的外框)]。"""
    return [(int(c.itemcget(i, "text")), c.bbox(i)) for i in c.find_withtag(f"ruler-{axis}")]


def paint(c, scale, x0, y0, factor):
    """和 Studio 一樣的白布與格線，尺規最後畫。"""
    c.delete("all")
    size = 50 * scale
    c.create_rectangle(x0, y0, x0+size, y0+size, fill="white", outline="#c9d4d1")
    every = ruler.step(scale, factor)
    for mm in range(0, 51, every):
        c.create_line(x0+mm*scale, y0, x0+mm*scale, y0+size, fill="#e1e9e7")
        c.create_line(x0, y0+mm*scale, x0+size, y0+mm*scale, fill="#e1e9e7")
    got = ruler.draw(c, scale, x0, y0, factor)
    c.update()
    assert got == every
    return every


def check(c, scale, x0, y0, factor):
    every = paint(c, scale, x0, y0, factor)
    assert all(c.type(i) == "text" for i in c.find_withtag("ruler")), "ruler 標籤只給數字，舊檢查會數"
    width, height = c.winfo_width(), c.winfo_height()
    for axis, k, start in (("x", 0, x0), ("y", 1, y0)):
        found = numbers(c, axis)
        assert found, (axis, scale, "一個數字都沒有")
        for mm, box in found:
            assert mm % every == 0
            # 中心要對準那一格（文字外框取整數，容許 1.5 像素）
            assert abs((box[k] + box[k+2]) / 2 - start - mm*scale) <= 1.5 * factor, (axis, mm, box)
            assert box[0] >= 0 and box[1] >= 0 and box[2] <= width and box[3] <= height, f"{axis} {mm} 被切到"
        for (_, a), (_, b) in zip(found, found[1:]):
            assert b[k] - a[k+2] > 4 * factor, f"{axis} 兩個數字太擠"
        assert [mm for mm, _ in found] == list(range(found[0][0], found[-1][0] + 1, every)), "中間漏了數字"
    for _, a in numbers(c, "x"):
        for _, b in numbers(c, "y"):
            assert a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1], "角落兩條尺疊在一起"
    return every


def main(folder):
    assert [ruler.step(s) for s in (0.7, 2, 4, 8, 10, 20, 40, 60)] == [50, 25, 10, 5, 5, 2, 1, 1]
    assert ruler.step(10, 1.5) == 10 and ruler.step(15, 1.5) == 5, "高解析度要連間距一起放大"
    root = tk.Tk()
    try:
        c = tk.Canvas(root, bg=ruler.MAT, highlightthickness=0)
        c.pack()
        for factor in (1, 1.5):
            w, h = round(870 * factor), round(596 * factor)
            c.configure(width=w, height=h)
            root.update()
            base = (min(w, h) - 62*factor) / 50
            home = (w/2 - 25*base, h/2 - 25*base)
            assert check(c, base, *home, factor) == 5
            assert len(c.find_withtag("ruler")) == 22, "原尺寸是 0–50 每 5 mm 一個，上下各 11 個"
            # 平常貼著白布，不是貼著畫布邊
            assert all(home[1] - 24*factor < box[1] and box[3] <= home[1] for _, box in numbers(c, "x"))
            assert all(box[2] <= home[0] and home[0] - box[0] < 32*factor for _, box in numbers(c, "y"))
            if folder:
                capture(root).save(folder / f"ruler-{factor*100:.0f}.png")
            before = {mm: box[0] for mm, box in numbers(c, "x")}
            check(c, base, home[0] + 37, home[1], factor)
            assert all(abs(box[0] - before[mm] - 37) <= 1 for mm, box in numbers(c, "x")), "平移要跟著走"
            count = len(c.find_all())
            ruler.draw(c, base, home[0] + 37, home[1], factor)
            assert len(c.find_all()) == count, "重畫不能越疊越多"
            seen = set()
            for zoom in (0.4, 0.64, 1, 1.25, 1.95, 3, 4.8, 6):
                scale = base * zoom
                for dx, dy in ((0, 0), (-300, 0), (0, -260), (-310, -270), (180, 150)):
                    x0, y0 = w/2 + dx*factor - 25*scale, h/2 + dy*factor - 25*scale
                    if x0 + 50*scale < 120*factor or y0 + 50*scale < 120*factor:
                        continue
                    seen.add(check(c, scale, x0, y0, factor))
                    if x0 < 0:  # 白布左邊跑出去了，數字停在畫布邊、下面有底色
                        assert all(box[2] <= ruler.LEFT * factor for _, box in numbers(c, "y"))
            assert {1, 2, 5, 10} <= seen, seen
            scale = base * 3
            check(c, scale, w/2 - 27.3*scale, h/2 - 24*scale, factor)
            if folder:
                capture(root).save(folder / f"ruler-zoom-{factor*100:.0f}.png")
    finally:
        root.destroy()
    print("通過  100%、150%：對準、平移、八種縮放、停在邊上、不重疊")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(Path(sys.argv[sys.argv.index("--shot") + 1]) if "--shot" in sys.argv else None)
    print("PASS ruler")
