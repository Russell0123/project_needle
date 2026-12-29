"""「產生外框」視窗：選針法、針長、顏色，在選取的物件後面加一圈貼邊的線。"""

import tkinter as tk
from tkinter import colorchooser

import feedback
import outline
from machine_panel import place
from studio_core import execute
from studio_geometry import holes

INK = "#142f46"
PAIR = ("#c0392b", "#142f46")  # 預設色；和原件一樣就用下一個


def panel(app):
    if app.busy or not app.ready():
        return
    if app.index < 0 or app.doc["objects"][app.index]["kind"] not in outline.SOURCES:
        app.tell("先選一件平包針或填針，再產生外框")
        return
    doc, index = app.doc, app.index
    obj = doc["objects"][index]
    w = app.outline_window = tk.Toplevel(app)
    w.title("產生外框")
    w.transient(app)
    w.resizable(False, False)
    w.configure(padx=18, pady=14, bg="white")

    def row(title):
        line = tk.Frame(w, bg="white")
        line.pack(anchor="w", fill="x", pady=4)
        tk.Label(line, text=title, width=8, anchor="w", bg="white", fg=INK).pack(side="left")
        return line

    tk.Label(w, text=f"沿第 {index+1} 件的邊緣描一圈，排在它後面", bg="white", fg=INK).pack(anchor="w", pady=(0, 6))
    kind = app.outline_kind = tk.StringVar(w, "run")
    line = row("針法")
    for key, label in (("run", "平針"), ("bean", "三次繡（較粗）")):
        tk.Radiobutton(line, text=label, value=key, variable=kind, bg="white").pack(side="left", padx=(0, 8))
    line = row("針長 mm")
    step = app.outline_step = tk.StringVar(w, "1.7")  # 第 66 集用 1.70，轉彎較貼
    entry = tk.Entry(line, textvariable=step, width=6)
    entry.pack(side="left")
    line = row("顏色")
    own = obj["color"]
    color = app.outline_color = tk.StringVar(w, next(c for c in PAIR if c.upper() != own.upper()))
    same = app.outline_same = tk.BooleanVar(w, False)

    def paint(*args):
        ink = own if same.get() else color.get()
        r, g, b = (int(ink[n:n+2], 16) for n in (1, 3, 5))
        if same.get() and holes(obj):
            hint.pack(anchor="w", pady=(4, 0))
        else:
            hint.pack_forget()
        swatch.config(text=ink, bg=ink, fg="black" if 299*r + 587*g + 114*b > 140000 else "white",
                      state="disabled" if same.get() else "normal", disabledforeground="#888")
        feedback.sync(swatch)

    def choose():
        picked = colorchooser.askcolor(color.get(), parent=w)[1]
        if picked:
            color.set(picked)
            paint()

    hint = app.outline_hint = tk.Label(w, text="洞角可能壓線，打樣包可能停下，建議換色", bg="white",
                                       fg="#7a4a00", wraplength=300, justify="left")
    swatch = tk.Button(line, command=choose, width=9)
    swatch.pack(side="left")
    tk.Checkbutton(line, text="和原件同色", variable=same, command=paint, bg="white").pack(side="left", padx=8)
    paint()
    hole = app.outline_hole = tk.BooleanVar(w, bool(holes(obj)))
    if holes(obj):
        tk.Checkbutton(row("孔洞"), text="連孔洞的邊也描一圈", variable=hole, bg="white").pack(side="left")
    error = app.outline_error = tk.Label(w, fg="#932222", bg="white", wraplength=300, justify="left")

    def make(event=None):
        try:
            try:
                size = float(step.get())
            except ValueError:
                raise ValueError("針長請填數字") from None
            new = execute(doc, "outline", index=index, kind=kind.get(), step=size, hole=hole.get(),
                          color=own if same.get() else color.get())
        except ValueError as exc:
            error.config(text=str(exc).replace("針距 mm", "針長"))
            error.pack(anchor="w")
            return "break"
        count = len(new["objects"]) - len(doc["objects"])
        w.destroy()
        app.commit(new, index + 1)
        app.tell(f"已在第 {index+1} 件後面加上{f'內外 {count} 圈' if count > 1 else ''}外框。"
                 "外框是獨立物件，之後改原件，它不會跟著變。")
        return "break"

    buttons = tk.Frame(w, bg="white")
    buttons.pack(side="bottom", anchor="e", pady=(10, 0))
    app.outline_make = tk.Button(buttons, text="產生外框", command=make, bg="#087b72", fg="white", padx=12, pady=4)
    app.outline_make.pack(side="left", padx=6)
    tk.Button(buttons, text="取消", command=w.destroy, bg="#dce8ec", fg=INK, padx=12, pady=4).pack(side="left")
    w.bind("<Return>", make)
    w.bind("<Escape>", lambda e: w.destroy())
    place(app, w, [obj])
    w.grab_set()
    entry.focus_set()
    entry.selection_range(0, "end")
