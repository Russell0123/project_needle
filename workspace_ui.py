"""Studio view controls. All geometry stays in design millimetres."""

import os
import tkinter as tk
from satin_input import SatinInput
from tkinter import ttk
from PIL import ImageTk

import feedback
import icons
import labels
import menus
import outline
import production
import ruler
import theme
from studio_core import CLOSED
from studio_geometry import holes
from theme import INK

KIND_TIPS = {
    "平針": "一條線，細線先看單趟效果", "三次繡": "同一條線來回繡，比平針粗", "鋸齒": "左右來回的線，可設寬度",
    "平包針": "一條色帶，左右來回繡滿", "填針": "一排一排繡滿", "輪廓": "由內向外沿輪廓繡，急角重算後要檢查",
    "圓形": "由重心向外一圈圈繡", "波紋": "向中心收束的線，不能有洞",
}
HINTS = {
    "開啟": "開啟專案  Ctrl+O", "開啟檔案": "開啟專案  Ctrl+O",
    "儲存": "存回目前檔案  Ctrl+S", "另存": "另存新檔  Ctrl+Shift+S",
    "復原": "撤回上一步  Ctrl+Z", "重做": "重做上一步  Ctrl+Y / Ctrl+Shift+Z",
    "重算預覽": "切換針路預覽  Ctrl+Enter", "匯出 DST": "輸出機器檔與色表  Ctrl+E",
    "打樣包": "把打樣要用的檔案包成 ZIP", "工作單": "列印給機台人員的工作單", "結束": "關閉 Studio",
    "顯示參考底圖": "顯示或藏起參考底圖", "節點": "拖曳點來改形狀，邊線上點兩下加點",
    "線材資料": "線的品牌、色號、針位和規格，只做記錄",
    "＋一般": "畫線或色塊：點回第一點變成色塊，Enter 完成線條", "＋平包針": "沿著色帶左右點，或畫中心線設寬度",
    "＋逐針": "每點一下就是一針", "逐針": "逐針是固定針點，不能換針法",
    "鋼筆": "一點一點畫出形狀", "適合視窗": "重設縮放與位置  Ctrl+0",
    "標註": "圈出問題並寫給總控  F8",
    "播放": "播放或暫停針路  空白鍵", "刪除": "刪除選取物件  Delete",
    "＋平包針": "先選點法，至少點兩對。Ctrl+Z 退一點，Enter 完成",
    "完成": "完成繪製  Enter", "取消": "取消繪製，可復原  Esc",
    "底圖": "載入描圖參考圖片",
    "＋": "放大畫布", "－": "縮小畫布", "匯入 SVG": "附加向量物件",
    "選取": "點物件來選取，點兩下改節點", "平移": "拖曳移動畫布，也可按住滑鼠中鍵",
    "上移": "提前繡製選取物件", "下移": "延後繡製選取物件",
    "加點": "在選取物件的邊線上加點", "刪點": "刪除選中的白點  Delete",
    "產生外框": "沿選取的平包針或填針邊緣描一圈線",
    "單步": "前進一針", "回起點": "回到第一針前", "曲線／折線": "切換輪廓平滑方式",
    "建議順序": "找移動比較少的繡製順序，先說明再決定要不要套用",
    "針路檢查": "查看各色段與超長針步", "起收針與移動": "設定從哪裡起針、收針，兩件之間怎麼移動",
    "刪除此條": "刪除選中的方向線  Delete", "移除全部": "刪掉這一件的所有方向線",
}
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
            self.show_tip(button, self.why(label) if button["state"] == "disabled" else self.purpose(label))

        def pressed(event):
            if button["state"] == "disabled":
                self.tell(self.why(label))  # 灰色的按下去也要說原因
            else:
                self.tip.place_forget()

        button.bind("<Enter>", show)
        button.bind("<ButtonPress>", pressed)
        for event in ("<Leave>", "<Unmap>"):
            button.bind(event, lambda e: self.tip.place_forget())

    def show_tip(self, widget, text):
        self.tip.config(text=text, justify="left", wraplength=round(420 * self.dpi_factor))
        x = widget.winfo_rootx() - self.winfo_rootx()
        y = widget.winfo_rooty() - self.winfo_rooty()
        height = self.tip.winfo_reqheight()
        y = y-height-5 if y > height+5 else y+widget.winfo_height()+5
        self.tip.place(x=max(0, min(x, self.winfo_width()-self.tip.winfo_reqwidth())), y=y)
        self.tip.lift()

    def note(self, widget, key, more=""):
        """欄位的說明，滑鼠停著才出現。"""
        text = labels.tip(key) + more
        if text:
            widget.bind("<Enter>", lambda e: self.show_tip(widget, text), add="+")
            for event in ("<Leave>", "<Unmap>"):
                widget.bind(event, lambda e: self.tip.place_forget(), add="+")

    def purpose(self, label):
        if label in ("平針", "三次繡", "鋸齒", "平包針", *CLOSED.values()):
            return f"{label}：{KIND_TIPS[label]}"
        return HINTS.get(label, "繪製" + label[1:] if label.startswith("＋") else label)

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
        if play or label in ("針路檢查", "工作單"):
            return "先重算預覽"
        if not obj:
            return "先選一件物件"
        if label in ("平針", "三次繡", "鋸齒"):
            return "左右點的平包針沒有中心線，不能改成線"
        if label in ("刪除", "刪點", "移除孔洞"):
            return self.delete_target(label)[1] or "現在可以刪"
        if label == "畫孔洞" and len(holes(obj)) >= 20:
            return "最多 20 個洞"
        return {"上移": "已經是第一件", "下移": "已經是最後一件", "曲線／折線": "手動針點不能改成曲線",
                "畫孔洞": "只有色塊能加洞（波紋不行）",
                "產生外框": "只有平包針和填針可以產生外框"}.get(label, "現在不能用")

    def layout(self, kinds, closed):
        f = self.dpi_factor
        initial, minimum = window_sizes(self.winfo_screenwidth(), self.winfo_screenheight(), f)
        self.geometry("%dx%d" % initial)
        if hasattr(self, "review_dir"):
            self.geometry("+12+12")
        self.minsize(*minimum)
        self.zoom = 1
        self.dx = self.dy = 0
        self.panning = False
        self.anchor = None
        self.ref_visible = tk.BooleanVar(value=True)
        self.scale = 10
        self.cx, self.cy = 280, 276
        self.kinds = kinds
        self.icons = icons.tools(self, f)
        icons.set_app_icon(self)
        self.menu_only()
        self.menus = menus.Menus(self)

        self.command_bar()
        self.option_bar(kinds, closed)
        self.status_bar()
        self.playback_bar()
        self.tool_bar()
        self.side_panel()
        self.canvas_area()
        for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind(event, self.wheel)
        self.bind("<F8>", lambda event: self.press_button("標註"))
        self.bind("<Alt-x>", lambda e: self.menus.popup("檔案", "匯出 DST") or "break")
        self.bind("<Control-0>", lambda e: self.fit())
        self.bind("<Control-Return>", lambda e: self.preview())
        self.bind("<Control-e>", lambda e: self.output())
        for key in "sS":  # 大寫鎖定時 Tk 會給另一個字母
            self.bind(f"<Control-{key}>", lambda e: self.save())
            self.bind(f"<Control-Shift-{key}>", lambda e: self.save_as())

    def menu_only(self):
        """沒有按鈕、只在選單裡的功能。"""
        from machine_panel import panel
        from review_feedback import annotate

        def toggle():
            self.ref_visible.set(not self.ref_visible.get())
            self.draw()

        for label, fn in [
            ("另存", self.save_as), ("匯入 SVG", self.import_svg), ("底圖", self.reference),
            ("打樣包", self.pack_sample), ("結束", self.close),
            ("工作單", lambda: self.switch() and production.print_sheet(self)),
            ("顯示參考底圖", toggle), ("起收針與移動", lambda: panel(self)),
            ("標註", lambda: annotate(self)), ("建議順序", self.suggest_order),
        ]:
            self.buttons[label] = menus.Item(self, label, fn)
        self.ref_toggle = self.buttons["顯示參考底圖"]

    def bar(self, parent, height, color, side="top", line=None):
        """固定高度的一列；內容換了，畫布也不會跟著動。"""
        row = tk.Frame(parent, bg=color, height=round(height * self.dpi_factor), padx=round(10 * self.dpi_factor))
        row.pack(side=side, fill="x")
        row.pack_propagate(False)
        if line:  # 分隔線算在這一列的高度裡
            tk.Frame(row, bg=theme.LINE, height=max(1, round(self.dpi_factor))).place(
                relx=0, x=-round(10 * self.dpi_factor), relwidth=1, width=round(20 * self.dpi_factor),
                rely=1 if line == "bottom" else 0, anchor="sw" if line == "bottom" else "nw")
        return row

    def gap(self, parent):
        tk.Frame(parent, bg=theme.LINE, width=max(1, round(self.dpi_factor)),
                 height=round(20 * self.dpi_factor)).pack(side="left", padx=round(8 * self.dpi_factor))

    def text(self, parent, words="", size=13, bold=False, color=INK, **options):
        return tk.Label(parent, text=words, bg=parent["bg"], fg=color, bd=0,
                        font=theme.font(self.dpi_factor, size, bold), **options)

    def command_bar(self):
        row = self.bar(self, theme.COMMANDS, theme.BAR, line="bottom")
        self.button(row, "開啟", self.open, look="flat", text="開啟…")
        self.button(row, "儲存", self.save, look="flat")
        self.gap(row)
        self.button(row, "復原", self.undo, look="flat")
        self.button(row, "重做", self.redo, look="flat")
        self.button(row, "匯出 DST", self.output, look="primary", side="right")
        self.button(row, "重算預覽", self.preview, look="flat", side="right")

    def option_bar(self, kinds, closed):
        """跟著工具換的一列。五組都先做好，只換顯示哪一組。"""
        row = self.bar(self, theme.OPTIONS, theme.OPT)
        self.options = {}

        def group(name, title):
            box = self.options[name] = tk.Frame(row, bg=theme.OPT)
            if title:
                self.text(box, title, 14, True).pack(side="left")
                self.gap(box)
            return box

        box = group("選取", "選取")
        self.text(box, "點物件來選取，點兩下改節點", color=theme.MUTE).pack(side="left")

        box = group("節點", "節點")
        self.button(box, "加點", self.add_points, look="flat", min_text="結束　Esc")
        self.button(box, "曲線／折線", self.smooth, look="flat", text="改成曲線")
        self.button(box, "畫孔洞", self.hole, look="flat", text="新增洞")
        from outline_panel import panel as outline_panel

        self.button(box, "產生外框", lambda: outline_panel(self), look="flat", text="產生外框…")
        self.gap(box)
        self.button(box, "刪點", lambda: self.delete_selected("刪點"), look="red")
        self.button(box, "移除孔洞", lambda: self.delete_selected("移除孔洞"), look="red", text="刪除洞")
        self.adding_note = self.text(box, color=theme.GREEN_INK)
        self.adding_note.pack(side="left", padx=round(12 * self.dpi_factor))

        box = group("鋼筆", "鋼筆")
        self.drawing_tools = {}
        for k, label in dict(pen="一般", satin="平包針", manual="逐針").items():
            self.drawing_tools[k] = "＋" + label
            self.button(box, "＋" + label, lambda key=k: self.pen(key), look="choice", text=label)

        box = group("畫圖", "")
        step = tk.Frame(box, bg=theme.OPT, width=round(200 * self.dpi_factor), height=round(32 * self.dpi_factor))
        step.pack(side="left")
        step.pack_propagate(False)  # 文字變長時，後面的按鈕不動
        self.step_label = self.text(step, "", 15, True, anchor="w")
        self.step_label.pack(fill="both", expand=True)
        self.button(box, "取消", self.reset, look="out", text="取消　Esc")
        self.button(box, "完成", self.finish, look="primary", text="完成　Enter")
        self.guide_finish = self.buttons["完成"]

        box = group("平移", "平移")
        self.percent = tk.StringVar(self, "100%")
        self.button(box, "－", lambda: self.magnify(0.8), look="flat", text="縮小")
        self.text(box, textvariable=self.percent, width=6).pack(side="left")
        self.button(box, "＋", lambda: self.magnify(1.25), look="flat", text="放大")
        self.button(box, "適合視窗", self.fit, look="flat")

    def status_bar(self):
        row = self.bar(self, theme.STATUS, theme.SIDE, side="bottom", line="top")
        gap = round(12 * self.dpi_factor)
        self.state_label = self.text(row, color=theme.MUTE)
        self.state_label.pack(side="right")
        self.text(row, textvariable=self.percent, color=theme.MUTE).pack(side="right", padx=gap)
        self.loc = self.text(row, color=theme.MUTE, width=18, anchor="e")
        self.loc.pack(side="right")
        small = dict(font=theme.font(self.dpi_factor, 12), relief="flat", bd=0, cursor="hand2",
                     padx=round(8 * self.dpi_factor), pady=0)
        self.folder_button = tk.Button(row, text="打開資料夾", bg=theme.OPT, fg=INK, **small)
        self.warning = tk.Button(row, bg="#fff0cd", fg="#842c00", **small)
        self.status = self.text(row, "匯入底圖或 SVG，或用鋼筆開始畫。", color=theme.MUTE, anchor="w")
        self.status.pack(side="left", fill="x", expand=True)

    def playback_bar(self):
        row = self.bar(self, theme.PLAYBACK, theme.BAR, side="bottom", line="top")
        for label, fn in [("播放", self.play), ("單步", self.step), ("回起點", self.rewind)]:
            self.button(row, label, fn, look="flat")
        self.gap(row)
        self.button(row, "針路檢查", self.show_audit, look="flat")
        self.info = self.text(row, color=theme.MUTE)
        self.info.pack(side="right")

    def tool_bar(self):
        f = self.dpi_factor
        rail = self.rail = tk.Frame(self, bg=theme.RAIL, width=round(theme.TOOLS * f), padx=round(8 * f),
                                    pady=round(10 * f))
        rail.pack(side="left", fill="y")
        rail.pack_propagate(False)
        for name in icons.TOOLS:
            self.button(rail, name, lambda n=name: self.use(n), look="tool")

    def side_panel(self):
        f = self.dpi_factor
        side = self.side = tk.Frame(self, bg=theme.SIDE, width=round(theme.PANEL * f), padx=round(12 * f),
                                    pady=round(10 * f))
        side.pack(side="right", fill="y")
        side.pack_propagate(False)
        self.text(side, "物件", 14, True).pack(anchor="w")
        listing = self.listing = tk.Frame(side)
        listing.pack(fill="both", pady=round(6 * f))
        # 清單高度跟著件數；畫圖時設定收起來，清單才撐滿
        side.bind("<Configure>", lambda e: self.fit_rows())
        style = ttk.Style(self)
        style.configure("Objects.Treeview", foreground=INK, font=theme.font(f), rowheight=round(28 * f))
        style.map("Objects.Treeview", foreground=[("selected", INK)], background=[("selected", theme.TINT)])
        self.rows = ttk.Treeview(listing, show="tree", height=4, selectmode="browse", style="Objects.Treeview")
        self.rows.column("#0", width=round(200 * f), minwidth=1)
        self.rows.tag_configure("warned", background="#fff0cd")
        self.rows.tag_configure("group", foreground=INK, background=theme.OPT)
        scroll = ttk.Scrollbar(listing, command=self.rows.yview)
        scroll.pack(side="right", fill="y")
        self.rows.config(yscrollcommand=scroll.set)
        self.rows.pack(fill="both", expand=True)
        self.rows.bind("<<TreeviewSelect>>", self.pick)
        self.rows.bind("<Motion>", self.row_hint)
        self.rows.bind("<Leave>", lambda e: self.tip.place_forget())

        def pressed(event):
            self.tip.place_forget()
            if self.rows.identify_row(event.y) or self.parts:  # 在清單點物件，就是要選整件
                self.node = self.rung = self.hole_at = self.last_pick = None
                self.show_holes()
                self.update_state()
                self.draw()

        self.rows.bind("<ButtonPress>", pressed)
        detail = self.detail = tk.Frame(side, bg=theme.SIDE)  # 畫圖時整塊換成說明
        detail.pack(fill="both", expand=True)
        actions = tk.Frame(detail, bg=theme.SIDE)
        actions.pack(anchor="w", pady=round(3 * f))
        for label, delta in [("上移", -1), ("下移", 1), ("刪除", 0)]:
            if label == "刪除":  # 拉開，免得按錯
                tk.Frame(actions, bg=theme.SIDE, width=round(20 * f)).pack(side="left")
            self.button(actions, label, (lambda v=delta: self.order(v)) if delta else lambda: self.delete_selected("刪除"),
                        look="out" if delta else "red")
        self.params_title = self.text(detail, "針法", 14, True)
        self.params_title.pack(anchor="w", pady=round(5 * f))
        presets = tk.Frame(detail, bg=theme.SIDE)
        presets.pack(anchor="w", pady=round(3 * f))
        for key, save in [("儲存預設", True), ("套用預設", False)]:
            self.button(presets, key, lambda s=save: production.preset(self, s))
        area = self.inspector = tk.Canvas(detail, width=1, height=1, bg=theme.SIDE, highlightthickness=0)
        bar = ttk.Scrollbar(detail, command=area.yview)
        area.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        area.pack(fill="both", expand=True)
        self.panel = tk.Frame(area, bg=theme.SIDE)
        win = area.create_window(0, 0, anchor="nw", window=self.panel)
        self.panel.bind("<Configure>", lambda e: area.configure(scrollregion=area.bbox("all")))
        area.bind("<Configure>", lambda e: area.itemconfigure(win, width=e.width - round(6 * f)))
        self.guide = tk.Frame(side, bg=theme.SIDE)
        self.instructions = self.text(self.guide, justify="left", color=theme.MUTE, wraplength=round(250 * f))
        self.instructions.pack(anchor="w", pady=round(10 * f))
        self.satin_input = SatinInput(self.guide, self)

    def canvas_area(self):
        self.c = tk.Canvas(self, bg=theme.MAT, highlightthickness=0)
        self.c.pack(fill="both", expand=True)
        self.welcome = tk.Frame(self.c, bg=theme.SIDE, padx=6, pady=6)
        for title, action in [("開啟檔案", self.open), ("匯入 SVG", self.import_svg)]:
            edge = tk.Frame(self.welcome, bg=theme.EDGE, padx=1, pady=1)
            edge.pack(side="left", padx=round(4 * self.dpi_factor))
            button = tk.Button(edge, text=title, command=action, bg=theme.SIDE, fg=INK, relief="flat",
                               padx=12, pady=8)
            button.pack()
            self.hint(button, title)
        self.c.bind("<Configure>", lambda e: self.draw())
        self.c.bind("<Motion>", self.coordinates)
        self.c.bind("<Button-2>", self.grab_view)
        self.c.bind("<B2-Motion>", self.move_view)
        self.c.bind("<ButtonRelease-2>", self.drop_view)

    def button(self, parent, label, fn, bg=None, look=None, text=None, side="left", min_text=None):
        """所有主視窗按鈕。look：flat 平的、out 有框、primary 綠色、red 刪除類、choice 選項、tool 左側工具。"""
        f = self.dpi_factor
        look = look or ("primary" if bg == theme.GREEN else "out")
        edge = tk.Frame(parent, padx=max(1, round(f)), pady=max(1, round(f)))  # 外框；Windows 的按鈕自己畫不出細框
        b = tk.Button(edge, text=text or label, command=fn, relief="flat", bd=0, cursor="hand2",
                      highlightthickness=0, font=theme.font(f), padx=round(10 * f), pady=0)
        b.pack(fill="both", expand=True)
        b.look, b.on, b.rest = look, bg == theme.GREEN, parent["bg"]  # 視窗裡指定綠色的，一直是綠的
        if look == "tool":
            b.config(image=self.icons[label, "normal"], compound="top", padx=0,
                     width=round(66 * f), height=round(62 * f))
            line = edge["padx"] * 2  # Tk 會在指定大小外多留幾像素，扣掉才不會被切
            b.config(width=round(68 * f) - line - (b.winfo_reqwidth() - round(66 * f)),
                     height=round(64 * f) - line - (b.winfo_reqheight() - round(62 * f)))
            edge.pack(pady=(0, round(6 * f)))
        else:
            spare = round((theme.BUTTON - 2) * f) - b.winfo_reqheight()
            b.config(pady=max(0, spare // 2))
            if min_text:  # 換字時寬度不變，旁邊的按鈕才不會動
                words, need = b["text"], b.winfo_reqwidth()
                b.config(text=min_text)
                edge.config(width=max(need, b.winfo_reqwidth()) + 2*edge["padx"],
                            height=b.winfo_reqheight() + 2*edge["pady"])
                edge.pack_propagate(False)
                b.config(text=words)
            edge.pack(side=side, padx=round(2 * f))
        self.buttons[label] = b
        self.hint(b, label)
        self.dress(b)
        return b

    def dress(self, b):
        """依種類、是否使用中、能不能按，決定一顆按鈕的顏色。"""
        enabled = b["state"] != "disabled"
        back, ink, edge = b.rest, INK, b.rest
        if b.look == "red":
            ink = theme.RED
        if b.look in ("out", "primary"):
            back, edge = theme.SIDE, theme.EDGE if enabled else theme.LINE
        if b.look == "primary" and enabled and b.on:
            back, ink, edge = theme.GREEN, "white", theme.GREEN
        if b.look in ("tool", "choice") and b.on:
            back, ink, edge = theme.SIDE, theme.GREEN_INK, theme.GREEN
        b.config(bg=back, fg=ink,
                 disabledforeground=theme.OFF, cursor="hand2" if enabled else "arrow")
        b.master.config(bg=edge)
        if b.look == "tool":
            name = next(n for n in icons.TOOLS if self.buttons.get(n) is b)
            b.config(image=self.icons[name, "disabled" if not enabled else "active" if b.on else "normal"],
                     font=theme.font(self.dpi_factor, bold=b.on))
        feedback.sync(b)

    def retitle(self, label, text):
        """按鈕和選單的字一起換。"""
        self.buttons[label].config(text=text)
        self.menus.rename(label, text)

    def mark(self, label, on):
        b = self.buttons[label]
        if b.on != on:
            b.on = on
            self.dress(b)

    def fit_rows(self):
        """清單最少 4 列、最多右欄四成，其餘留給針法設定。"""
        count = len(self.doc["objects"]) + sum(i.startswith("group") for i in self.rows.get_children())
        most = int(self.side.winfo_height() * 0.4 / (28 * self.dpi_factor)) - 1
        self.rows.config(height=max(4, min(count, most)))

    def row_hint(self, event):
        item = self.rows.identify_row(event.y)
        if not item or not item.isdecimal():
            self.tip.place_forget()
            return
        self.tip.config(text=self.row_tips[int(item)], justify="left", wraplength=round(420 * self.dpi_factor))
        y = event.y_root - self.winfo_rooty()
        self.tip.place(x=max(0, self.winfo_width()-self.tip.winfo_reqwidth()-10),
                       y=y-self.tip.winfo_reqheight()-8)
        self.tip.lift()

    def drawing_panel(self):
        if self.mode and not self.guide.winfo_manager():
            if not hasattr(self, "split_draft"):
                self.split_draft = tk.BooleanVar(self, False)
                self.split_toggle = tk.Checkbutton(
                    self.guide, text="長針分割 7 mm（寬帶）", bg=theme.SIDE, fg=INK,
                    variable=self.split_draft)
            self.split_toggle.pack_forget()
            if self.mode == "satin":
                self.split_draft.set(False)
                self.split_toggle.pack(anchor="w")
            self.detail.pack_forget()  # 物件清單留著，畫到一半也能點別的物件
            self.tip.place_forget()  # 滑鼠下的按鈕連同外框一起收走時，Tk 不會通知
            self.instructions.config(text=f"{self.tool_name()}：點錯按 Ctrl+Z。")
            self.guide.pack(fill="x")
        elif not self.mode and self.guide.winfo_manager():
            self.guide.pack_forget()
            self.detail.pack(fill="both", expand=True)
        if self.mode == "satin":
            if not self.satin_input.winfo_manager():
                self.satin_input.pack(before=self.instructions, fill="x")
            self.satin_input.update_draft(self.draft)
        elif self.satin_input.winfo_manager():
            self.satin_input.pack_forget()

    def current_tool(self):
        return "平移" if self.panning else "鋼筆" if self.mode else self.editing

    def show_tool(self):
        """左側亮哪一個、選項列顯示哪一組。"""
        now = self.current_tool()
        for name in icons.TOOLS:
            self.mark(name, name == now)
        for kind, label in self.drawing_tools.items():
            self.mark(label, kind == (self.mode or self.last_pen))
        # 還沒點任何點時可以換畫法；畫洞沒有畫法可選，直接顯示步驟
        group = "畫圖" if now == "鋼筆" and (self.draft or self.mode == "hole") else now
        box = self.options[group]
        if not box.winfo_manager():
            for other in self.options.values():
                other.pack_forget()
            self.tip.place_forget()
            box.pack(side="left", fill="y")
        self.step_label.config(text=self.step_text() if self.mode else "")
        b = self.buttons["加點"]
        words = "結束　Esc" if self.adding else "加點"
        if b["text"] != words:
            b.config(text=words)
        self.adding_note.config(text="加點中，點邊線" if self.adding else "")

    def step_text(self):
        if self.mode == "satin":
            return self.satin_input.next_step
        return f"{self.tool_name()}，已點 {len(self.draft)} 點"

    def navigation(self):
        self.cx = self.c.winfo_width() / 2 + self.dx
        self.cy = self.c.winfo_height() / 2 + self.dy
        self.scale = (
            max(1, (min(self.c.winfo_width(), self.c.winfo_height()) - 62 * self.dpi_factor) / 50)
            * self.zoom
        )
        self.percent.set(f"{100 * self.zoom:.0f}%")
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
        states = {
            "重做": bool(self.future) and not self.busy,
            "復原": count and not self.busy, "完成": drawing and enough, "取消": drawing,
            "上移": selected and self.index > 0, "下移": selected and self.index+1 < len(objects),
            "曲線／折線": selected and obj["kind"] != "manual",
            "畫孔洞": obj.get("kind") in HOLED and len(holes(obj)) < 20 or drawing and (
                self.mode in ("hole", "fill") or 0 <= self.index < len(objects)
                and objects[self.index]["kind"] in HOLED),
            "加點": selected,
            "產生外框": obj.get("kind") in outline.SOURCES,
            "起收針與移動": selected,
            "儲存預設": selected, "套用預設": selected,
            # 畫圖中也能按，會先問要完成還是取消
            "重算預覽": ready or drawing, "匯出 DST": ready or drawing,
            "打樣包": ready or drawing, "工作單": ready and bool(self.cache) or drawing,
            "播放": playing, "單步": playing, "回起點": playing,
            "針路檢查": ready and bool(self.cache),
            "建議順序": ready or drawing,
            "開啟": not self.busy, "匯入 SVG": not self.busy, "底圖": not self.busy, "標註": not self.busy,
        }
        for label in ("刪除", "刪點", "移除孔洞"):
            states[label] = self.delete_target(label)[0] is not None
        for label in self.drawing_tools.values():
            if label != "畫孔洞":
                states[label] = not self.busy
        for label in ("選取", "節點", "鋼筆"):
            states[label] = not self.busy
        # 綠色只有一顆：已經點了點時是「完成」，其他時候是「匯出 DST」
        self.buttons["完成"].on = bool(self.draft)
        self.buttons["匯出 DST"].on = not self.draft
        for label, enabled in states.items():
            b = self.buttons[label]
            b.config(state="normal" if enabled else "disabled")
            if isinstance(b, tk.Widget):
                self.dress(b)
        self.menus.enable(states)
        curve = "改成折線" if obj.get("smooth") else "改成曲線"
        self.retitle("曲線／折線", curve)
        self.show_tool()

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
            self.parts = self.node = self.rung = self.hole_at = None  # 點物件就是選整件
            self.last_pick = None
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
        self.near_start(e)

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

    def use(self, name):
        """左側四個工具。"""
        if name == "平移":
            self.panning, self.anchor = True, None
            self.draw()
            self.tell("拖曳來移動畫布，也可按住中鍵。")
            return
        if name == "鋼筆":
            self.start(self.mode) if self.mode else self.pen(self.last_pen)
            return
        if self.mode and not self.switch():
            return
        self.panning, self.anchor = False, None
        if self.parts:
            self.reset()
        if name == "選取":
            self.adding = False
            self.node = self.rung = self.hole_at = None
            self.show_holes()
        self.editing = name
        self.draw()
        self.tell("點一下物件來選取，點兩下改節點。" if name == "選取" else "拖曳點來調整形狀，邊線上點兩下加點。")

    def edit_nodes(self):
        """要改點或方向線時，自動切到節點工具。"""
        self.panning, self.editing = False, "節點"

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
