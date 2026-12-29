"""畫布上方和左側的毫米數字，跟著縮放、平移走。

    x0, y0 = self.screen(0, 0)
    ruler.draw(self.c, self.scale, x0, y0, self.dpi_factor)   # 圖案都畫完後再呼叫

平常貼著白布的邊。放大或拖動後白布的邊跑出畫布，就改停在畫布邊上，墊一條底色。
"""

FONT = "Microsoft JhengHei UI"
INK, MAT, TICK = "#1c2b2a", "#a9bbb6", "#50625f"
STEPS = (1, 2, 5, 10, 25, 50)  # 每幾 mm 標一個數字
MINOR = {1: None, 2: 1, 5: 1, 10: 5, 25: 5, 50: 10}  # 中間的短刻度
GAP = 40  # 兩個數字至少隔這麼遠；以下都是 100% 的像素
TOP, LEFT = 24, 30  # 停在畫布邊上時，底色條的高和寬
TAG, MARK = "ruler", "ruler-mark"  # 數字；刻度線和底色條


def step(scale, factor=1):
    """這個比例（每 mm 幾像素）該每幾 mm 標一次。"""
    return next((n for n in STEPS if n * scale >= GAP * factor), STEPS[-1])


def draw(canvas, scale, x0, y0, factor=1, size=50):
    """x0, y0 是白布左上角（0, 0 mm）在畫布上的位置。回傳每幾 mm 標一次。"""
    canvas.delete(TAG, MARK)
    width, height = canvas.winfo_width(), canvas.winfo_height()
    top, left = TOP * factor, LEFT * factor
    every = step(scale, factor)
    font = (FONT, -round(11 * factor))
    line = max(1, round(factor))
    # 數字和白布之間的那條線：白布邊，或畫布邊
    edge_x, edge_y = max(x0, left), max(y0, top)
    stuck_x, stuck_y = edge_x > x0, edge_y > y0
    if stuck_y:
        canvas.create_rectangle(0, 0, width, top, fill=MAT, outline="", tags=MARK)
    if stuck_x:
        canvas.create_rectangle(0, 0, left, height, fill=MAT, outline="", tags=MARK)

    def marks(gap):
        return range(0, size + 1, gap)

    def seen(at, low, high):
        return low - 0.5 <= at <= high

    # 停在邊上時，角落留給另一條尺，數字不能疊在一起
    low_x = left if stuck_x else 0
    low_y = top if stuck_y else 0
    for gap, long in ((MINOR[every], 3), (every, 6)):
        for mm in marks(gap) if gap else ():
            if long == 3 and (mm % every == 0 or gap * scale < 4 * factor):
                continue
            x, y = x0 + mm*scale, y0 + mm*scale
            if seen(x, low_x, width):
                canvas.create_line(x, edge_y - long*factor, x, edge_y, fill=TICK, width=line, tags=MARK)
            if seen(y, low_y, height):
                canvas.create_line(edge_x - long*factor, y, edge_x, y, fill=TICK, width=line, tags=MARK)
    for mm in marks(every):
        x, y = x0 + mm*scale, y0 + mm*scale
        # 停在邊上時，數字要整個露出來才畫
        near_x, near_y = (9*factor if stuck_x else 0), (7*factor if stuck_y else 0)
        if seen(x, low_x + near_x, width - 7*factor):
            canvas.create_text(x, edge_y - 14*factor, text=mm, font=font, fill=INK, tags=(TAG, "ruler-x"))
        if seen(y, low_y + near_y, height - 7*factor):
            canvas.create_text(edge_x - 9*factor, y, text=mm, anchor="e", font=font, fill=INK, tags=(TAG, "ruler-y"))
    return every
