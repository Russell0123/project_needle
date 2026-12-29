"""Studio-only satin draft. The project always stores two same-direction rails."""
import math
import os
from pathlib import Path
import tkinter as tk

import theme

import centerline
from studio_geometry import check_geometry, intersects, simple, closed_band


def rails(points, order):
    if order == "pairs":
        return points[::2], points[1::2]
    middle = (len(points) + 1) // 2
    return points[:middle], points[middle:]


def problem(left, right, split=False):
    if len(left) != len(right):
        return f"第 {len(left)} 對還缺右點。"
    closed = closed_band(left, right)
    for i, (a, b) in enumerate(zip(left, right)):
        # A single cross-section isolates width from outline checks.
        try:
            check_geometry(dict(kind="satin", points=[a, b], params={"split_mm": split}))
        except ValueError as exc:
            width = math.dist(a, b)
            if width < 0.4:
                back = "Ctrl+Z 退一點" if i == len(left)-1 else "Ctrl+Z 退回這一對"
                return f"第 {i+1} 對太窄（{width:.2f} mm）。尖端左右請隔開至少 0.4 mm，{back}。"
            if width > 20:
                return f"第 {i+1} 對太寬（{width:.2f} mm），上限 20 mm。"
            if width > 10:
                return (f"第 {i+1} 對太寬（{width:.2f} mm），超過 10 mm 開啟長針分割即可，"
                        "請勾選下方「長針分割 7 mm」。")
            return f"第 {i+1} 對：{exc}"
        if i == 0:
            continue
        if a == left[i-1] or b == right[i-1]:
            return f"第 {i+1} 對與上一對有重複點。"
        if intersects(left[i-1], a, right[i-1], b):
            return f"第 {i}、{i+1} 對之間左右交叉，請同方向點兩側。"
        for j in range(i):
            if closed and j == 0 and i == len(left)-1:
                continue
            if intersects(a, b, left[j], right[j]):
                return f"第 {j+1}、{i+1} 對連線交叉。"
    if len(left) < 2:
        return f"請補第 {len(left)+1} 對，至少要兩對。"
    if not closed and not simple(left + right[::-1]):
        for i in range(2, len(left)+1):
            if not simple(left[:i] + right[:i][::-1]):
                return f"到第 {i} 對時外框交叉或面積太小。"
    return ""


