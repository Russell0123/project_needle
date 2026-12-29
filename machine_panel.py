"""Inspect machine travel separately from the editable object requests."""

import json
import tkinter as tk
from tkinter import ttk
from dst_audit import records
from machine import PINNABLE, node_name
from studio_core import execute

MARKS = (("previous", "前一件結束", "#6b4aa0"), ("start", "開始", "#087b72"), ("end", "結束", "#b3420b"))


def paint_marks(app):
    """定位視窗開著時，在畫布標亮選到的節點。"""
    c = app.c
    c.delete("pin")
    spots = {}
    for obj, i, title, color in getattr(app, "pin_marks", ()):
        spots.setdefault(tuple(obj["points"][i]), []).append((obj, i, title, color))
    taken = []  # 圓點與標籤都不互相蓋住；兩件的接點常常就在隔壁
    for point, marks in spots.items():
        x, y = app.screen(*point)
        c.create_oval(x-9, y-9, x+9, y+9, fill=marks[0][3], outline="white", width=3, tags="pin")
        taken.append((x-10, y-10, x+10, y+10))
    for point, marks in spots.items():
        x, y = app.screen(*point)
        obj, _, _, color = marks[0]
        xs = [p[0] for p in obj["points"]]
        out = -1 if point[0] < (min(xs) + max(xs)) / 2 else 1
        text = c.create_text(x + 18*out, y, anchor="e" if out < 0 else "w", fill="white",
                             text="、".join(f"{t} {node_name(o, i)}" for o, i, t, _ in marks),
                             tags=("pin", "pin-label"))
        x0, y0, x1, y1 = c.bbox(text)
        x0, y0, x1, y1 = x0-5, y0-3, x1+5, y1+3
        for step in (0, -1, 1, -2, 2, -3, 3):
            dy = step * (y1-y0+4)
            box = (x0, y0+dy, x1, y1+dy)
            if not any(box[0] < r and l < box[2] and box[1] < b and t < box[3]
                       for l, t, r, b in taken):
                break
        taken.append(box)
        c.move(text, 0, dy)
        c.create_rectangle(*box, fill=color, outline="", tags=("pin", "pin-box"))
        c.tag_raise(text)


def place(app, w, objects):
    """放在程式視窗裡最不會蓋到這些節點的角落。"""
    w.update_idletasks()
    left, top = app.winfo_rootx(), app.winfo_rooty()
    width, height = w.winfo_reqwidth(), w.winfo_reqheight()
    dx, dy = app.c.winfo_rootx(), app.c.winfo_rooty()
    spots = [(x+dx, y+dy) for o in objects for x, y in (app.screen(*p) for p in o["points"])]
    corners = [(x, y) for x in (left + app.winfo_width() - width - 12, left + 12)
               for y in (top + 95, top + app.winfo_height() - height - 48)]

    def covered(corner):
        x, y = corner
        return sum(x-20 <= u <= x+width+20 and y-50 <= v <= y+height+20 for u, v in spots)

    x, y = min(corners, key=covered)
    w.geometry(f"+{max(x, left)}+{max(y, top)}")


