"""Studio view controls. All geometry stays in design millimetres."""

import os
import tkinter as tk
from satin_input import SatinInput
from tkinter import ttk
from PIL import ImageTk

import feedback
import outline
import production

DARK = "#202932"
RAIL = "#30404d"
SELECTED = "#c5e8f6"
HINTS = {
    "開啟": "開啟專案  Ctrl+O", "開啟檔案": "開啟專案  Ctrl+O",
    "儲存": "存回目前檔案  Ctrl+S", "另存": "另存新檔  Ctrl+Shift+S",
    "復原": "撤回上一步  Ctrl+Z", "重做": "重做上一步  Ctrl+Y / Ctrl+Shift+Z",
    "重算預覽": "切換針路預覽  Ctrl+Enter", "匯出 DST": "輸出機器檔與色表  Ctrl+E",
    "匯出 ▾": "打樣包、工作單  Alt+X", "適合視窗": "重設縮放與位置  Ctrl+0",
    "標註": "圈出問題並寫給總控  F8",
    "播放": "播放或暫停針路  空白鍵", "刪除": "刪除選取物件  Delete",
    "＋平包針": "先選點法，至少點兩對。Ctrl+Z 退一點，Enter 完成",
    "完成": "完成繪製  Enter", "取消": "取消繪製，可復原  Esc",
    "底圖": "載入描圖參考圖片",
    "＋": "放大畫布", "－": "縮小畫布", "匯入 SVG": "附加向量物件",
    "選取": "點選物件或拖曳節點", "平移": "拖曳移動畫布，也可按住滑鼠中鍵",
    "上移": "提前繡製選取物件", "下移": "延後繡製選取物件",
    "加點": "在選取物件的邊線上加點", "刪點": "刪除選中的白點  Delete",
    "產生外框": "沿選取的平包針或填針邊緣描一圈線",
    "單步": "前進一針", "回起點": "回到第一針前", "曲線／折線": "切換輪廓平滑方式",
    "針路檢查": "查看各色段與超長針步", "起收針與移動": "設定從哪裡起針、收針，兩件之間怎麼移動",
    "刪除此條": "刪除選中的方向線  Delete", "移除全部": "刪掉這一件的所有方向線",
}
PAPER = "#dce5ec"
HOLED = ("fill", "contour", "circular")


def window_sizes(width, height, factor):
    # Reserve room for borders, title bar and taskbar in device pixels.
    initial = (min(round(1440 * factor), width - round(24 * factor)),
               min(round(1040 * factor), height - round(76 * factor)))
    minimum = (min(round(980 * factor), initial[0]),
               min(round(620 * factor), initial[1]))
    return initial, minimum


