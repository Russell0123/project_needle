"""Inspect machine travel separately from the editable object requests."""

import json
import tkinter as tk
from tkinter import ttk
from dst_audit import records
from machine import PINNABLE, node_name


def panel(app):
    if not app.ready() or app.index < 0 or app.busy:
        app.tell("請選取物件並完成編輯或重算")
        return
    obj = app.doc["objects"][app.index]
    c = obj.get("commands", {})
    w = app.machine_window = tk.Toplevel(app)
    w.title("定位與移動")
    w.transient(app)
    w.grab_set()
    w.geometry("+100+95")
    w.configure(padx=16, pady=14, bg="white")

    def label(t):
        tk.Label(w, text=t, bg="white", fg="#142f46").pack(anchor="w", pady=4)

    label(f"物件 {app.index + 1:02}   {obj['color']}    ｜    設計座標 mm，左上為原點")
    row = tk.Frame(w, bg="white")
    row.pack(anchor="w")
    combos = app.pin_boxes = {}
    if obj["kind"] in PINNABLE:
        choices = ["自動"] + [
            f"{node_name(obj, i)}   ({x:g}, {y:g})"
            for i, (x, y) in enumerate(obj["points"])
        ]
        for key, title in [("start", "開始"), ("end", "結束")]:
            tk.Label(row, text=title, bg="white").pack(side="left")
            box = combos[key] = ttk.Combobox(
                row, values=choices, state="readonly", width=20
            )
            box.current(c.get(key, -1) + 1)
            box.pack(side="left", padx=6)
        if obj["kind"] == "satin":
            label("自動會挑離鄰件最近的位置。要改開始，請把前一件的結束也選在旁邊，否則可能多跳一次。")
    else:
        label("節點定位限填針與平包針。平針、三次繡可反轉行進方向。")
    trim = tk.BooleanVar(w, c.get("trim", False))
    app.trim_box = tk.Checkbutton(
        w, text="物件後請求剪線（實機結果未知）", variable=trim, bg="white"
    )
    app.trim_box.pack(anchor="w")

    def save(reverse=False):
        settings = {k: b.current() - 1 for k, b in combos.items() if b.current() > 0}
        if trim.get():
            settings["trim"] = True
        if app.change("commands", settings=settings):
            if reverse:
                app.change("reverse")
            w.destroy()

    actions = tk.Frame(w, bg="white")
    actions.pack(anchor="w", pady=6)
    app.button(actions, "套用命令", save, "#087b72")
    if obj["kind"] in ("run", "bean"):
        app.button(actions, "套用並反轉走線", lambda: save(True))
    app.button(actions, "關閉視窗", w.destroy)
    if app.cache is None:
        label("套用後請重算預覽，再開此處核對移動。")
        return
    label("上次重算的 DST   ｜   全圖跳針、換色與每色段首末落針")
    label("機器座標 mm，Y 向下。色段內可能含多件。橘色為跨孔跳針，剪線未知。")
    frame = tk.Frame(w)
    frame.pack(fill="both", expand=True)
    table = app.travel = ttk.Treeview(
        frame,
        columns=("指令", "色段", "類別", "出發 X, Y", "到達 X, Y", "距離 mm"),
        show="headings",
        height=15,
    )
    for col, width in zip(table["columns"], [65, 78, 98, 138, 138, 85]):
        table.heading(col, text=col)
        table.column(col, width=width, anchor="center")
    table.tag_configure("hole", background="#ffdfb8")
    bar = ttk.Scrollbar(frame, command=table.yview)
    table.configure(yscrollcommand=bar.set)
    bar.pack(side="right", fill="y")
    table.pack(fill="both", expand=True)
    report = json.loads((app.cache / "audit.json").read_text())
    hits = (report["hole"] or {}).get("jump_segments", [])

    def xy(p):
        return f"{p[0] / 10:g}, {p[1] / 10:g}"

    seq = list(records((app.cache / "design.dst").read_bytes()))
    spans = {}
    section = 1
    for n, k, a, b in seq:
        if k == "change":
            section += 1
        elif k == "stitch":
            spans.setdefault(section, [n, n])[1] = n
    section = 1
    for n, k, a, b in seq:
        part = str(section)
        if k == "change":
            section += 1
            part += f" → {section}"
            kind = "換色"
        elif k == "jump":
            kind = "跳針"
        elif n in spans[section]:
            kind = "首針" if n == spans[section][0] else "末針"
        else:
            continue
        import math

        table.insert(
            "",
            "end",
            values=(n, part, kind, xy(a), xy(b), f"{math.dist(a, b) / 10:.2f}"),
            tags=("hole",) if n in hits else (),
        )
