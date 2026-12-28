"""Studio view controls. All geometry stays in design millimetres."""

import os
import tkinter as tk
from tkinter import ttk
from PIL import ImageTk

import production

DARK = "#202932"
RAIL = "#30404d"
TEAL = "#087b72"
PAPER = "#dce5ec"


def window_sizes(width, height, factor):
    # Reserve room for borders, title bar and taskbar in device pixels.
    initial = (min(round(1440 * factor), width - round(24 * factor)),
               min(round(1040 * factor), height - round(76 * factor)))
    minimum = (min(round(980 * factor), initial[0]),
               min(round(620 * factor), initial[1]))
    return initial, minimum


class Workspace:
    def layout(self, family, kinds, closed):
        self.dpi_factor = self.winfo_pixels("1i") / 96 if os.name == "nt" else 1
        initial, minimum = window_sizes(
            self.winfo_screenwidth(), self.winfo_screenheight(), self.dpi_factor
        )
        self.geometry("%dx%d" % initial)
        self.minsize(*minimum)
        self.family = family
        self.zoom = 1
        self.dx = self.dy = 0
        self.panning = False
        self.anchor = None
        self.ref_visible = tk.BooleanVar(value=True)
        self.scale = 10
        self.cx, self.cy = 280, 276
        footer = tk.Frame(self, bg=DARK)
        footer.pack(side="bottom", fill="x")
        self.loc = tk.Label(footer, width=23, bg=DARK, fg="#a5dcd7")
        self.loc.pack(side="right")
        self.status = tk.Label(
            footer,
            text="匯入底圖或 SVG，選擇左側針法開始描圖。",
            anchor="w",
            bg=DARK,
            fg="white",
            padx=14,
            pady=6,
        )
        self.status.pack(fill="x")
        header = tk.Frame(self, bg=RAIL, padx=8, pady=4)
        header.pack(fill="x")
        self.button(header, "選取", lambda: self.tool(False), RAIL)
        self.button(header, "平移", lambda: self.tool(True), RAIL)
        self.button(header, "－", lambda: self.magnify(0.8), RAIL)
        self.percent = tk.Label(header, bg=DARK, fg="white", width=6)
        self.percent.pack(side="left")
        self.button(header, "＋", lambda: self.magnify(1.25), RAIL)
        self.button(header, "適合視窗", self.fit, RAIL)
        self.info = tk.Label(header, bg=RAIL, fg="#cde2ed", padx=10)
        self.info.pack(side="left")
        self.state_label = tk.Label(header, bg=RAIL, fg="#ffe0a4")
        self.state_label.pack(side="right", padx=10)

        side = tk.Frame(self, bg="white", padx=12, pady=8)
        side.pack(side="right", fill="y")

        def heading(text):
            label = tk.Label(
                side, text=text, font=(family, 11, "bold"), fg=RAIL, bg="white"
            )
            label.pack(anchor="w", pady=4)
            return label

        heading("圖層與物件    /    繡製順序")
        self.layer = ttk.Combobox(side, state="readonly", width=30)
        self.layer.pack(fill="x", pady=3)
        self.layer.bind("<<ComboboxSelected>>", self.jump_layer)
        self.layer_summary = tk.Label(side, bg="white", fg=RAIL, anchor="w")
        self.layer_summary.pack(fill="x")
        self.layer_member = ttk.Combobox(side, state="readonly", width=30)
        self.layer_member.pack(fill="x", pady=(0, 3))
        self.layer_member.bind("<<ComboboxSelected>>", self.jump_layer_member)
        self.ref_toggle = tk.Checkbutton(
            side,
            text="顯示參考底圖",
            variable=self.ref_visible,
            command=self.draw,
            bg="white",
            fg=RAIL,
        )
        self.ref_toggle.pack(anchor="w")
        listing = tk.Frame(side)
        listing.pack(fill="x", pady=4)
        self.rows = tk.Listbox(
            listing,
            width=32,
            height=5,
            relief="flat",
            bg="#f0f4f7",
            selectbackground=TEAL,
            exportselection=False,
            activestyle="none",
            highlightthickness=0,
        )
        scroll = ttk.Scrollbar(listing, command=self.rows.yview)
        scroll.pack(side="right", fill="y")
        self.rows.config(yscrollcommand=scroll.set)
        self.rows.pack(fill="x", expand=True)
        self.rows.bind("<<ListboxSelect>>", self.pick)
        actions = tk.Frame(side, bg="white")
        actions.pack(pady=3)
        for label, delta in [("上移", -1), ("下移", 1), ("刪除", 0)]:
            self.button(actions, label, lambda v=delta: self.order(v))
        self.params_title = heading("針法參數")
        import production

        presets = tk.Frame(side, bg="white")
        presets.pack(pady=3)
        for key, save in [("儲存預設", True), ("套用預設", False)]:
            self.button(presets, key, lambda s=save: production.preset(self, s))
        box = tk.Frame(side, bg="white")
        box.pack(fill="both", expand=True)
        area = self.inspector = tk.Canvas(
            box, width=round(280 * self.dpi_factor), height=1, bg="white", highlightthickness=0
        )
        bar = ttk.Scrollbar(box, command=area.yview)
        area.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        area.pack(fill="both", expand=True)
        self.panel = tk.Frame(area, bg="white")
        win = area.create_window(0, 0, anchor="nw", window=self.panel)
        self.panel.bind(
            "<Configure>", lambda e: area.configure(scrollregion=area.bbox("all"))
        )
        area.bind("<Configure>", lambda e: area.itemconfigure(win, width=e.width))
        for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind(event, self.wheel)
        rail = self.rail = tk.Frame(self, bg=DARK, padx=5)
        rail.pack(side="left", fill="y")

        def group(label):
            tk.Label(rail, text=label, fg="#99b4c5", bg=DARK, pady=5).pack()

        self.drawing_tools = {"hole": "畫孔洞"}
        group("描圖")
        for k, label in kinds.items():
            if k not in closed or k == "fill":
                self.drawing_tools[k] = "＋" + label
                self.button(rail, "＋" + label, lambda key=k: self.start(key), DARK)
        self.button(rail, "完成", self.finish, TEAL)
        self.button(rail, "取消", self.reset, RAIL)
        group("編輯")
        self.button(rail, "曲線／折線", self.smooth, DARK)
        self.button(rail, "畫孔洞", self.hole, DARK)
        self.button(rail, "移除孔洞", lambda: self.hole(True), DARK)
        extras = tk.Frame(self, bg=RAIL, pady=4)
        extras.pack(side="bottom", fill="x")
        from machine_panel import panel

        for name, cmd in [
            ("播放", self.play),
            ("單步", self.step),
            ("回起點", self.rewind),
            ("針路檢查", self.show_audit),
            ("定位與移動", lambda: panel(self)),
        ]:
            self.button(extras, name, cmd, RAIL)
        self.c = tk.Canvas(self, bg=PAPER, highlightthickness=0)
        self.c.pack(fill="both", expand=True)
        self.c.bind("<Configure>", lambda e: self.draw())
        self.c.bind("<Motion>", self.coordinates)
        self.c.bind("<Button-2>", self.grab_view)
        self.c.bind("<B2-Motion>", self.move_view)
        self.c.bind("<ButtonRelease-2>", self.drop_view)
        self.bind("<Control-0>", lambda e: self.fit())
        self.bind("<Control-Return>", lambda e: self.preview())
        self.bind("<Control-e>", lambda e: self.output())
        for key in "sS":  # 大寫鎖定時 Tk 會給另一個字母
            self.bind(f"<Control-{key}>", lambda e: self.save())
            self.bind(f"<Control-Shift-{key}>", lambda e: self.save_as())

    def navigation(self):
        self.cx = self.c.winfo_width() / 2 + self.dx
        self.cy = self.c.winfo_height() / 2 + self.dy
        self.scale = (
            max(1, (min(self.c.winfo_width(), self.c.winfo_height()) - 62 * self.dpi_factor) / 50)
            * self.zoom
        )
        for key, button in self.drawing_tools.items():
            self.buttons[button].configure(bg=TEAL if key == self.mode else DARK)
        self.percent.configure(text=f"{100 * self.zoom:.0f}%")
        self.buttons["選取"].configure(
            bg=TEAL if not self.panning and not self.mode else RAIL
        )
        self.buttons["平移"].configure(bg=TEAL if self.panning else RAIL)
        self.c.config(
            cursor="fleur" if self.panning else "crosshair" if self.mode else "arrow"
        )
        self.update_state()

    def update_state(self, *args):
        dirty = self.doc != self.saved or self.pending() or bool(self.draft)
        name = self.path.name if self.path else "未命名"
        title = f"{name}{' ●' if dirty else ''} - Project Needle Studio {production.VERSION}"
        if title != self.title():
            self.title(title)
        count = len(self.history) + len(self.draft) + int(self.pending())
        self.state_label.config(
            text=("未儲存" if dirty else "無待存變更") + f"    ·    復原 {count} 步"
        )
        self.buttons["復原"].config(
            state="normal" if count else "disabled", disabledforeground="#8496a6"
        )

    def layers(self):
        objects = self.doc["objects"]
        groups = {}
        for index, obj in enumerate(objects):
            groups.setdefault(obj.get("svg_layer") or None, []).append(index)
        self.layer_groups = list(groups.values())
        self.layer.config(
            values=[
                f"{group_no:02} · {name if name is not None else '手繪／未分層'}"
                for group_no, name in enumerate(groups, 1)
            ]
        )
        group_index = next(
            (i for i, members in enumerate(self.layer_groups) if self.index in members),
            None,
        )
        self.layer_members = (
            [] if group_index is None else self.layer_groups[group_index]
        )
        if group_index is None:
            self.layer.set("尚未選取物件" if objects else "尚無物件")
        else:
            self.layer.current(group_index)
        self.layer_summary.config(text=f"本層物件：{len(self.layer_members)}")
        self.layer_member.config(
            values=[
                f"{i + 1:02} · {objects[i].get('svg_id') or '未命名'} · {objects[i]['color']}"
                for i in self.layer_members
            ],
            state="readonly" if self.layer_members else "disabled",
        )
        if self.layer_members:
            self.layer_member.current(self.layer_members.index(self.index))
        else:
            self.layer_member.set("")
        self.inspector.yview_moveto(0)

    def jump_layer(self, e):
        row = self.layer.current()
        target = (
            self.layer_groups[row][0] if 0 <= row < len(self.layer_groups) else None
        )
        self.select_layer_object(target)

    def jump_layer_member(self, e):
        row = self.layer_member.current()
        target = self.layer_members[row] if 0 <= row < len(self.layer_members) else None
        self.select_layer_object(target)

    def select_layer_object(self, target):
        if target is not None and self.ready():
            self.index = target
            self.parts = None
            self.refresh()
        else:
            self.layers()

    def screen(self, x, y):
        return self.cx + (x - 25) * self.scale, self.cy + (y - 25) * self.scale

    def point(self, e):
        return [
            round(25 + (e.x - self.cx) / self.scale, 1),
            round(25 + (e.y - self.cy) / self.scale, 1),
        ]

    def coordinates(self, e):
        x, y = self.point(e)
        self.loc.config(text=f"X {x:.1f}   Y {y:.1f} mm")

    def fit(self):
        self.zoom = 1
        self.dx = self.dy = 0
        self.draw()

    def magnify(self, factor, e=None):
        new = min(6, max(0.4, self.zoom * factor))
        x, y = (
            (e.x, e.y) if e else (self.c.winfo_width() / 2, self.c.winfo_height() / 2)
        )
        self.dx += (x - self.cx) * (1 - new / self.zoom)
        self.dy += (y - self.cy) * (1 - new / self.zoom)
        self.zoom = new
        self.draw()

    def wheel(self, e):
        up = e.num == 4 or e.delta > 0
        if e.widget == self.c:
            self.magnify(1.25 if up else 0.8, e)
        elif str(e.widget).startswith(str(self.inspector)):
            self.inspector.yview_scroll(-2 if up else 2, "units")

    def tool(self, pan):
        self.panning = pan
        self.anchor = None
        if not pan and self.parts:
            self.reset()
        self.draw()
        self.tell(
            "拖曳平移，也可按住中鍵。"
            if pan
            else "繼續描圖，Esc 取消。"
            if self.mode
            else "點選物件，拖動白色節點。滾輪縮放。"
        )

    def grab_view(self, e):
        self.anchor = (e.x - self.dx, e.y - self.dy)

    def move_view(self, e):
        if self.anchor:
            self.dx = e.x - self.anchor[0]
            self.dy = e.y - self.anchor[1]
            self.draw()

    def drop_view(self, e):
        self.anchor = None

    def background(self):
        if not self.photo or not self.ref_visible.get():
            return
        size = tuple(max(1, round(d * self.scale / 10)) for d in self.photo.size)
        key = (self.photo, size)
        if getattr(self, "photo_key", None) != key:
            self.scaled_photo = ImageTk.PhotoImage(self.photo.resize(size))
            self.photo_key = key
        self.c.create_image(self.cx, self.cy, image=self.scaled_photo, tags="reference")