class Workspace:
    def hint(self, button, label):
        def show(event):
            if not button.winfo_viewable():
                return
            text = HINTS.get(label, "繪製" + label[1:] if label.startswith("＋") else label)
            if button["state"] == "disabled":
                text = self.why(label)
            self.tip.config(text=text)
            x = button.winfo_rootx() - self.winfo_rootx()
            y = button.winfo_rooty() - self.winfo_rooty()
            height = self.tip.winfo_reqheight()
            y = y-height-5 if y > height+5 else y+button.winfo_height()+5
            self.tip.place(x=max(0, min(x, self.winfo_width()-self.tip.winfo_reqwidth())), y=y)
            self.tip.lift()

        def pressed(event):
            if button["state"] == "disabled":
                self.tell(self.why(label))  # 灰色的按下去也要說原因
            else:
                self.tip.place_forget()

        button.bind("<Enter>", show)
        button.bind("<ButtonPress>", pressed)
        for event in ("<Leave>", "<Unmap>"):
            button.bind(event, lambda e: self.tip.place_forget())

    def press_button(self, label):
        """快捷鍵按下按鈕；按鈕是灰的就說原因。"""
        if self.buttons[label]["state"] == "disabled":
            self.tell(self.why(label))
        self.buttons[label].invoke()  # 灰色時 Tk 自己不會執行

    def why(self, label):
        """灰色按鈕現在為什麼不能按。"""
        objects = self.doc["objects"]
        obj = objects[self.index] if 0 <= self.index < len(objects) else {}
        play = label in ("播放", "單步", "回起點")
        if self.busy:
            return "正在計算，請稍等"
        if label in ("復原", "重做"):
            return f"沒有可以{label}的動作"
        if self.mode:
            if label == "完成":
                return self.shortfall()
            if play:
                return "先完成目前畫的"
            if label == "針路檢查" and not self.cache:
                return "先重算預覽"
            return "先完成或取消目前畫的"
        if label in ("完成", "取消"):
            return "現在沒有在畫圖"
        if not objects:
            return "先畫一件物件，或匯入 SVG"
        if play or label == "針路檢查":
            return "先重算預覽"
        if not obj:
            return "先選一件物件"
        if label == "刪點":
            return "看針路時不能刪點，按 Esc 回去編輯" if self.parts else "先點一個白點，再刪點"
        if label == "移除孔洞" and obj.get("holes"):
            return "這一件有好幾個洞，還不能在這裡移除"
        return {"上移": "已經是第一件", "下移": "已經是最後一件", "曲線／折線": "手動針點不能改成曲線",
                "畫孔洞": "只有色塊能加洞（波紋不行）", "移除孔洞": "這一件沒有孔洞",
                "產生外框": "只有平包針和填針可以產生外框"}.get(label, "現在不能用")

    def layout(self, family, kinds, closed):
        self.dpi_factor = self.winfo_pixels("1i") / 96 if os.name == "nt" else 1
        initial, minimum = window_sizes(
            self.winfo_screenwidth(), self.winfo_screenheight(), self.dpi_factor
        )
        self.geometry("%dx%d" % initial)
        if hasattr(self, "review_dir"):
            self.geometry("+12+12")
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
        self.folder_button = tk.Button(footer, text="打開資料夾", bg=PAPER, fg=DARK)
        self.warning = tk.Button(footer, bg="#fff0cd", fg="#842c00", relief="flat",
                                 cursor="hand2", padx=6, pady=3)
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
        # Reserve the tallest control at this DPI before rendering the canvas.
        footer.configure(height=max(w.winfo_reqheight() for w in footer.winfo_children()))
        footer.pack_propagate(False)
        header = tk.Frame(self, bg=RAIL, padx=8, pady=4)
        header.pack(fill="x")
        self.button(header, "選取", lambda: self.tool(False), RAIL)
        self.button(header, "平移", lambda: self.tool(True), RAIL)
        self.button(header, "－", lambda: self.magnify(0.8), RAIL)
        self.percent = tk.Label(header, bg=DARK, fg="white", width=6)
        self.percent.pack(side="left")
        self.button(header, "＋", lambda: self.magnify(1.25), RAIL)
        self.button(header, "適合視窗", self.fit, RAIL)
        from review_feedback import annotate
        self.button(header, "標註", lambda: annotate(self), RAIL)
        self.bind("<F8>", lambda event: self.press_button("標註"))
        self.info = tk.Label(header, bg=RAIL, fg="#cde2ed", padx=10)
        self.info.pack(side="left")
        self.state_label = tk.Label(header, bg=RAIL, fg="#ffe0a4")
        self.state_label.pack(side="right", padx=10)

        side = self.side = tk.Frame(self, bg="white", padx=12, pady=8)
        side.pack(side="right", fill="y")

        def heading(text):
            label = tk.Label(
                side, text=text, font=(family, 11, "bold"), fg=RAIL, bg="white"
            )
            label.pack(anchor="w", pady=4)
            return label

        heading("物件    /    繡製順序")
        self.kinds = kinds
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
        listing.pack(fill="both", expand=True, pady=4)
        style = ttk.Style(self)
        style.configure("Objects.Treeview", foreground=DARK, font=(family, 10),
                        rowheight=round(25 * self.dpi_factor))
        style.map("Objects.Treeview", foreground=[("selected", DARK)],
                  background=[("selected", SELECTED)])
        self.rows = ttk.Treeview(listing, show="tree", height=4,
                                 selectmode="browse", style="Objects.Treeview")
        self.rows.column("#0", width=round(302 * self.dpi_factor), minwidth=1)
        self.rows.tag_configure("group", foreground=DARK, background=PAPER)
        scroll = ttk.Scrollbar(listing, command=self.rows.yview)
        scroll.pack(side="right", fill="y")
        self.rows.config(yscrollcommand=scroll.set)
        self.rows.pack(fill="both", expand=True)
        self.rows.bind("<<TreeviewSelect>>", self.pick)
        self.rows.bind("<Motion>", self.row_hint)
        self.rows.bind("<Leave>", lambda e: self.tip.place_forget())
        def pressed(event):
            self.tip.place_forget()
            self.spare = False  # 在清單點物件，就是要選整件
            if self.parts:
                self.node = self.rung = None

        self.rows.bind("<ButtonPress>", pressed)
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
        self.guide = tk.Frame(side, bg="white")
        self.instructions = tk.Label(self.guide, bg="white", fg=DARK, justify="left",
                                     wraplength=round(265*self.dpi_factor))
        self.instructions.pack(anchor="w", pady=12)
        self.satin_input = SatinInput(self.guide, self)
        for label, fn in [("完成", self.finish), ("取消", self.reset)]:
            b = tk.Button(self.guide, text=label, command=fn, bg=PAPER, fg=DARK,
                          disabledforeground="#485562")
            b.pack(side="left", anchor="n", padx=3)
            self.hint(b, label)
            if label == "完成":
                self.guide_finish = b
        self.side_items = [(w, w.pack_info()) for w in side.pack_slaves()]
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
                self.last_tool = self.buttons["＋" + label]
        self.button(rail, "完成", self.finish, self.buttons["匯出 DST"].base_bg)
        self.button(rail, "取消", self.reset, RAIL)
        group("編輯")
        self.button(rail, "曲線／折線", self.smooth, DARK)
        self.button(rail, "加點", self.add_points, DARK)
        self.button(rail, "刪點", self.remove_node, DARK)
        self.button(rail, "畫孔洞", self.hole, DARK)
        self.button(rail, "移除孔洞", lambda: self.hole(True), DARK)
        from outline_panel import panel as outline_panel

        self.button(rail, "產生外框", lambda: outline_panel(self), DARK)
        extras = tk.Frame(self, bg=RAIL, pady=4)
        extras.pack(side="bottom", fill="x")
        from machine_panel import panel

        for name, cmd in [
            ("播放", self.play),
            ("單步", self.step),
            ("回起點", self.rewind),
            ("針路檢查", self.show_audit),
            ("起收針與移動", lambda: panel(self)),
        ]:
            self.button(extras, name, cmd, RAIL)
        self.c = tk.Canvas(self, bg=PAPER, highlightthickness=0)
        self.c.pack(fill="both", expand=True)
        self.welcome = tk.Frame(self.c, bg="white", padx=6, pady=6)
        for title, action in [("開啟檔案", self.open), ("匯入 SVG", self.import_svg)]:
            button = tk.Button(self.welcome, text=title, command=action, bg=RAIL, fg="white",
                      padx=12, pady=8)
            button.pack(side="left", padx=3)
            self.hint(button, title)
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

    def mark(self, label, selected, base):
        b = self.buttons[label]
        b.base_bg = SELECTED if selected else base
        b.configure(
            bg=b.base_bg,
            fg=DARK if selected or base == "#dce8ec" else "white",
            relief="solid" if selected else "flat", bd=1,
        )
        feedback.sync(b)

    def row_hint(self, event):
        item = self.rows.identify_row(event.y)
        if not item or not item.isdecimal():
            self.tip.place_forget()
            return
        self.tip.config(text=self.rows.item(item, "text"))
        y = event.y_root - self.winfo_rooty()
        self.tip.place(x=max(0, self.winfo_width()-self.tip.winfo_reqwidth()-10),
                       y=y-self.tip.winfo_reqheight()-8)
        self.tip.lift()

    def drawing_panel(self):
        if self.mode and not self.guide.winfo_manager():
            if not hasattr(self, "split_draft"):
                self.split_draft = tk.BooleanVar(self, False)
                self.split_toggle = tk.Checkbutton(
                    self.guide, text="長針分割 7 mm（寬帶）", bg="white",
                    variable=self.split_draft)
            self.split_toggle.pack_forget()
            if self.mode == "satin":
                self.split_draft.set(False)
                self.split_toggle.pack(anchor="w")
            self.side.configure(width=self.side.winfo_reqwidth())
            self.side.pack_propagate(False)
            for widget, _ in self.side_items:
                widget.pack_forget()
            self.tip.place_forget()  # 滑鼠下的按鈕連同外框一起收走時，Tk 不會通知
            instructions = {
                "hole": "在填針區內點至少三點，完成後取代原孔洞。",
                "fill": "沿外框點至少三點，完成後自動封閉。",
                "zigzag": "沿鋸齒中心線點至少兩點，再按完成。",
            }
            self.instructions.config(text=instructions.get(
                self.mode, f"依序點選{self.kinds.get(self.mode, '')}的節點，再按完成。"))
            self.guide.pack(fill="x")
        elif not self.mode and self.guide.winfo_manager():
            self.guide.pack_forget()
            for widget, options in self.side_items:
                widget.pack(**options)
            self.side.pack_propagate(True)
        if self.mode == "satin":
            if not self.satin_input.winfo_manager():
                self.satin_input.pack(before=self.instructions, fill="x")
            self.satin_input.update_draft(self.draft)
        elif self.satin_input.winfo_manager():
            self.satin_input.pack_forget()

    def navigation(self):
        self.cx = self.c.winfo_width() / 2 + self.dx
        self.cy = self.c.winfo_height() / 2 + self.dy
        self.scale = (
            max(1, (min(self.c.winfo_width(), self.c.winfo_height()) - 62 * self.dpi_factor) / 50)
            * self.zoom
        )
        for key, button in self.drawing_tools.items():
            self.mark(button, key == self.mode, DARK)
        self.percent.configure(text=f"{100 * self.zoom:.0f}%")
        self.mark("選取", not self.panning and not self.mode, RAIL)
        self.mark("平移", self.panning, RAIL)
        self.c.config(
            cursor="fleur" if self.panning else "crosshair" if self.mode or self.adding else "arrow"
        )
        self.update_state()

    def update_state(self, *args):
        dirty = self.doc != self.saved or self.pending() or bool(self.draft)
        name = self.path.name if self.path else "未命名"
        title = f"{name}{' ●' if dirty else ''} - Project Needle Studio {production.VERSION}"
        if hasattr(self, "review_dir"):
            title = "體驗版 · " + title
        if title != self.title():
            self.title(title)
        count = len(self.history) + len(self.draft) + int(self.pending())
        if args and not self.restoring:
            self.future.clear()
        self.state_label.config(text=("未儲存" if dirty else "已儲存") +
                                (" · 預覽已過期" if self.stale else ""))
        objects = self.doc["objects"]
        idle = not self.busy and not self.mode
        selected = idle and 0 <= self.index < len(objects)
        obj = objects[self.index] if selected else {}
        ready = idle and bool(objects)
        playing = ready and bool(self.parts)
        drawing = bool(self.mode) and not self.busy
        enough = drawing and not self.shortfall()
        self.guide_finish.config(state="normal" if drawing and enough else "disabled")
        feedback.sync(self.guide_finish)
        states = {
            "重做": bool(self.future) and not self.busy,
            "復原": count and not self.busy, "完成": drawing and enough, "取消": drawing,
            "上移": selected and self.index > 0, "下移": selected and self.index+1 < len(objects),
            "刪除": selected, "曲線／折線": selected and obj["kind"] != "manual",
            "畫孔洞": obj.get("kind") in HOLED or drawing and (
                self.mode in ("hole", "fill") or 0 <= self.index < len(objects)
                and objects[self.index]["kind"] in HOLED),
            "加點": selected, "刪點": selected and self.node is not None and not self.parts,
            "產生外框": obj.get("kind") in outline.SOURCES,
            "移除孔洞": bool(obj.get("hole")), "起收針與移動": selected,
            "儲存預設": selected, "套用預設": selected,
            # 畫圖中也能按，會先問要完成還是取消
            "重算預覽": ready or drawing, "匯出 DST": ready or drawing, "匯出 ▾": ready or drawing,
            "播放": playing, "單步": playing, "回起點": playing,
            "針路檢查": ready and bool(self.cache),
            "開啟": not self.busy, "匯入 SVG": not self.busy, "底圖": not self.busy, "標註": not self.busy,
        }
        for label in self.drawing_tools.values():
            if label != "畫孔洞":
                states[label] = not self.busy
        # 綠色主要按鈕只留一顆：畫圖時是「完成」
        export = self.buttons["匯出 DST"]
        export.base_bg = export.master["bg"] if self.mode else self.buttons["完成"].base_bg
        for label, enabled in states.items():
            b = self.buttons[label]
            light = b.master["bg"] == "white" or b.base_bg == SELECTED
            muted = SELECTED if b.base_bg == SELECTED else "#e1e5e9"
            b.config(state="normal" if enabled else "disabled",
                     bg=b.base_bg if enabled else (muted if light else b.master["bg"]),
                     disabledforeground="#485562" if light else "#a4b5c3",
                     cursor="hand2" if enabled else "arrow")
            feedback.sync(b)
        for label in ("完成", "取消"):
            b = self.buttons[label]
            if self.mode and not b.winfo_manager():
                b.pack(after=self.last_tool if label == "完成" else self.buttons["完成"],
                       fill="x", pady=1)
            elif not self.mode and b.winfo_manager():
                b.pack_forget()

    def layers(self):
        objects = self.doc["objects"]
        groups = {}
        for index, obj in enumerate(objects):
            groups.setdefault(obj.get("svg_layer") or None, []).append(index)
        self.layer_groups = list(groups.values())
        self.layer_names = [
            f"{n:02} · {name or '手繪／未分層'}" for n, name in enumerate(groups, 1)
        ]
        self.group_index = next((n for n, members in enumerate(self.layer_groups)
                                 if self.index in members), None)
        self.layer_members = [] if self.group_index is None else self.layer_groups[self.group_index]
        self.member_state = "normal" if self.layer_members else "disabled"
        self.member_labels = [
            f"{i+1:02} · {objects[i].get('svg_id') or '未命名'} · {objects[i]['color']}"
            for i in self.layer_members
        ]
        self.layer_summary = f"本層物件：{len(self.layer_members)}"
        self.layer_title = (self.layer_names[self.group_index] if self.layer_members else
                            "尚未選取物件" if objects else "尚無物件")

    def jump_layer(self, row):
        self.select_layer_object(self.layer_groups[row][0])

    def jump_layer_member(self, row):
        if self.member_state == "normal":
            self.select_layer_object(self.layer_members[row])

    def select_layer_object(self, target):
        if target is not None and self.switch():
            self.index = target
            self.parts = self.node = self.rung = None  # 點物件就是選整件
            self.spare = False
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
        # 畫到一半平移後按「選取」，是回來接著畫；已經在畫才是要離開
        if not pan and self.mode and not self.panning and not self.switch():
            return
        self.panning = pan
        self.anchor = None
        if not pan and self.parts:
            self.reset()
        self.draw()
        self.tell(
            "拖曳平移，也可按住中鍵。"
            if pan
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