def panel(app):
    if not app.ready() or app.index < 0 or app.busy:
        app.tell("請選取物件並完成編輯或重算")
        return
    obj = app.doc["objects"][app.index]
    c = obj.get("commands", {})
    w = app.machine_window = tk.Toplevel(app)
    w.title("起針與收針")
    w.transient(app)
    w.grab_set()
    w.configure(padx=16, pady=14, bg="white")

    def label(t):
        tk.Label(w, text=t, bg="white", fg="#142f46", justify="left").pack(anchor="w", pady=4)

    label(f"物件 {app.index + 1:02}   {obj['color']}")
    row = tk.Frame(w, bg="white")
    row.pack(anchor="w")
    combos = app.pin_boxes = {}
    targets = {}
    previous = app.doc["objects"][app.index - 1] if app.index else None
    if previous and previous["kind"] not in PINNABLE:
        previous = None
    if obj["kind"] in PINNABLE:
        def add(parent, key, title, target, current):
            tk.Label(parent, text=title, bg="white").pack(side="left")
            picked = tk.StringVar(w)
            box = combos[key] = ttk.Combobox(
                parent, state="readonly", width=20, textvariable=picked,
                values=["自動"] + [
                    f"{node_name(target, i)}   ({x:g}, {y:g})"
                    for i, (x, y) in enumerate(target["points"])
                ],
            )
            box.picked = picked
            box.current(current + 1)
            box.pack(side="left", padx=6)
            targets[key] = target

        for key, title in [("start", "開始"), ("end", "結束")]:
            add(row, key, title, obj, c.get(key, -1))
        if previous:
            above = tk.Frame(w, bg="white")
            above.pack(anchor="w", pady=4)
            add(above, "previous", f"前一件（物件 {app.index:02}）的結束", previous,
                previous.get("commands", {}).get("end", -1))
        if obj["kind"] == "satin":
            label("自動會挑離鄰件最近的位置。" + (
                "若只改這裡的開始，跳針可能變長，\n請把前一件的結束也選在旁邊。"
                if previous else "只改這裡，跳針可能變長。"))
    else:
        label("這種針法從第一點繡到最後一點。\n要從另一頭開始繡，請按「套用並反轉走線」。"
              if obj["kind"] in ("run", "bean") else
              "這種針法的起針和收針由程式決定。\n要自己選位置，請改用填針或平包針。")
    trim = tk.BooleanVar(w, c.get("trim", False))
    app.trim_box = tk.Checkbutton(
        w, text="物件後請求剪線（實機結果未知）", variable=trim, bg="white"
    )
    app.trim_box.pack(anchor="w")

    def save(reverse=False):
        settings = {k: b.current() - 1 for k, b in combos.items()
                    if k != "previous" and b.current() > 0}
        if trim.get():
            settings["trim"] = True
        doc = app.doc
        try:
            if "previous" in combos:
                before = previous.get("commands", {})
                after = {k: v for k, v in before.items() if k != "end"}
                if combos["previous"].current() > 0:
                    after["end"] = combos["previous"].current() - 1
                if after != before:
                    doc = execute(doc, "commands", index=app.index - 1, settings=after)
            doc = execute(doc, "commands", index=app.index, settings=settings)
        except Exception as e:
            app.tell(e)
            return
        app.commit(doc)  # 兩件一起改，復原一次就回來
        if reverse:
            app.change("reverse")
        w.destroy()

    def mark(*args):
        app.pin_marks = [(targets[k], combos[k].current() - 1, title, color)
                         for k, title, color in MARKS if k in combos and combos[k].current() > 0]
        paint_marks(app)

    def closed(event):
        if event.widget is w:
            app.pin_marks = []
            app.c.delete("pin")

    for box in combos.values():
        box.picked.trace_add("write", mark)
    mark()
    w.bind("<Destroy>", closed)

    actions = tk.Frame(w, bg="white")
    actions.pack(anchor="w", pady=6)
    app.button(actions, "套用", save, "#087b72")
    if obj["kind"] in ("run", "bean"):
        app.button(actions, "套用並反轉走線", lambda: save(True))
    app.button(actions, "關閉視窗", w.destroy)
    if app.cache is None:
        label("重算預覽後再打開，這裡可以看詳細跳針資料。")
        place(app, w, [o for o in (obj, previous) if o])
        return
    report = json.loads((app.cache / "audit.json").read_text())
    hits = (report["hole"] or {}).get("jump_segments", [])
    title = "詳細跳針資料" + (f"（{len(hits)} 筆跨過孔洞）" if hits else "")
    details = tk.Frame(w, bg="white")

    def toggle():
        shown = bool(details.winfo_manager())
        details.pack_forget() if shown else details.pack(fill="both", expand=True)
        fold.config(text=("▸ " if shown else "▾ ") + title)
        place(app, w, [o for o in (obj, previous) if o])

    fold = app.travel_toggle = tk.Button(
        w, text="▸ " + title, command=toggle, anchor="w", relief="flat", bd=0, padx=0, pady=4,
        bg="white", fg="#142f46", activebackground="#cfdcd8", activeforeground="#142f46", cursor="hand2")
    fold.pack(fill="x")
    for text in ("上次重算的 DST：全圖的跳針、換色，和每個色段的第一針、最後一針",
                 "機器座標 mm，Y 向下。一個色段可能有好幾件。橘色是跨過孔洞的跳針，有沒有剪線不確定。"):
        tk.Label(details, text=text, bg="white", fg="#142f46", justify="left").pack(anchor="w", pady=4)
    frame = tk.Frame(details)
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
    place(app, w, [o for o in (obj, previous) if o])