class SatinInput(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg="white")
        self.app = app
        base = Path(os.getenv("APPDATA") or Path.home() / ".config")
        self.path = base / "ProjectNeedle" / "satin-input.txt"
        try:
            saved = self.path.read_text(encoding="utf8").strip()
        except (OSError, UnicodeError):
            saved = ""
        self.preferred = saved if saved in ("rails", "center") else "pairs"
        self.order = tk.StringVar(self, self.preferred)
        self.options = {}
        for value, label in (("pairs", "左右成對點"), ("rails", "先點完整左側，再點右側"),
                             ("center", "畫中心線，設定寬度")):
            button = tk.Radiobutton(self, text=label, variable=self.order, value=value,
                                    command=self.choose, bg="white", fg="#1c2b2a")
            button.pack(anchor="w")
            self.options[value] = button
        self.band = tk.Frame(self, bg="white")  # 只有畫中心線時出現
        self.width = tk.StringVar(self, "3")
        self.smooth = tk.BooleanVar(self, True)
        tk.Label(self.band, text="寬度 mm", bg="white", fg="#1c2b2a").pack(side="left")
        self.width_box = tk.Entry(self.band, textvariable=self.width, width=6)
        self.width_box.pack(side="left", padx=6)
        self.width_box.bind("<Return>", self.width_done)
        self.curve = tk.Checkbutton(self.band, text="平滑曲線", variable=self.smooth,
                                    bg="white", command=app.draw)
        self.curve.pack(side="left")
        self.width.trace_add("write", lambda *args: app.mode == "satin" and app.draw())
        self.center = None
        self.message = tk.Label(self, bg="white", fg="#842c00", justify="left",
                                wraplength=round(260*app.dpi_factor))
        self.message.pack(anchor="w", pady=6)
        self.error = ""
        self.failed = None  # 分側輸入按完成沒過的那組點

    def width_done(self, event):
        self.app.c.focus_set()
        return "break"  # 在寬度欄按 Enter 只確認寬度，不要順便完成整件

    def choose(self):
        self.preferred = self.order.get()
        self.app.future.clear()
        self.app.draw()
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(self.preferred, encoding="utf8")
        except OSError:
            self.app.tell("輸入方式只在這次開啟期間保留。")

    def update_draft(self, points):
        center = self.order.get() == "center"
        if center and not self.band.winfo_manager():
            self.band.pack(before=self.message, anchor="w", pady=4)
        elif not center and self.band.winfo_manager():
            self.band.pack_forget()
        self.left, self.right = rails(points, self.order.get())
        toggle = getattr(self.app, "split_toggle", None)
        if toggle is not None and not toggle.cget("command"):
            toggle.configure(command=self.app.draw)
        split = getattr(self.app, "split_draft", None)
        split = bool(split and split.get())
        if center:
            message = self.check_center(points, split)
            self.next_step = f"中心線，已點 {len(points)} 點"
            guide = "沿著中間點一條線，色帶會照寬度往兩邊各長一半。"
        elif self.order.get() == "pairs":
            self.error = problem(self.left, self.right, split)
            message = self.error if points else ""
            side = "右" if len(points) % 2 else "左"
            self.next_step = f"第 {len(points)//2+1} 對：點{side}側"
            if "太窄" in message:
                self.next_step = "請先退回太窄的那一對"
            if "太寬" in message:
                message += "\n想先點完一側？直接改選上面的點法，已點的點會保留。"
            guide = "沿色帶前進，每次先左再右。"
        else:
            # 還不知道左側點到哪裡為止，所以按完成才檢查，也不先畫色帶。
            self.error = "左右至少各兩點。" if len(points) < 4 else ""
            message = self.check_rails(split) if points and points == self.failed else ""
            self.next_step = f"分側，已點 {len(points)} 點"
            guide = "先點完整左側，再同方向點右側，兩側點數要一樣。按完成時檢查。"
        # 還沒點完一對、還不到兩對，是正常進度，不用錯誤的顏色
        waiting = "還缺右點" in message or "請補第" in message
        self.message.config(fg=theme.MUTE if waiting else theme.RED)
        self.message.config(text=message)
        self.app.instructions.config(
            text=f"{guide}{'至少兩點' if center else '至少兩對'}。\n點錯按 Ctrl+Z。"
        )

    def check_center(self, points, split):
        self.parts = []
        try:
            width = float(self.width.get())
        except ValueError:
            self.center = None
            self.error = "寬度請填數字。"
            return self.error
        self.center = dict(points=points[:], width=width, left=0.5)
        self.error, self.parts = centerline.explain(self.center, self.smooth.get(), split)
        self.error = self.error.replace("請設為 7", "請勾選下方「長針分割 7 mm」")
        if "彎太急" in self.error and self.parts == [len(points)-2] and points != self.failed:
            # 最後一段的彎度要等下一點才定形，先不報錯，按完成再檢查
            self.error, self.parts = "", []
        return self.error if len(points) > 1 or self.error.startswith("寬度") else ""

    def paint_center(self, canvas, screen):
        line = self.left + self.right
        if self.center is None or len(line) < 2:
            return
        smooth = self.smooth.get()
        try:
            _, pts, (a, b), per = centerline.build(self.center, smooth)
            if centerline.LOW <= self.center["width"] <= centerline.HIGH:
                canvas.create_polygon(*[screen(*p) for p in a + b[::-1]], fill="#bde5df",
                                      outline="#145852", width=2, tags="satin-band")
        except (ValueError, OverflowError, tk.TclError):
            pts, per = line, 1
        canvas.create_line(*[screen(*p) for p in pts], dash=(4, 3), fill="#194584",
                           width=2, tags="satin-center")
        for part in self.parts:
            canvas.create_line(*[screen(*p) for p in pts[part*per:(part+1)*per+1]],
                               fill="#c0392b", width=5, tags="satin-trouble")

    def check_rails(self, split):
        if len(self.left) != len(self.right):
            return f"現在共 {len(self.left)+len(self.right)} 點，左右兩側的點數要一樣。"
        return problem(self.left, self.right, split)

    def finish_error(self, points):
        """按完成時的檢查；分側輸入到這時才逐對檢查。"""
        self.update_draft(points)
        if not self.error and self.order.get() != "pairs":
            self.failed = points[:]
            self.update_draft(points)
            return self.message.cget("text")
        return self.error

    def paint(self, canvas, screen):
        if self.order.get() == "center":
            self.paint_center(canvas, screen)
            return
        if self.order.get() == "rails":
            for i, point in enumerate(self.left + self.right, 1):
                x, y = screen(*point)
                canvas.create_text(x+9, y-9, text=i, anchor="sw", fill="#145852",
                                   tags="satin-number")
            return
        pairs = [(screen(*a), screen(*b)) for a, b in zip(self.left, self.right)]
        if len(pairs) >= 2:
            band = [p[0] for p in pairs] + [p[1] for p in reversed(pairs)]
            canvas.create_polygon(*band, fill="#bde5df", outline="#145852",
                                  width=2, tags="satin-band")
        for a, b in pairs:
            canvas.create_line(*a, *b, fill="#194584", width=2, tags="satin-pair")
        if len(self.left) > len(self.right) and pairs:
            canvas.create_line(*pairs[-1][0], *screen(*self.left[-1]),
                               dash=(4, 3), fill="#145852")
