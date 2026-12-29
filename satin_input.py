"""Studio-only satin draft. The project always stores two same-direction rails."""
import math
import os
from pathlib import Path
import tkinter as tk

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
            reason = "太窄" if width < 0.4 else "太寬"
            detail = str(exc)
            if "0.4–10 mm" in detail and reason == "太寬":
                detail += "。支援寬帶的版本開啟長針分割即可（上限 20 mm）。"
            return f"第 {i+1} 對{reason}（{width:.2f} mm），{detail}"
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
        self.preferred = "rails" if saved == "rails" else "pairs"
        self.order = tk.StringVar(self, self.preferred)
        self.options = {}
        for value, label in (("pairs", "左右成對點"), ("rails", "先點完整左側，再點右側")):
            button = tk.Radiobutton(self, text=label, variable=self.order, value=value,
                                    command=self.choose, bg="white", fg="#142f46")
            button.pack(anchor="w")
            self.options[value] = button
        self.message = tk.Label(self, bg="white", fg="#842c00", justify="left",
                                wraplength=round(260*app.dpi_factor))
        self.message.pack(anchor="w", pady=6)
        self.error = ""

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
        for button in self.options.values():
            button.config(state="disabled" if points else "normal")
        self.left, self.right = rails(points, self.order.get())
        toggle = getattr(self.app, "split_toggle", None)
        if toggle is not None and not toggle.cget("command"):
            toggle.configure(command=self.app.draw)
        split = getattr(self.app, "split_draft", None)
        self.error = problem(self.left, self.right, bool(split and split.get()))
        self.message.config(text=self.error if points else "")
        if self.order.get() == "pairs":
            side = "右" if len(points) % 2 else "左"
            self.next_step = f"第 {len(points)//2+1} 對：點{side}側"
            guide = "沿色帶前進，每次先左再右。"
        else:
            self.next_step = f"分側輸入 · 已點 {len(points)} 點"
            guide = "先點完整左側，再同方向點右側。完成時前後各半。"
        self.app.instructions.config(
            text=f"{self.next_step}\n{guide}\n至少兩對。Enter 完成，Ctrl+Z 退一點，Esc 取消。"
        )

    def paint(self, canvas, screen):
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
