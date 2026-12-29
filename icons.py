"""工具圖示與 App 圖示，全部用程式畫，不讀圖檔。

    self.icons = icons.tools(self, self.dpi_factor)      # 要自己留著，Tk 才不會丟掉
    button.configure(image=self.icons["鋼筆", "active"], compound="top")
    icons.set_app_icon(self)
"""

from PIL import Image, ImageDraw, ImageTk

SIZE = 26  # 100% 時的像素；其他縮放乘 dpi_factor
COLORS = {"normal": "#1c2b2a", "active": "#065f57", "disabled": "#83928f"}
GREEN = "#087b72"
BOX = 24  # 下面座標的畫布大小
STROKE = 1.7
SMOOTH = 8  # 先畫大再縮小，邊緣才平滑


def bend(a, b, c, d, n=24):
    """三次貝茲曲線上的點。"""
    result = []
    for i in range(n + 1):
        t = i / n
        q = 1 - t
        result.append(tuple(q**3*w + 3*q*q*t*x + 3*q*t*t*y + t**3*z for w, x, y, z in zip(a, b, c, d)))
    return result


def finger(x, y, r=1.5):
    """手指頂端的半圓，從左到右。"""
    k = r * 4 / 3
    return bend((x, y), (x, y - k), (x + 2*r, y - k), (x + 2*r, y))


def square(x, y, half=2):
    return [(x-half, y-half), (x+half, y-half), (x+half, y+half), (x-half, y+half), (x-half, y-half)]


# 每個圖示是幾條線；線條頭尾相同就是封閉的
LINES = {
    "選取": [[(6.5, 3.5), (18.5, 13.2), (12.6, 14), (9.6, 19.6), (6.5, 3.5)]],
    "節點": [bend((5, 17), (5, 9.5), (9.5, 5), (17, 5)), square(5, 19), square(19, 5)],
    "鋼筆": [
        [(4, 20), (7.2, 10.2), (13.4, 6.4), (17.6, 10.6), (13.8, 16.8), (4, 20)],
        [(4, 20), (10.2, 13.8)],
        [(13.4, 6.4), (16.2, 3.6), (20.4, 7.8), (17.6, 10.6)],
    ],
    "平移": [
        [(8, 13.5), *finger(8, 6), (11, 11.2)],
        [(11, 6), *finger(11, 4.6), (14, 11.2)],
        [(14, 6), *finger(14, 6), (17, 11.8)],
        [(17, 8.6), *finger(17, 8.6, 1.3), (19.6, 14.4),
         *bend((19.6, 14.4), (19.6, 18.6), (17, 20.8), (13.4, 20.8)),
         *bend((13.4, 20.8), (9.6, 20.8), (8.2, 18.8), (4.6, 14.4)),
         *bend((4.6, 14.4), (3.6, 12.9), (5.6, 11.3), (6.9, 12.5)), (8, 13.5)],
    ],
}
DOTS = {"鋼筆": [(10.8, 13.2, 1.5)]}
TOOLS = tuple(LINES)


def stroke(draw, points, scale, width, ink):
    """圓頭圓角的線。"""
    spots = [(x*scale, y*scale) for x, y in points]
    half = width * scale / 2
    draw.line(spots, fill=ink, width=round(half * 2))
    for x, y in spots:
        draw.ellipse((x-half, y-half, x+half, y+half), fill=ink)


def tool_image(name, state="normal", factor=1):
    """一個工具圖示，透明底的 PIL 圖。"""
    size = round(SIZE * factor)
    mask = Image.new("L", (size*SMOOTH, size*SMOOTH))
    draw = ImageDraw.Draw(mask)
    scale = size * SMOOTH / BOX
    for line in LINES[name]:
        stroke(draw, line, scale, STROKE, 255)
    for x, y, r in DOTS.get(name, ()):
        draw.ellipse([v*scale for v in (x-r, y-r, x+r, y+r)], fill=255)
    image = Image.new("RGBA", (size, size), COLORS[state])
    image.putalpha(mask.resize((size, size), Image.BOX))
    return image


def tools(master, factor=1):
    """{(工具, 狀態): Tk 圖}。"""
    return {(name, state): ImageTk.PhotoImage(tool_image(name, state, factor), master=master)
            for name in TOOLS for state in COLORS}


def app_image(size):
    """綠底、白針、一段線。小尺寸畫粗一點並省略針眼，才看得清楚。"""
    full = size * SMOOTH
    image = Image.new("RGBA", (full, full))
    draw = ImageDraw.Draw(image)
    s = full / 64
    draw.rounded_rectangle((0, 0, full-1, full-1), radius=13*s, fill=GREEN)
    small = size <= 24
    half = 5.4 if small else 4.2
    # 針由右上的針尾斜到左下的針尖
    tail, tip = (46, 17), (13, 53)
    dx, dy = tip[0]-tail[0], tip[1]-tail[1]
    far = (dx*dx + dy*dy) ** .5
    nx, ny = -dy/far*half, dx/far*half
    thread = [*bend((46, 17), (58, 24), (57, 40), (45, 41)), *bend((45, 41), (35, 42), (36, 54), (50, 54))]
    stroke(draw, thread, s, 5 if small else 3, "white")
    draw.polygon([(x*s, y*s) for x, y in ((tail[0]+nx, tail[1]+ny), tip, (tail[0]-nx, tail[1]-ny))], fill="white")
    draw.ellipse([v*s for v in (tail[0]-half, tail[1]-half, tail[0]+half, tail[1]+half)], fill="white")
    if not small:
        stroke(draw, [(46.3, 16.7), (42.6, 20.7)], s, 2.6, GREEN)
    return image.resize((size, size), Image.BOX)


def set_app_icon(window):
    """換掉 Tk 的羽毛；之後開的子視窗也一起換。"""
    window.app_icons = [ImageTk.PhotoImage(app_image(n), master=window) for n in (256, 64, 48, 32, 24, 16)]
    window.iconphoto(True, *window.app_icons)
