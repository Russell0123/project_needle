"""Project Needle desktop. Only the adapter below depends on PN03."""

import json
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox
from copy import deepcopy
from pathlib import Path
from tempfile import NamedTemporaryFile
from datetime import datetime

from pn03.needle import plan, export

DEMO = Path(__file__).parent / "pn03/demo.json"
INK = "#17354a"
TEAL = "#00776c"


def origin(o):
    if "box" in o:
        return o["box"][:2]
    return [min(axis) for axis in zip(*o["points"])]


def changed(data, index, fields):
    result = deepcopy(data)
    obj = result["objects"][index]
    obj["color"] = fields["color"].strip()
    for key in ("step", "pitch"):
        if key in obj:
            obj[key] = float(fields[key])
    delta = [float(fields[key]) - old for key, old in zip(("x", "y"), origin(obj))]
    if any(delta):

        def move(coords):
            return [round(v + delta[i % 2], 10) for i, v in enumerate(coords)]

        if "box" in obj:
            obj["box"] = move(obj["box"])
        else:
            obj["points"] = [move(p) for p in obj["points"]]
    plan(result)
    return result


class Editor(tk.Tk):
    def __init__(self):
        super().__init__()
        self.geometry("1060x700")
        self.minsize(900, 600)
        family = (
            "Microsoft JhengHei"
            if self.tk.call("tk", "windowingsystem") == "win32"
            else "Noto Sans CJK TC"
        )
        self.option_add("*Font", (family, 10))
        self.configure(bg="#edf3f5")
        bar = tk.Frame(self, bg=INK, padx=18, pady=14)
        bar.pack(fill="x")
        tk.Label(
            bar,
            text="NEEDLE   /   刺繡工作室",
            font=(family, 15, "bold"),
            bg=INK,
            fg="white",
        ).pack(side="left", padx=10)
        self.buttons = {}
        for name, action in [
            ("範例", lambda: self.load(DEMO)),
            ("開啟", self.open_file),
            ("另存", self.save),
            ("復原", self.undo),
            ("針跡預覽", self.toggle),
            ("匯出", self.output),
        ]:
            b = tk.Button(
                bar,
                text=name,
                command=action,
                relief="flat",
                bg=TEAL if name == "匯出" else INK,
                fg="white",
                padx=14,
                pady=5,
            )
            b.pack(side="left", padx=3)
            self.buttons[name] = b
        self.status = tk.Label(self, bg=INK, fg="white", anchor="w", padx=20, pady=9)
        self.status.pack(side="bottom", fill="x")
        panel = tk.Frame(self, bg="white", padx=20, pady=12)
        panel.pack(side="right", fill="y")

        def heading(title):
            tk.Label(
                panel,
                text=title,
                anchor="w",
                fg=INK,
                bg="white",
                font=(family, 12, "bold"),
            ).pack(fill="x", pady=7)

        heading("繡製順序")
        self.rows = tk.Listbox(
            panel,
            width=30,
            height=5,
            exportselection=False,
            selectbackground=TEAL,
            relief="flat",
            bg="#edf3f5",
            activestyle="none",
        )
        self.rows.pack(fill="x")
        self.rows.bind("<<ListboxSelect>>", self.pick)
        self.heading = tk.Label(
            panel, bg="white", fg=INK, anchor="w", font=(family, 12, "bold")
        )
        self.heading.pack(fill="x", pady=12)
        self.vars = {}
        for key, label in [
            ("color", "線色"),
            ("step", "針距  0.2–5"),
            ("pitch", "行距  0.1–5"),
            ("x", "左緣 X"),
            ("y", "上緣 Y"),
        ]:
            row = tk.Frame(panel, bg="white")
            row.pack(fill="x", pady=4)
            var = self.vars[key] = tk.StringVar()
            entry = tk.Entry(row, width=11, textvariable=var)
            entry.pack(side="right")
            if key == "pitch":
                self.pitch = entry
            if key == "color":
                self.swatch = tk.Button(
                    row, text="選色…", command=self.choose, fg="white", relief="flat"
                )
                self.swatch.pack(side="left")
            else:
                tk.Label(row, text=label, bg="white", fg=INK).pack(side="left")
        self.apply_button = tk.Button(
            panel,
            text="套用變更  ↵",
            command=self.apply_fields,
            bg=TEAL,
            fg="white",
            relief="flat",
            pady=7,
        )
        self.apply_button.pack(fill="x", pady=10)
        tk.Label(
            panel,
            text="單位 mm    •    左上為原點\n點選圖形或清單即可切換物件",
            justify="left",
            fg="#50677a",
            bg="white",
        ).pack(anchor="w")
        self.info = tk.Label(self, bg="#edf3f5", fg=INK, pady=12)
        self.info.pack(fill="x")
        self.canvas = tk.Canvas(self, bg="#edf3f5", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.preview = False
        self.load(DEMO)
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self.bind("<Return>", lambda e: self.apply_fields())
        self.bind("<Control-z>", lambda e: self.undo())
        self.protocol("WM_DELETE_WINDOW", lambda: self.discard() and self.destroy())

    def fields(self):
        return {k: v.get() for k, v in self.vars.items()}

    def discard(self):
        return (
            not hasattr(self, "data")
            or (self.data == self.saved and self.fields() == self.initial)
            or messagebox.askyesno("尚未儲存", "放棄未儲存的變更？")
        )

    def load(self, path):
        if not self.discard():
            return
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            plan(data)
        except Exception as exc:
            return messagebox.showerror("無法開啟", str(exc))
        self.data = self.saved = data
        self.history = []
        self.preview = False
        self.title("Project Needle  •  " + path.name)
        self.rows.delete(0, "end")
        for i, o in enumerate(data["objects"]):
            self.rows.insert(
                "end",
                f"  {i + 1:02}    {o['id']}    ·    "
                + ("走針" if o["kind"] == "run" else "填繡"),
            )
        self.select(0)
        self.status.config(text="已開啟  " + str(path))

    def open_file(self):
        name = filedialog.askopenfilename(filetypes=[("Needle", "*.json")])
        if name:
            self.load(Path(name))

    def pick(self, event):
        indices = self.rows.curselection()
        if indices:
            self.select(indices[0], True)

    def select(self, i, commit=False):
        if commit and not self.apply_fields():
            i = self.index
        else:
            self.index = i
            o = self.data["objects"][i]
            x, y = origin(o)
            for k, v in self.vars.items():
                v.set(dict(o, x=x, y=y).get(k, ""))
            self.initial = self.fields()
            self.pitch.config(state="normal" if "pitch" in o else "disabled")
            self.draw()
        self.rows.selection_clear(0, "end")
        self.rows.selection_set(i)
        self.rows.see(i)

    def choose(self):
        color = colorchooser.askcolor(self.initial["color"])[1]
        if color:
            self.vars["color"].set(color)
            self.swatch.config(bg=color)

    def apply_fields(self):
        if self.fields() == self.initial:
            return True
        try:
            data = changed(self.data, self.index, self.fields())
        except Exception as exc:
            self.status.config(text=f"未套用，請檢查色碼、針距及 50 mm 邊界  •  {exc}")
            return False
        if data != self.data:
            self.history.append((self.data, self.index))
            self.data = data
        self.select(self.index)
        self.status.config(text="已套用，可按 Ctrl+Z 復原")
        return True

    def undo(self):
        if self.fields() != self.initial:
            self.select(self.index)
        elif self.history:
            self.data, i = self.history.pop()
            self.select(i)
        else:
            return
        self.status.config(text="已復原")

    def toggle(self):
        if self.apply_fields():
            self.preview = not self.preview
            self.draw()

    def draw(self):
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        s = max(1, (min(w, h) - 68) / 50)
        a, b = w / 2 - 25 * s, h / 2 - 25 * s
        c.create_rectangle(
            a, b, a + 50 * s, b + 50 * s, fill="white", outline="#afc9ce"
        )
        for n in range(0, 51, 5):
            x, y = a + n * s, b + n * s
            c.create_line(x, b, x, b + 50 * s, fill="#e8eff2")
            c.create_line(a, y, a + 50 * s, y, fill="#e8eff2")
            if n % 10 == 0:
                c.create_text(x, b - 17, text=n, fill="#547285")
                c.create_text(a - 18, y, text=n, fill="#547285")
        blocks, _ = plan(self.data)
        for i, (key, color, path) in enumerate(blocks):
            o = self.data["objects"][i]
            tag = f"obj{i}"
            if self.preview:
                pts = [
                    (a + (x + 250) * s / 10, b + (y + 250) * s / 10) for x, y in path
                ]
                c.create_line(*pts, fill=color, width=1.5, tags=tag)
                for x, y in pts:
                    c.create_oval(
                        x - 2, y - 2, x + 2, y + 2, fill=color, outline="", tags=tag
                    )
            elif "box" in o:
                x, y, r, d = o["box"]
                c.create_rectangle(
                    a + x * s,
                    b + y * s,
                    a + r * s,
                    b + d * s,
                    fill=color,
                    outline="",
                    tags=tag,
                )
            else:
                c.create_line(
                    *[(a + x * s, b + y * s) for x, y in o["points"]],
                    fill=color,
                    width=4,
                    tags=tag,
                )
            c.tag_bind(tag, "<Button-1>", lambda e, j=i: self.select(j, True))
            if i == self.index:
                self.heading.config(text=f"{key}   /   {len(path)} 個落針點")
                self.swatch.config(
                    bg=color, fg="black" if int(color[3:5], 16) > 150 else "white"
                )
                x, y, r, d = c.bbox(tag)
                c.create_rectangle(
                    x - 3,
                    y - 3,
                    r + 3,
                    d + 3,
                    dash=(4, 3),
                    outline=TEAL,
                    state="disabled",
                )
        self.buttons["針跡預覽"].config(text="返回設計" if self.preview else "針跡預覽")
        self.info.config(
            text=("落針預覽" if self.preview else "物件設計")
            + f"     /     50 × 50 mm     /     {len(blocks)} 個物件     /     {sum(len(p) for _, _, p in blocks)} 個落針點"
        )

    def save(self):
        if not self.apply_fields():
            return
        name = filedialog.asksaveasfilename(
            defaultextension=".json", filetypes=[("Needle", "*.json")]
        )
        if name:
            path = Path(name)
            try:
                with NamedTemporaryFile(
                    "w", dir=path.parent, delete=False, encoding="utf8"
                ) as f:
                    json.dump(self.data, f, indent=2)
                Path(f.name).replace(path)
            except OSError as exc:
                return messagebox.showerror("儲存失敗", str(exc))
            self.saved = self.data
            self.title("Project Needle  •  " + path.name)
            self.status.config(text="已儲存  " + name)

    def output(self):
        if not self.apply_fields():
            return
        name = filedialog.askdirectory(title="選擇匯出位置，將建立新資料夾")
        if name:
            folder = Path(name) / datetime.now().strftime("Needle-%Y%m%d-%H%M%S-%f")
            try:
                folder.mkdir()
                export(self.data, folder)
            except Exception as exc:
                return messagebox.showerror("匯出失敗", str(exc))
            self.status.config(text="已匯出  " + str(folder))


if __name__ == "__main__":
    Editor().mainloop()
