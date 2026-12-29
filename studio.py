import os, json, shutil, tempfile
import math
import re
from time import monotonic
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import datetime
import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog, messagebox, colorchooser
from PIL import Image, ImageOps
from sample_pack import package
import centerline
import labels
import feedback
import nodes
import ruler
import production
import route_order
from machine_panel import paint_marks
from thread_plan import LABELS
from tkinter import ttk
import hole_ops
from studio_geometry import holes, sample, initial_rungs, spacing_mm, center_length, add_rung, pair_rungs, sharp_hole, hole_spacing_tip
from route_audit import summary, limit_warning
import short_stitch
from copy import deepcopy
from studio_core import (
    CLOSED,
    LINES,
    FILL_METHODS,
    DISPLAY_KINDS as KINDS,
    FIELDS,
    defaults,
    blank,
    execute,
    render_preview,
    validate,
)

PALETTE = ["#148678", "#172B43", "#E79924", "#BB4959", "#67509A"]


import textbox
import theme
from theme import GREEN, INK as NAVY
from workspace_ui import HINTS, Workspace


def enable_windows_dpi():
    if os.name == "nt":
        import ctypes

        # Set once before Tk creates its first window. Respect an aware host.
        user = ctypes.windll.user32
        if not user.IsProcessDPIAware():
            user.SetProcessDPIAware()


def picks(kind):
    """選中的點、方向線或洞。一選到，就記住「最後選的是這一種」。"""
    def store(self, value):
        self.__dict__["picked_" + kind] = value
        if value is not None:
            self.last_pick = kind

    return property(lambda self: self.__dict__["picked_" + kind], store)


class Studio(Workspace, tk.Tk):
    node, rung, hole_at = picks("node"), picks("rung"), picks("hole")

    adding = False  # 加點模式
    editing = "選取"  # 沒在畫圖時的工具：選取或節點
    last_pen = "pen"  # 上次的畫法：pen 一般、satin 平包針、manual 逐針
    last_line, last_face = "run", "fill"  # 一般畫法畫出線、色塊時用的針法，換過就沿用
    field_undone = None  # 在輸入框裡復原後，重做清單有幾步
    ring_count = 0  # 現在這件有幾個洞
    hole_at = None  # 選中第幾個洞，從 1 算；只有一個洞時不必點
    thread_open = False  # 右欄的線材資料有沒有展開
    warned = frozenset()  # 有提醒的物件，清單標黃色
    at_start = False  # 滑鼠正停在可以封閉的第一點上
    drag_from = None  # 按下的位置

    def __init__(self):
        enable_windows_dpi()
        super().__init__()
        self.dpi_factor = self.winfo_pixels("1i") / 96 if os.name == "nt" else 1
        self.option_add("*Font", theme.font(self.dpi_factor))
        for name, value in (("relief", "flat"), ("highlightThickness", max(1, round(self.dpi_factor))),
                            ("highlightBackground", theme.EDGE), ("highlightColor", GREEN)):
            self.option_add(f"*Entry.{name}", value)
        feedback.install(self)
        self.configure(bg=theme.MAT)
        self.temp = tempfile.TemporaryDirectory()
        self.pool = ThreadPoolExecutor(1)
        self.buttons = {}
        self.tip = tk.Label(self, bg=NAVY, fg="white", padx=9, pady=5)
        self.doc = self.saved = blank()
        self.path = None  # 目前的專案檔，Ctrl+S 直接存回這裡
        self.stitch_center = (25, 25)  # DST 零點在畫布上的位置
        self.last_parts, self.spots, self.aligned = None, [], False  # 提醒要圈的針
        self.found = None, None
        self.last_pick = None  # 使用者最後選的是點、線還是洞；None 是整件
        self.rung = self.rung_count = None  # 選中的方向線、共幾條
        self.node = self.node_count = None  # 選中的點、共幾點
        self.hole_at = None
        self.shown = None  # 右欄現在顯示哪一件
        self.shorts = None  # 太短的針，只留在畫面，不寫進匯出檔
        self.history = []
        self.future = []
        self.restoring = False
        self.edit_group = None
        self.stale = False
        self.mode = self.drag = self.parts = self.cache = self.photo = None
        self.draft = []
        self.index = -1
        self.busy = False
        self.timer = None
        self.position = None
        self.layout(KINDS, CLOSED)
        self.c.bind("<Button-1>", self.press)
        self.c.bind("<Double-Button-1>", self.double)
        self.c.bind("<Button-3>", lambda e: self.finish() if self.draft and not self.panning else None)
        self.c.bind("<B1-Motion>", self.motion)
        self.c.bind("<ButtonRelease-1>", self.release)
        self.bind("<Escape>", self.escape)
        self.bind("<Return>", lambda e: self.finish() if self.mode else self.apply())
        self.bind("<Control-z>", lambda e: self.undo())
        self.bind("<Control-y>", lambda e: self.redo())
        self.bind("<Control-Shift-Z>", lambda e: self.redo())
        textbox.install(self)
        self.bind("<Control-o>", lambda e: self.press_button("開啟"))
        self.bind("<Delete>", self.shortcut)
        self.bind("<space>", self.shortcut)
        self.bind("<BackSpace>", self.shortcut)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh()

    def shortcut(self, event):
        # Native controls handle Space through their own Tk class bindings.
        if event.keysym == "space" and event.widget not in (self, self.c):
            return
        if event.widget.winfo_class() in ("Entry", "TEntry", "TCombobox", "Text",
                                         "Spinbox", "TSpinbox"):
            return
        if event.keysym == "BackSpace":
            if self.draft:
                self.undo()
            return "break"
        self.delete_selected() if event.keysym == "Delete" else self.press_button("播放")
        return "break"

    def delete_target(self, label=None):
        """現在按下去會刪什麼：回傳（種類, 不能刪的原因）。所有刪除都只問這裡。

        label 是按鈕名稱；不給就是 Delete 鍵和「編輯」選單，照選中的東西決定。
        """
        obj = self.doc["objects"][self.index] if 0 <= self.index < len(self.doc["objects"]) else None
        if self.busy:
            return None, "正在計算，請稍等"
        if self.mode:
            return None, "先完成或取消目前畫的"
        if not self.doc["objects"]:
            return None, "先畫一件物件，或匯入 SVG"
        if obj is None:
            return None, "先選一件物件"
        if self.parts:
            return None, "看針路時不能刪除，先按 Esc 回去編輯"
        if label == "刪除":
            return "object", ""
        if label == "刪點":
            return ("node", "") if self.node is not None else (None, "先用節點工具點一個點")
        if label == "移除孔洞":
            return ("hole", "") if self.picked_hole() else (None, "先點一個洞" if holes(obj) else "這一件沒有洞")
        if label in ("刪除此條", "移除全部"):
            return ("rung", "") if obj.get("rungs") else (None, "這一件沒有方向線")
        part = self.last_pick or "object"
        if part != "object" and dict(node=self.node, rung=self.rung, hole=self.hole_at)[part] is None:
            # 選的點、線或洞已經不在了（刪掉、復原、換工具、換順序……），不能改成刪整件
            return None, "沒有選中點、方向線或洞。要刪整件，請先點那件物件，再按 Delete。"
        if part != "object" and (self.panning or self.editing != "節點"):
            return None, "先按左側的「節點」，看清楚選了什麼再刪"
        return part, ""

    def delete_selected(self, label=None):
        part, reason = self.delete_target(label)
        if not part:
            self.tell(reason)
        elif part == "object":
            if self.ready():
                number = self.index + 1
                if self.change("delete"):
                    self.tell(f"已刪物件 {number}，Ctrl+Z 可回來。")
        elif part == "node":
            self.remove_node()
        elif part == "hole":
            self.remove_hole()
        elif label == "移除全部":
            self.toggle_rungs()
        else:
            self.edit_rungs("delete")
        if part and part != "object":
            self.last_pick = part  # 用按鈕刪的也算，再按 Delete 不會變成刪整件

    def tell(self, msg):
        self.status.config(text=str(msg)[:105])

    def discard(self):
        """可以離開目前設計才回 True。選儲存卻沒存成，就留在原地。"""
        if self.saved == self.doc and not self.draft and not self.pending():
            return True
        answer = self.ask_save()
        return self.save() if answer == "儲存" else answer == "不儲存"

    def ask_save(self):
        """回傳按鈕文字；按 Esc 或關掉視窗等於取消。"""
        name = self.path.name if self.path else "未命名"
        return self.ask("尚未儲存", f"要儲存「{name}」的變更嗎？", ("儲存", "不儲存", "取消"), "儲存")

    def ask(self, title, text, labels, focus, colors=None, off=()):
        """在 Studio 正上方問一題，回傳按鈕文字；按 Esc 或關掉視窗等於最後一個。"""
        box = tk.Toplevel(self, bg="white", padx=24, pady=18)
        box.title(title)
        box.resizable(False, False)
        box.transient(self)
        answer = [labels[-1]]

        def choose(label):
            answer[0] = label
            box.destroy()

        tk.Label(
            box, text=text, bg="white", fg=NAVY, wraplength=420, justify="left"
        ).pack(anchor="w", pady=(0, 16))
        row = tk.Frame(box, bg="white")
        row.pack(anchor="e")
        for label in labels:
            back = (colors or {"儲存": GREEN}).get(label, theme.OPT)
            b = tk.Button(
                row,
                text=label,
                command=lambda label=label: choose(label),
                bg=back,
                fg=NAVY if back == theme.OPT else "white",
                relief="flat",
                padx=14,
                pady=5,
                state="disabled" if label in off else "normal",
            )
            b.bind("<Return>", lambda e, label=label: choose(label))
            b.pack(side="left", padx=(8, 0))
            if label == focus:
                b.focus_set()
        box.bind("<Escape>", lambda e: choose(labels[-1]))
        box.update_idletasks()
        box.geometry(
            f"+{self.winfo_rootx() + (self.winfo_width() - box.winfo_reqwidth()) // 2}"
            f"+{self.winfo_rooty() + (self.winfo_height() - box.winfo_reqheight()) // 3}"
        )
        box.wait_visibility()
        box.grab_set()
        self.wait_window(box)
        return answer[0]

    def tool_name(self):
        return {"hole": "洞", "manual": "逐針", "pen": "鋼筆"}.get(self.mode) or KINDS.get(self.mode, "")

    def shortfall(self):
        """目前畫的為什麼還不能完成；可以完成就回空字串。"""
        if self.mode == "satin":
            return self.satin_input.error
        need, n = 3 if self.mode in ("fill", "hole") else 2, len(self.draft)
        return f"至少要 {need} 點，還差 {need-n} 點" if n < need else ""

    def switch(self, verb="切換"):
        """要離開畫圖的動作都先經過這裡；可以繼續才回 True。畫到一半會先問。"""
        if not self.mode:
            return self.apply()
        if not self.draft:
            self.reset()
            return True
        short = self.shortfall()
        done, drop, stay = f"完成並{verb}", f"取消並{verb}", "繼續畫"
        answer = self.ask(
            "還沒畫完",
            f"{self.tool_name()}還沒畫完，要怎麼做？" + (f"\n{short}{'才能完成' if '還差' in short else ''}" if short else ""),
            (done, drop, stay),
            stay if short else done,
            {} if short else {done: GREEN},
            (done,) if short else (),
        )
        if answer == done:
            self.finish()
            return not self.mode  # 檢查沒過就留在畫圖，錯誤已經寫在左下角
        if answer == drop:
            self.reset()  # 草稿留在復原裡
            return True
        self.c.focus_set()
        self.tell(f"繼續畫{self.tool_name()}，已點的點都還在。")
        return False

    def close(self):
        if self.busy:
            self.tell("正在計算，請稍等")
        elif self.switch("關閉") and self.discard():
            self.stop()
            self.pool.shutdown()
            self.temp.cleanup()
            self.destroy()

    def escape(self, event=None):
        """畫到一半按 Esc 是取消；鋼筆還沒點時，回到選取。"""
        if self.editing == "鋼筆" and not self.draft and not self.parts and self.mode != "hole":
            self.reset()
            self.use("選取")
        else:
            self.reset()

    def reset(self):
        if self.mode and self.draft:
            self.history.append(self.snapshot())
            self.future.clear()
        self.mode = self.parts = self.drag = self.node = self.rung = None
        self.draft = []
        self.add_points(False)
        self.draw()
        if self.editing == "鋼筆":
            self.tell(self.pen_hint())
        else:
            self.tell("點物件來選取，點兩下改節點。")

    def update_doc(self, doc, i):
        self.clear_warning()
        self.folder_button.pack_forget()
        self.edit_group = None
        self.stale = (self.stale or bool(self.cache)) and doc != self.saved
        self.doc = doc
        self.index = min(i, len(doc["objects"]) - 1)
        self.cache = self.parts = self.drag = self.mode = None
        self.draft = []
        self.refresh()

    def commit(self, doc, select=None):
        if doc != self.doc:
            self.future.clear()
            self.history.append((self.doc, self.index))
            self.update_doc(doc, self.index if select is None else select)
            self.tell("已變更。可預覽，或直接匯出。")

    def change(self, op, select=None, **args):
        try:
            d = execute(self.doc, op, index=self.index, **args)
        except Exception as e:
            self.tell(e)
            return False
        self.commit(d, select)
        return True

    def snapshot(self):
        return (self.doc, self.index, self.mode, self.draft[:],
                self.values() if self.pending() else None,
                self.satin_input.order.get() if self.mode == "satin" else None,
                self.mode == "satin" and self.split_draft.get(),
                (self.satin_input.width.get(), self.satin_input.smooth.get()) if self.mode == "satin" else None)

    def restore(self, doc, index, mode=None, draft=None, fields=None, order=None,
                split=False, band=None):
        self.restoring = True
        try:
            self.load_photo(doc["reference"])
            self.update_doc(doc, index)
            self.mode, self.draft = mode, draft or []
            if mode:  # 復原回畫到一半，就能接著點
                self.panning, self.editing = False, "節點" if mode == "hole" else "鋼筆"
            if order:
                self.satin_input.order.set(order)
            if band:  # 中心線的寬度和平滑
                self.satin_input.width.set(band[0])
                self.satin_input.smooth.set(band[1])
            for key, value in (fields or {}).items():
                self.vars[key].set(value)
            self.draw()
            if split:  # 重新打開畫圖面板時會先取消勾選
                self.split_draft.set(True)
                self.draw()
        finally:
            self.restoring = False

    def step_field(self, key, back):
        """游標在針法參數欄時，只復原或重做這一格，不動設計的其他地方。"""
        own = self.pending() or self.edit_group and key in self.edit_group[0][1] if back else (
            self.future and (key, len(self.future)) == self.field_undone)
        if not own:
            self.tell(textbox.nothing(self, back))
            return
        self.undo() if back else self.redo()
        self.field_undone = (key, len(self.future)) if back else None
        if key in self.entries:  # 右欄重畫後，游標留在同一格
            self.entries[key].focus_set()

    def redo(self):
        if self.busy or not self.future:
            self.tell(self.why("重做"))
            return
        target, previous = self.future.pop()
        if previous is not None:
            self.history.append(previous)
        self.restore(*target)
        self.tell("已重做")

    def undo(self):
        if self.busy or not (self.draft or self.pending() or self.history):
            self.tell(self.why("復原"))
            return
        previous = None if self.draft or self.pending() else self.history[-1]
        self.future.append((self.snapshot(), previous))
        if self.draft:
            self.draft.pop()
            self.tell("已撤回末點")
            self.draw()
        elif self.pending():
            self.refresh()
            self.tell("已還原未套用欄位")
        elif self.history:
            self.restore(*self.history.pop())
            self.tell("已復原")

    def load_photo(self, name):
        self.photo_key = self.scaled_photo = None
        self.photo = None
        if name:
            try:
                with Image.open(name) as im:
                    im = ImageOps.contain(im.convert("RGBA"), (500, 500))
                    white = Image.new("RGB", im.size, "white")
                    image = white.copy()
                    image.paste(im, mask=im.getchannel("A"))
                    self.photo = Image.blend(white, image, 0.36)
                    self.ref_visible.set(True)
            except Exception as e:
                self.tell("底圖未載入 " + str(e))

    def reference(self):
        if not self.switch():
            return
        path = filedialog.askopenfilename(
            filetypes=[("底圖", "*.png *.jpg *.jpeg *.bmp")]
        )
        if path:
            old = self.photo
            self.load_photo(path)
            if self.photo:
                self.change("reference", path=path)
            else:
                self.photo = old
            self.draw()

    def import_svg(self):
        from svg_import import parse

        if self.busy:
            self.tell("正在計算，請稍等")
            return
        if not self.switch():
            return
        path = filedialog.askopenfilename(filetypes=[("SVG", "*.svg")])
        if not path:
            return
        try:
            with open(path, "rb") as stream:
                source, w, h = parse(stream.read(512 * 1024 + 1))
            items = source["objects"]
            if not messagebox.askokcancel(
                "附加 SVG 物件",
                f"頁面 {w:g} × {h:g} mm，共 {len(items)} 件。依原順序附加，群組保留名稱。\n描邊取中心線作平針，忽略線寬。實色區作填針。\n曲線取樣為折線節點。請自行調整針法、順序與重疊。",
            ):
                return
            doc = validate({**self.doc, "objects": self.doc["objects"] + items})
            self.future.clear()
            self.history.append((self.doc, self.index))
            self.update_doc(doc, len(self.doc["objects"]))
            self.tell(f"已附加 {len(items)} 件，可拖曳節點或復原。請手動核對後再重算。")
        except Exception as e:
            self.tell("未匯入 SVG：" + str(e))

    def open(self):
        if not self.switch() or not self.discard():
            return
        path = filedialog.askopenfilename(filetypes=[("Studio", "*.json")])
        if not path:
            return
        try:
            raw = json.loads(Path(path).read_text(encoding="utf8"))
            doc = validate(raw)
            self.shown = self.rung = self.node = None
            loose = [str(i) for i, (a, b) in enumerate(zip(raw["objects"], doc["objects"]), 1)
                     if "centerline" in a and "centerline" not in b]
            self.saved = doc
            self.path = Path(path) if self.can_save_here(Path(path)) else None
            self.history = []
            self.future.clear()
            self.tell(f"已開啟。第 {'、'.join(loose)} 件的兩側和中心線對不上，已當一般平包針。"
                      if loose else "已開啟")
            self.load_photo(doc["reference"])
            self.update_doc(doc, 0)
        except Exception as e:
            self.tell(e)

    def save(self):
        """存回目前檔案，還沒有檔案才問位置。存成才回 True。"""
        if not self.path:
            return self.save_as()
        return self.apply() and self.write(self.path)

    def save_as(self):
        if not self.apply():
            return False
        path = filedialog.asksaveasfilename(
            title="另存新檔" + ("（目前畫的還沒完成，不會存進檔案）" if self.draft else ""),
            defaultextension=".json",
            filetypes=[("Studio", "*.json")],
            initialfile=self.path.name if self.path else "未命名.json",
            initialdir=str(self.path.parent) if self.path else getattr(self, "review_dir", None),
        )
        return bool(path) and self.write(Path(path))

    def can_save_here(self, path):
        return not hasattr(self, "review_dir") or path.resolve().is_relative_to(self.review_dir)

    def write(self, path):
        if not self.can_save_here(path):
            self.tell(f"體驗版請另存到 {self.review_dir}")
            return False
        # 先寫同資料夾的暫存檔再替換，中途失敗時原檔完好。
        temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
        try:
            with temp.open("w", encoding="utf8") as f:
                json.dump(self.doc, f, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp, path)
        except OSError as e:
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                pass
            self.tell(f"沒有存成，原檔未變。{e}")
            return False
        self.edit_group = None
        self.path, self.saved = path, self.doc
        self.update_state()
        self.tell(("目前畫的還沒完成，沒有存進檔案。" if self.draft else "") + f"已儲存 {path}")
        return True

    def ready(self):
        if self.mode:
            self.tell("請完成或取消繪製")
            return False
        return self.apply()

    def start(self, k):
        if k == self.mode:  # 按正在用的工具：不清掉已點的點，也從平移回來
            self.panning = False
            self.draw()
            self.tell(f"繼續畫{self.tool_name()}，已點的點都還在。")
            return
        if not self.switch():
            return
        self.reset()
        self.panning = False
        self.mode = k
        if k == "hole":
            self.edit_nodes()  # 洞畫完或取消，都回到節點
        else:
            self.editing = "鋼筆"
        if k in self.drawing_tools:
            self.last_pen = k
        if k == "satin":
            self.satin_input.order.set(self.satin_input.preferred)
        self.edit_group = None
        self.draw()
        if k == "manual":
            self.tell(
                "每次點擊指定一個針點，請避開過近或過長的針距。完成後可選首尾鎖針。"
            )
            return
        self.tell(
            "點法隨時可換，已點的點會保留。Enter 完成，Ctrl+Z 退一點。"
            if k == "satin"
            else self.PEN_HINT
        )

    PEN_HINT = "點一下加一點。點回第一點變成色塊，按 Enter 完成線條。"

    def pen_hint(self):
        return {"pen": self.PEN_HINT, "manual": "每點一下就是一針，請避開過近或過長的針距。"}.get(
            self.last_pen, "點一下開始畫平包針。")

    def pen(self, name):
        """選畫法。還沒點之前右欄照常可用，點下第一點才開始畫。"""
        if name == self.mode or name == "satin":
            self.start(name)
            return
        if not self.switch():
            return
        self.reset()
        self.panning, self.editing, self.last_pen = False, "鋼筆", name
        self.draw()
        self.tell(self.pen_hint())

    def closes(self, e):
        """這一下是不是點回第一點。按住 Shift 不吸附。"""
        return (self.mode in ("pen", "hole", *CLOSED) and len(self.draft) >= 3 and not getattr(e, "state", 0) & 1
                and math.dist(self.screen(*self.draft[0]), (e.x, e.y)) <= 8 * self.dpi_factor)

    def near_start(self, e):
        """靠近第一點時放大變色，讓人知道再點就會封閉。"""
        near = not self.panning and self.closes(e)
        if near == self.at_start and near == bool(self.c.find_withtag("close")):
            return
        self.at_start = near
        self.c.delete("close")
        if near:
            x, y = self.screen(*self.draft[0])
            r = 9 * self.dpi_factor
            self.c.create_rectangle(x-r, y-r, x+r, y+r, fill=GREEN, outline="white", width=2, tags="close")
        if near or self.mode:
            self.tell("點一下就封閉。按住 Shift 可以不封閉。" if near else f"繼續畫{self.tool_name()}，按 Enter 完成。")

    def method(self, target):
        if not self.ready():
            return
        obj = self.doc["objects"][self.index]
        if target == obj["kind"]:
            self.tell(HINTS["逐針"] if target == "manual" else f"已經是{KINDS[target]}")
            return
        extra, playing = {}, bool(self.parts)
        if target == "satin" and "satin" not in obj.get("saved_params", {}):  # 第一次換，用中心線畫法的寬度
            try:
                extra["width"] = float(self.satin_input.width.get())
            except ValueError:
                extra["width"] = 3
            if extra["width"] > 10:
                extra["params"] = {"split_mm": 7}
        if not self.change("method", kind=target, **extra):
            return
        if target in CLOSED:
            self.last_face = target
        elif target != "satin":
            self.last_line = target
        lost = "rungs" in obj or "cycles" in obj or {"start", "end"} & set(obj.get("commands", {}))
        if playing:
            self.preview()
        self.tell(f"已換成{KINDS[target]}，點不變。" + (
            "方向線和起收針位置已移除，Ctrl+Z 可復原。" if obj["kind"] == "satin" and lost else ""))

    def smooth(self):
        if self.index < 0 or not self.ready():
            return
        self.change(
            "smooth", enabled=not self.doc["objects"][self.index].get("smooth", False)
        )

    def remove_hole(self):
        if not self.ready():
            return
        number, count = self.picked_hole(), len(holes(self.doc["objects"][self.index]))
        if self.change("delete_hole", hole=number):
            self.tell(f"已刪洞 {number}" + ("，其他洞不變。" if count > 1 else "。") + "Ctrl+Z 可回來。")

    def hole(self):
        if self.mode == "hole":
            self.start("hole")
            return
        if not self.switch():
            return
        if (
            self.index < 0
            or self.doc["objects"][self.index]["kind"] not in FILL_METHODS
        ):
            self.tell("先選取填針物件")
            return
        rings = holes(self.doc["objects"][self.index])
        if len(rings) >= 20:
            self.tell("最多 20 個洞")
        else:
            self.start("hole")
            self.tell("在色塊裡點三點以上，完成後加成新的洞。")

    def picked_hole(self):
        """選中第幾個洞；沒選就是 None。"""
        if not 0 <= self.index < len(self.doc["objects"]):
            return None
        count = len(holes(self.doc["objects"][self.index]))
        return 1 if count == 1 else self.hole_at if self.hole_at and self.hole_at <= count else None

    def pick_hole(self, number):
        self.hole_at = number
        self.show_holes()
        self.update_state()
        self.draw()

    def show_holes(self):
        """右欄的洞編號跟著畫布選的走。"""
        obj = self.doc["objects"][self.index] if 0 <= self.index < len(self.doc["objects"]) else {}
        count, picked = len(holes(obj)) if obj else 0, self.picked_hole()
        if count > 6:
            self.hole_box.set(f"洞 {picked}" if picked else "選一個洞")
        else:
            for n in range(1, count+1):
                self.mark(f"洞 {n}", n == picked)

    def hole_section(self, obj):
        count = len(holes(obj))
        if not count:
            return

        hint = hole_spacing_tip(obj)
        if hint:
            tk.Label(self.line(self.panel), text=hint, wraplength=232, justify="left",
                     bg="white", fg=NAVY).pack(anchor="w")

        def pick(number):
            self.edit_nodes()
            self.pick_node(None)
            self.pick_hole(number)
            self.tell(f"已選洞 {number}。「刪除洞」只刪這一個。")

        if count > 6:
            row = self.line(self.panel)
            tk.Label(row, text="洞", bg="white", fg=NAVY).pack(side="left")
            box = self.hole_box = ttk.Combobox(row, state="readonly", width=9,
                                               values=[f"洞 {n}" for n in range(1, count+1)])
            box.pack(side="right")
            box.bind("<<ComboboxSelected>>", lambda e: pick(box.current()+1))
            return
        for n in range(1, count+1):
            if n % 3 == 1:
                row = self.line(self.panel)
            self.button(row, f"洞 {n}", lambda number=n: pick(number), look="choice")

    def finish(self, closed=False):
        if self.mode and self.mode != "satin" and self.shortfall():
            self.tell(self.shortfall())
        elif self.mode == "hole":
            auto = self.doc["objects"][self.index]["kind"] == "fill" and sharp_hole(self.draft)
            if self.change("add_hole", points=self.draft, around_holes=auto):
                self.reset()
                number = len(holes(self.doc["objects"][self.index]))
                self.pick_hole(number)
                self.tell(f"已加洞 {number}。" + ("偵測到尖角，已開啟「連接線繞開洞」。" if auto else "拖曳白點可調整。"))
        elif self.mode:
            points = self.draft
            extra = {}
            if self.mode == "satin":
                panel = self.satin_input
                error = panel.finish_error(points)
                if error:
                    self.tell(error)
                    return
                points = panel.left + panel.right
                if panel.order.get() == "center":
                    extra = dict(centerline=panel.center,
                                 smooth=panel.smooth.get())
            i = len(self.doc["objects"])
            self.change(
                "add",
                select=i,
                kind=self.mode if self.mode != "pen" else self.last_face if closed else self.last_line,
                color=PALETTE[i % len(PALETTE)],
                points=points,
                params={"split_mm": 7} if self.mode == "satin" and self.split_draft.get() else {},
                **extra,
            )
        if not self.mode:
            self.draw()  # 鋼筆還在，再點就畫下一件

    def order(self, v):
        if self.index < 0 or not self.ready():
            return
        self.change("order", select=self.index + v, to=self.index + v)

    def suggest_order(self):
        """算出比較省的順序，說明清楚後由使用者決定；沒按套用就什麼都不改。"""
        if self.busy:
            self.tell(self.why("建議順序"))
            return
        if not self.switch() or not self.doc["objects"]:
            return
        self.busy = True
        self.update_state()
        doc = self.doc
        self.tell("正在找比較省的順序…")
        job = self.pool.submit(route_order.suggest, doc)

        def poll():
            if not job.done():
                self.after(60, poll)
                return
            self.busy = False
            self.update_state()
            try:
                plan = job.result()
            except Exception as e:
                self.tell("算不出建議順序，設計沒有改。" + str(e))
                return
            if self.doc is not doc or self.mode or self.pending():
                self.tell("設計已變更，請重新按一次")
                return
            message = route_order.explain(doc, plan)
            if not plan["changed"]:
                self.tell(message.split("\n")[0])
                self.ask("建議繡的順序", message, ("知道了",), "知道了")
                return
            if self.ask("建議繡的順序", message, ("套用", "不改"), "套用", {"套用": GREEN}) != "套用":
                self.tell("沒有改，順序維持原樣。")
                return
            select = plan["order"].index(self.index) if self.index >= 0 else None
            self.commit(route_order.apply(doc, plan), select)
            self.tell("已換成建議的順序，按一次 Ctrl+Z 可以全部復原。")

        poll()

    def pick(self, e):
        selection = self.rows.selection()
        if not selection:
            return
        item = selection[0]
        if item.startswith("group"):
            self.jump_layer(int(item[5:]))
        elif int(item) != self.index and int(item) in self.layer_members:
            self.jump_layer_member(self.layer_members.index(int(item)))
        elif int(item) != self.index:
            self.select_layer_object(int(item))
        self.highlight()

    def highlight(self):
        if self.index >= 0:
            item = str(self.index)
            if self.rows.selection() != (item,):
                self.rows.selection_set(item)
            self.rows.focus(item)
            self.rows.see(item)

    def row_data(self, i):
        obj = self.doc["objects"][i]
        color = obj["color"]
        size = round(14 * self.dpi_factor)
        mark = round(5 * self.dpi_factor)  # 有提醒時色塊左邊多一條橘線，選中也看得到
        chip = tk.PhotoImage(master=self, width=size + mark, height=size)
        if i in self.warned:
            chip.put("#e8590c", to=(0, 0, mark - 2, size))
        chip.put(NAVY, to=(mark, 0, mark + size, size))
        chip.put(color, to=(mark+1, 1, mark+size-1, size-1))
        self.chips[i] = chip
        needle = obj.get("thread", {}).get("needle", "—")
        details = "、".join(f"{FIELDS[k][0].split('（')[0]} {('開' if v else '關') if isinstance(v, bool) else v}"
                           for k, v in obj["params"].items())
        text = labels.object_label(obj, i+1, 60)
        self.row_tips[i] = f"{text}\n{color}　針位 {needle}\n{details}"
        # 名稱太長就縮短，不讓列被切掉
        font = tkfont.Font(self, font=theme.font(self.dpi_factor))
        room = self.rows.column("#0", "width") - size - mark - round(60 * self.dpi_factor)
        fits = next(n for n in range(60, 0, -1) if n < 5 or font.measure(labels.object_label(obj, i+1, n)) <= room)
        return dict(text="  " + labels.object_label(obj, i+1, fits), image=chip, tags=("warned",) if i in self.warned else ())

    def populate_rows(self):
        self.layers()
        self.rows.delete(*self.rows.get_children())
        self.chips, self.row_tips = {}, {}
        grouped = any(o.get("svg_layer") for o in self.doc["objects"])
        for n, members in enumerate(self.layer_groups):
            parent = ""
            if grouped:
                parent = self.rows.insert("", "end", iid=f"group{n}", open=True,
                    text=f"{self.layer_names[n]} · {len(members)} 件", tags=("group",))
            for i in members:
                self.rows.insert(parent, "end", iid=str(i), **self.row_data(i))
        self.fit_rows()
        self.highlight()

    def clear_warning(self):
        self.warning.pack_forget()
        self.set_warned(())

    def set_warned(self, items):
        items = frozenset(items)
        changed, self.warned = self.warned ^ items, items
        for i in changed:
            if self.rows.exists(str(i)):
                self.rows.item(str(i), **self.row_data(i))

    def show_warning(self, report, shorts=None):
        self.clear_warning()
        over = [(x["object"], limit_warning(x)) for x in report["fill_limits"] if x["status"] == "over"]
        found = shorts or {}
        long, short = ([(x["objects"][0], short_stitch.text(x), x) for x in found.get(key, [])]
                       for key in ("long", "warnings"))
        over += long
        lost = [(x[-1], short_stitch.unclear(x)) for x in found.get("unclear", [])]
        items = over + short + lost
        if not items:
            return
        self.set_warned(x[0]-1 for x in items)
        title = ("、".join(f"{len(x)} 件{name}" for x, name in ((over, "太長"), (short, "太短"), (lost, "無法判斷")) if x)
                 if short or long or lost else f"{len(over)} 件超過設定")
        pos = 0

        def jump():
            nonlocal pos
            if not self.ready() or not self.cache:
                return
            if len(items[pos]) > 2:
                self.show_spots(items[pos][2])
            else:
                self.select_layer_object(items[pos][0] - 1)
            if len(items) > 1:
                if len(items[pos]) == 2:
                    self.tell(items[pos][1])
                pos = (pos + 1) % len(items)
                self.warning.config(text=f"{title}，下一件：第 {items[pos][0]} 件")

        label = items[0][1] if len(items) == 1 else f"{title}，先看第 {items[0][0]} 件"
        self.warning.config(text=label, command=jump)
        self.warning.pack(side="left", before=self.status)

    def show_spots(self, item):
        """留在針路預覽，選中那一件，把有問題的針圈起來。"""
        self.stop()
        self.position = None
        self.index = item["objects"][0] - 1
        self.parts = self.last_parts
        self.spots = item["spots"]
        x, y = short_stitch.place(item, self.stitch_center)
        self.navigation()
        u, v = self.screen(x, y)
        if not (20 < u < self.c.winfo_width()-20 and 20 < v < self.c.winfo_height()-20):
            self.dx += self.c.winfo_width()/2 - u  # 放大後可能在畫面外，移到中間
            self.dy += self.c.winfo_height()/2 - v
        self.refresh()
        self.tell(short_stitch.text(item) + (f"，位置 X {x:.1f}、Y {y:.1f} mm" if self.aligned else ""))

    def paint_spots(self):
        ox, oy = self.stitch_center
        for n, ends in reversed(list(enumerate(self.spots))):
            (x, y), (u, v) = [self.screen(ox + a/10, oy + b/10) for a, b in ends]
            self.c.create_line(x, y, u, v, fill="#e8590c", width=1 if n else 3, tags="spot-line")
            if n and abs(x-u) + abs(y-v) > 16:
                continue  # 夠長的針塗色就看得到，圈太多會糊成一團
            r = 8 if n else 14  # 大圈是最短（最長）那一針
            x, y = (x+u)/2, (y+v)/2
            for ink, width in (("white", 6), ("#e8590c", 3)):
                self.c.create_oval(x-r, y-r, x+r, y+r, outline=ink, width=width, tags="spot")

    def show_audit(self):
        if not self.ready():
            return
        if self.cache is None or self.busy:
            self.tell("請先重算預覽")
            return
        folder = self.cache
        r = json.loads((folder / "audit.json").read_text(encoding="utf8"))
        popup = tk.Toplevel(self)
        self.audit_window = popup
        popup.title("針路檢查")
        lines = [
            summary(r, warnings=False),
            "跳針為移動指令，剪線未知。畫面不能確認布料縮率或實際線色。",
            "依本專案填針設定對照整段，含底針與連接針。未套用布料門檻。",
            "",
        ]
        for n, b in enumerate(r["blocks"], 1):
            lines.append(
                f"{n:02}   {b['rgb']}   {b['count']} 點    最長 {b['max_mm']:.3f} mm    指令 {b['max_record']}"
            )
        warnings = {}
        for x in r["fill_limits"]:
            if x["status"] == "over":
                warnings[len(lines)+1] = x["object"]-1
                lines.append(limit_warning(x))
                continue
            result = {
                "shared": "合併色段，單件未知",
                "over": "超出設定",
                "within": "未超出設定",
            }[x["status"]]
            lines.append(
                f"填針物件 {x['object']}   設定 {x['requested_mm']} mm    {result}"
            )
        lines.append("")
        if self.shorts is None:
            lines.append("太短的針沒有檢查到，請重算預覽")
        else:
            for x in self.shorts.get("unclear", []):
                warnings[len(lines)+1] = x[-1]-1
                lines.append(short_stitch.unclear(x))
            for x in self.shorts.get("long", []) + self.shorts["warnings"]:
                warnings[len(lines)+1] = x
                lines.append(short_stitch.text(x) + "，指令 " + "、".join(map(str, x["records"][:12])))
            lines.append(f"短於 {short_stitch.LIMIT_MM} mm 但不提醒：填針換行 {self.shorts['fill']} 針，首尾固定針 {self.shorts['lock']} 針")
        for h in r["holes"]:
            lines.extend(["", f"物件 {h['object']} 留空區（不含孔邊，檢查所有色段）"])
            for key, label in [
                ("interior_points", "孔內落針"),
                ("stitch_segments", "穿入針步"),
                ("jump_segments", "涉孔跳針"),
            ]:
                lines.append(f"{label}   {len(h[key])} 筆")
                for d in h.get("details", {}).get(key, [])[:12]:
                    lines.append(
                        f"  指令 {d['record']} 色段 {d['color_block']} {d['rgb']}："
                        f"{d['from_mm']} → {d['to_mm']} mm"
                    )
        lines += [
            "",
            "每類顯示前 12 筆。座標以設計左上角為原點；完整紀錄見 audit.json。",
            "底布、襯材與線材待實繡確認。數位留白不保證成品淨空。",
        ]
        text = tk.Text(
            popup,
            width=80,
            height=min(24, len(lines) + 3),
            wrap="char",
            padx=18,
            pady=12,
            fg=NAVY,
        )
        text.insert("1.0", "\n".join(lines))
        for line, index in warnings.items():
            tag = f"warning{line}"
            text.tag_add(tag, f"{line}.0", f"{line}.end")
            text.tag_configure(tag, foreground="#842c00", background="#fff0cd", underline=True)
            def select(event, i=index):
                if self.cache == folder:
                    self.show_spots(i) if isinstance(i, dict) else self.select_layer_object(i)
                    popup.destroy()
            text.tag_bind(tag, "<Button-1>", select)
        text.config(state="disabled")
        scroll = tk.Scrollbar(popup, command=text.yview)
        text.config(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        text.pack(fill="both", expand=True)

    def add_points(self, on=None):
        """加點模式：在邊線上點一下加一點，按 Esc 或再按一次按鈕結束。"""
        want = not self.adding if on is None else on
        if want and (not self.ready() or self.busy or self.index < 0):
            return
        if want and self.parts:
            self.reset()  # 針路預覽裡看不到邊線
        if want == self.adding:
            return
        if want:
            self.edit_nodes()
        self.adding = want
        self.draw()
        if want:
            self.tell("在邊線上點一下就加一點，加完可直接拖。Esc 結束。")

    def press_hole(self, p, node, tags):
        """節點工具：點洞的邊、洞裡或洞上的點，都算選那個洞。"""
        if self.editing != "節點" or self.adding or self.index < 0:
            return
        obj = self.doc["objects"][self.index]
        if node is not None:
            number = nodes.split(obj, node)[0] or None
        elif any(t.startswith("obj") and t != f"obj{self.index}" or t.startswith(("rung", "line")) for t in tags):
            number = None
        else:
            number = hole_ops.pick(obj, p, 4/self.scale)
        if number != self.hole_at:
            self.pick_hole(number)
        if number and node is None:
            self.tell(f"已選洞 {number}。Delete 或「刪除洞」只刪這一個。")

    def pick_node(self, node):
        self.node = node
        if node is not None:
            self.rung = None
        self.update_state()
        self.draw()

    def after_nodes(self, old, text):
        """加、刪點後，把一起變動的事說清楚。"""
        new = self.doc["objects"][self.index]
        was, now = old.get("commands", {}), new.get("commands", {})
        lost = [name for key, name in (("start", "起針"), ("end", "收針")) if key in was and key not in now]
        gone = len(old.get("rungs", [])) - len(new.get("rungs", []))
        if lost:
            text += f"{'和'.join(lost)}原本在這裡，已回到自動。"
        if gone:
            text += f"那一段的 {gone} 條方向線也移除了。"
        if "centerline" in old and "centerline" not in new:
            text += "已變回一般平包針，不能再一次改寬度。"
        self.tell(text + "Ctrl+Z 可回來。")

    def insert_node(self, e):
        obj = self.doc["objects"][self.index]
        x, y = 25 + (e.x-self.cx)/self.scale, 25 + (e.y-self.cy)/self.scale
        far, ring, pos, side = nodes.locate(obj, (x, y))
        if far * self.scale > 8:
            self.tell("請點在選取物件的邊線上。Esc 結束加點。")
            return
        if not self.change("insert", pos=pos, hole=ring):
            return
        node = nodes.join(obj, ring, int(pos) + 1)
        if side:  # 點在右側就抓右邊那一點
            node += len(self.doc["objects"][self.index]["points"]) // 2
        self.drag, self.drag_from = node, (e.x, e.y)
        self.pick_hole(ring or None)  # 選中的洞跟著剛加的點走
        self.pick_node(node)
        new = self.doc["objects"][self.index]
        text = f"已加{'一對點' if new['kind'] == 'satin' else '一點'}（{nodes.label(new, node)}）。"
        if new.get("smooth") and not ring:
            text += f"曲線跟著微調，最多移動 {nodes.drift(obj, new):.1f} mm。"
        self.after_nodes(obj, text)

    def remove_node(self):
        if not self.ready() or self.busy or self.index < 0:
            return
        obj = self.doc["objects"][self.index]
        node = self.node
        ring, k = nodes.split(obj, node)
        if self.change("remove", node=k, hole=ring):
            self.pick_node(None)
            self.after_nodes(obj, f"已刪{nodes.label(obj, node)}。")

    def edit_rungs(self, action):
        if not self.ready() or self.busy or self.index < 0:
            return
        obj = self.doc["objects"][self.index]
        lines = list(obj.get("rungs", []))
        self.edit_nodes()
        try:
            if action == "add":
                lines = add_rung(obj)
            elif action == "pairs":
                lines = pair_rungs(obj)
            else:
                number = self.rung_number.get()
                if not number.isdecimal() or not 1 <= int(number) <= len(lines):
                    raise ValueError("請選擇要刪除的方向線編號")
                lines.pop(int(number)-1)
        except ValueError as exc:
            self.tell(exc)
            return
        self.rung = None
        if self.change("rungs", lines=lines):
            self.tell((f"已刪第 {number} 條，" if action == "delete" else "")
                      + f"共 {len(lines)} 條方向線，拖曳藍色端點可調整。")

    def toggle_rungs(self):
        if not self.ready():
            return
        obj = self.doc["objects"][self.index]
        self.change("rungs", lines=[] if obj.get("rungs") else initial_rungs(obj))
        if self.doc["objects"][self.index].get("rungs"):
            self.tell("拖曳藍色端點調整方向。每條線需穿越雙軌各一次，白點只改輪廓。")
        else:
            self.tell("已移除全部方向線。Ctrl+Z 可復原。")

    def pick_rung(self, number):
        """點線、改編號都走這裡，畫面變色的就是會被刪的那條。"""
        self.rung = number
        if number is not None:
            self.node = None
        if number is not None and self.rung_number.get() != str(number+1):
            self.rung_number.set(str(number+1))
        self.draw()

    def type_rung(self, *args):
        text, count = self.rung_number.get(), len(self.doc["objects"][self.index].get("rungs", []))
        self.edit_nodes()
        self.pick_rung(int(text)-1 if text.isdecimal() and 1 <= int(text) <= count else None)

    def refresh(self):
        self.edit_group = None
        self.populate_rows()
        self.entries = {}
        self.errors = {}
        for w in self.panel.winfo_children():
            w.destroy()
        self.vars = {}
        if self.index >= 0:
            obj = self.doc["objects"][self.index]
            thread = {name: obj.get("thread", {}).get(name, "") for name in LABELS}
            self.toggles = {}
            methods = tk.Frame(self.panel, bg=theme.OPT)
            methods.pack(fill="x", pady=3)
            family = (CLOSED if obj["kind"] in CLOSED else {"manual": "逐針"} if obj["kind"] == "manual"
                      else {k: KINDS[k] for k in (*LINES, "satin")})
            for key, label in family.items():
                self.button(
                    methods,
                    label,
                    lambda target=key: self.method(target),
                    look="choice",
                ).config(padx=round(8 * self.dpi_factor))
                self.mark(label, obj["kind"] == key)
                if key in LINES and obj["kind"] == "satin" and "centerline" not in obj:
                    self.buttons[label].config(state="disabled")
                    self.dress(self.buttons[label])
            values = {
                "color": obj["color"],
                **({"band": f"{obj['centerline']['width']:g}"} if "centerline" in obj else {}),
                **defaults(obj["kind"]),
                **obj["params"],
            }
            # 常調的在前：設計色、數字、底針等勾選、方向線，最後才是收起來的線材資料
            if not holes(obj):
                values.pop("around_holes", None)
            for key, value in values.items():
                if type(value) != bool:
                    self.field(self.panel, key, value)
                    if key == "spacing":
                        self.auto_row(obj)
            checks = [k for k, v in values.items() if type(v) == bool]
            if checks and obj["kind"] == "satin":  # 三種底針放同一列
                row = self.line(self.panel)
                tk.Label(row, text="底針", bg="white", fg=NAVY).pack(side="left")
            for key in checks:
                together = obj["kind"] == "satin"
                parent = row if together else self.line(self.panel)
                text = FIELDS[key][0]
                v = self.vars[key] = tk.BooleanVar(value=values[key])
                box = self.toggles[key] = tk.Checkbutton(
                    parent, text=text.replace("底針", "") if together else text, variable=v, bg="white")
                box.pack(side="left")
                self.note(box, key)
            self.hole_section(obj)
            actions = tk.Frame(self.panel, bg="white")
            actions.pack(anchor="w", pady=2)

            if obj["kind"] == "satin":
                if not obj.get("rungs"):
                    self.button(actions, "建立方向線", self.toggle_rungs)
                self.button(actions, "加一條", lambda: self.edit_rungs("add"))
                row = tk.Frame(self.panel, bg="white")
                row.pack(anchor="w", pady=2)
                self.button(row, "改用每一對（取代現有）" if obj.get("rungs") else "用每一對當方向線", lambda: self.edit_rungs("pairs"))
                if obj.get("rungs"):
                    row = tk.Frame(self.panel, bg="white")
                    row.pack(anchor="w", pady=2)
                    self.rung_number = tk.StringVar(self)
                    box = self.rung_box = tk.Spinbox(row, from_=1, to=len(obj["rungs"]), width=4,
                                                     textvariable=self.rung_number)
                    box.pack(side="left")
                    self.button(row, "刪除此條", lambda: self.delete_selected("刪除此條"))
                    row = tk.Frame(self.panel, bg="white")
                    row.pack(anchor="w", pady=(8, 0))
                    self.button(row, "移除全部", lambda: self.delete_selected("移除全部"))
            self.thread_section(thread)
        shown = len(self.doc["objects"]), self.index  # 這兩個都沒變，就是同一件
        count = len(obj.get("rungs", [])) if self.index >= 0 else 0
        points = len(obj["points"]) + sum(map(len, holes(obj))) if self.index >= 0 else 0
        if shown != self.shown or points != self.node_count:
            self.node = None
        rings = len(holes(obj)) if self.index >= 0 else 0
        if shown != self.shown or rings != self.ring_count:
            self.hole_at = None
        self.ring_count = rings
        self.node_count = points
        if shown != self.shown:  # 換物件才回頂端，改同一件時留在原地
            self.inspector.yview_moveto(0)
        if shown != self.shown or count != self.rung_count:
            self.rung = None
        if count:
            self.rung_number.set(str((self.rung or 0)+1))
            self.rung_number.trace_add("write", self.type_rung)
        self.shown, self.rung_count = shown, count
        self.show_holes()
        self.initial = self.values()
        if self.index >= 0:
            self.paint_color()
        for key, var in self.vars.items():
            var.trace_add("write", lambda *args, k=key: self.field_changed(k, *args))
        self.draw()

    def values(self):
        return {k: v.get() for k, v in self.vars.items()}

    def pending(self):
        return self.values() != self.initial

    def choose(self):
        color = colorchooser.askcolor(self.initial["color"])[1]
        if color:
            self.vars["color"].set(color)

    def line(self, parent):
        row = tk.Frame(parent, bg="white")
        row.pack(fill="x", pady=2)
        return row

    def field(self, parent, key, value):
        """一列：左邊名稱，右邊輸入框；說明放在滑鼠提示。"""
        row = self.line(parent)
        v = self.vars[key] = tk.StringVar(value=value)
        if key == "color":
            self.button(row, "設計色", self.choose)
        else:
            name = tk.Label(row, bg="white", fg=NAVY, text="整條寬度 mm" if key == "band" else
                            LABELS[key] if key in LABELS else FIELDS[key][0])
            name.pack(side="left")
            self.note(name, key)
        entry = tk.Entry(row, textvariable=v, width=9)
        entry.pack(side="right")
        self.note(entry, key)
        self.watch_field(key, entry)

    def auto_row(self, obj):
        auto = self.vars["auto"] = tk.BooleanVar(value=bool(obj.get("cycles")))
        cycles = self.vars["cycles"] = tk.StringVar(value=obj.get(
            "cycles", max(1, round(center_length(obj) / obj["params"]["spacing"]))))
        row = self.line(self.panel)
        target = tk.Entry(row, width=9, textvariable=cycles)
        target.pack(side="right")
        self.note(target, "cycles")
        self.watch_field("cycles", target)

        def switch():
            self.entries["spacing"].config(state="disabled" if auto.get() else "normal")
            target.config(state="normal" if auto.get() else "disabled")

        box = self.toggles["auto"] = tk.Checkbutton(
            row, text="自動換算 · 目標週期", variable=auto, command=switch, bg="white")
        box.pack(side="left")
        self.note(box, "auto", f"\n現在的間距 {spacing_mm(obj):.3f} mm")
        switch()

    def thread_section(self, thread):
        """線材資料平常收著，有填就在標題寫摘要。"""
        filled = " ".join(str(v) for v in thread.values() if v != "")
        filled = filled if len(filled) <= 12 else filled[:11] + "…"
        self.button(self.line(self.panel), "線材資料", self.toggle_thread, look="out",
                    text="線材資料　" + ("收起" if self.thread_open else filled or "展開"))
        self.thread_box = tk.Frame(self.panel, bg="white")
        for key, value in thread.items():
            self.field(self.thread_box, key, value)
        if self.thread_open:
            self.thread_box.pack(fill="x")

    def toggle_thread(self):
        if self.apply():
            self.thread_open = not self.thread_open
            self.refresh()

    def watch_field(self, key, entry):
        self.entries[key] = entry
        self.errors[key] = tk.Label(self.panel, fg="#932222", bg="white",
                                    anchor="w", justify="left", wraplength=260)
        entry.bind("<FocusOut>", lambda e: self.apply() if entry.winfo_exists()
                   and not getattr(self, "annotating", False) else None)

    def paint_color(self):
        color = self.doc["objects"][self.index]["color"]
        rgb = [v/65535 for v in self.winfo_rgb(color)]
        linear = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in rgb]
        light = sum(v*w for v, w in zip(linear, (.2126, .7152, .0722)))
        self.buttons["設計色"].config(bg=color, fg="black" if light > .179 else "white",
                                       relief="solid", bd=1)

    def field_changed(self, key, *args):
        if self.restoring:
            return
        if key in self.errors:
            self.errors[key].pack_forget()
            self.entries[key].config(bg="white")
        self.update_state(*args)
        if isinstance(self.vars[key], tk.BooleanVar) or (
            key == "color" and re.fullmatch("#[0-9a-fA-F]{6}", self.vars[key].get())
        ):
            self.apply(quiet=True)

    def apply(self, quiet=False):
        values = self.values()
        changed = [k for k, value in values.items() if value != self.initial[k]]
        if not changed:
            return True
        key = changed[0]
        fields = values.copy()
        color = fields.pop("color")
        thread = {k: fields.pop(k).strip() for k in LABELS}
        extra = {}
        try:
            if not re.fullmatch("#[0-9a-fA-F]{6}", color):
                key = "color"
                raise ValueError("請輸入 # 及六位十六進位色碼")
            if "auto" in fields:
                key = "cycles"
                auto = fields.pop("auto")
                count = fields.pop("cycles")
                extra["cycles"] = int(count) if auto else None
            if "band" in fields:
                key = "band"
                width = float(fields.pop("band"))
                if width != self.doc["objects"][self.index]["centerline"]["width"]:
                    extra["width"] = width
            params = {}
            for key, value in fields.items():
                params[key] = value if type(value) == bool else float(value)
            key = changed[0]
            doc = execute(self.doc, "set", index=self.index, color=color,
                          params=params, thread=thread, **extra)
        except ValueError as exc:
            if quiet:
                return False
            message = str(exc)
            if message.startswith(("could not convert", "invalid literal")):
                message = "請輸入整數" if key == "cycles" else "請輸入有效數值"
            for k in changed:
                if k in FIELDS and message.startswith(FIELDS[k][0]):
                    key = k
            if key in self.entries:
                entry = self.entries[key]
                entry.config(bg="#ffe4e4")
                error = self.errors[key]
                error.config(text=message)
                error.pack(after=entry.master, fill="x")
            self.tell(message)
            return False
        self.initial = values
        if doc != self.doc:
            group = (self.index, tuple(changed))
            now = monotonic()
            if not self.edit_group or self.edit_group[0] != group or now-self.edit_group[1] > 1:
                self.history.append((self.doc, self.index))
            self.edit_group = (group, now)
            self.future.clear()
            self.doc = doc
            self.cache = self.parts = None
            self.clear_warning()
            self.folder_button.pack_forget()
            self.stale = True
            self.paint_color()
            self.layers()
            self.rows.item(str(self.index), **self.row_data(self.index))
            self.draw()
            self.tell("預覽已過期。可預覽，或直接匯出。")
        self.update_state()
        return True

    def press(self, e):
        self.c.focus_set()
        if self.panning:
            return self.grab_view(e)
        p = self.point(e)
        if not all(0 <= n <= 50 for n in p):
            return
        if self.editing == "鋼筆" and not self.mode:
            if self.busy:
                self.tell("正在計算，請稍等")
                return
            self.start(self.last_pen)
            if not self.mode:
                return
        if self.parts:
            # Reuse editor hit regions without disturbing playback on a miss.
            hit = tk.Canvas(self)
            try:
                self.draw_objects(hit)
                for item in reversed(hit.find_overlapping(e.x-3, e.y-3, e.x+3, e.y+3)):
                    for tag in hit.gettags(item):
                        if tag.startswith("obj"):
                            self.select_layer_object(int(tag[3:]))
                            return
            finally:
                hit.destroy()
            return
        if self.mode:
            if self.closes(e):
                self.finish(closed=True)
                return
            self.future.clear()
            self.draft.append(p)
            self.draw()
            return
        tags = self.c.gettags("current")
        if self.editing == "選取":  # 只選物件；點和方向線要切到節點工具才動得到
            found = [t for item in self.c.find_overlapping(e.x-3, e.y-3, e.x+3, e.y+3)
                     for t in self.c.gettags(item) if t.startswith("obj")]
            tags = found[-1:]
        elif not any(tag.startswith(("rung", "node")) for tag in tags):
            near = [t for item in self.c.find_overlapping(e.x-4, e.y-4, e.x+4, e.y+4)
                    for t in self.c.gettags(item)]
            for kind in ("node", "line"):  # 方向線常壓在白點上，先認白點
                found = [t for t in near if t.startswith(kind)]
                if found:
                    tags = found[-1:]
                    break
        if not self.apply():
            return
        node = next((int(t[4:]) for t in tags if t.startswith("node")), None)
        self.press_hole(p, node, tags)
        if self.adding and self.index >= 0 and not any(t.startswith(("node", "rung")) for t in tags):
            return self.insert_node(e)
        if node != self.node:
            self.pick_node(node)
            if node is not None:
                self.tell(f"已選{nodes.label(self.doc['objects'][self.index], node)}。Delete 刪"
                          + ("這一對" if self.doc["objects"][self.index]["kind"] == "satin" else "這一點")
                          + "，拖曳可移動。")
        picked = next((int(t[4:].split("_")[0]) for t in tags if t.startswith(("rung", "line"))), None)
        if picked != self.rung:
            self.pick_rung(picked)
            if picked is not None:
                self.tell(f"已選第 {picked+1} 條方向線。Delete 刪這一條，拖端點可調整。")
        if self.hole_at is not None and self.node is None and self.rung is None:
            self.last_pick = "hole"
        elif any(tag.startswith("obj") for tag in tags):
            self.last_pick = None  # 點到物件本身，才算改選整件
        for tag in tags:
            if tag.startswith("rung"):
                self.drag = tuple(map(int, tag[4:].split("_")))
                self.drag_from = e.x, e.y
            if tag.startswith("node"):
                self.drag = int(tag[4:])
                self.drag_from = e.x, e.y
            if tag.startswith("obj"):
                self.index = int(tag[3:])
                self.refresh()

    def double(self, e):
        """點兩下：畫圖時完成，選取工具切到節點，節點工具在邊線上加點；其他時候當成再點一下。"""
        if self.editing == "鋼筆" and not self.mode and not self.panning:
            return  # 第一下已經封閉並完成
        if self.mode and not self.panning:
            last = self.draft and math.dist(self.screen(*self.draft[-1]), (e.x, e.y)) <= 8 * self.dpi_factor
            if last or not self.closes(e):  # 第一下已經加了點；想封閉卻沒過檢查時，不改成畫線
                self.finish()
            return
        if self.panning or self.parts or self.adding or self.busy or self.index < 0:
            return self.press(e)
        if self.editing == "選取":
            obj = f"obj{self.index}"
            if any(obj in self.c.gettags(i) for i in self.c.find_overlapping(e.x-3, e.y-3, e.x+3, e.y+3)):
                return self.use("節點")
        elif self.node is None and self.rung is None:
            x, y = 25 + (e.x-self.cx)/self.scale, 25 + (e.y-self.cy)/self.scale
            if nodes.locate(self.doc["objects"][self.index], (x, y))[0] * self.scale <= 8 and self.ready():
                return self.insert_node(e)
        self.press(e)

    def motion(self, e):
        if self.panning:
            return self.move_view(e)
        if self.drag is not None:
            self.draw(self.point(e))

    def release(self, e):
        if self.panning:
            return self.drop_view(e)
        if self.drag is not None:
            node, self.drag = self.drag, None
            if isinstance(node, tuple):
                if max(abs(e.x-self.drag_from[0]), abs(e.y-self.drag_from[1])) < 4:
                    self.draw()  # 只是點選，不算移動
                    return
                lines = deepcopy(self.doc["objects"][self.index]["rungs"])
                lines[node[0]][node[1]] = self.point(e)
                self.change("rungs", lines=lines)
                self.draw()
                return
            center = "centerline" in self.doc["objects"][self.index]
            if self.drag_from and max(abs(e.x-self.drag_from[0]), abs(e.y-self.drag_from[1])) < 4:
                self.draw()  # 只是點一下，不算移動
                return
            ring, k = nodes.split(self.doc["objects"][self.index], node)
            moved = self.change("node", node=k, hole=ring, point=self.point(e))
            self.draw()
            if moved and center and "centerline" not in self.doc["objects"][self.index]:
                self.tell("已變回一般平包針：兩側可各自調整，不能再一次改寬度。Ctrl+Z 可回來。")

    def stop(self):
        if self.timer is not None:
            self.after_cancel(self.timer)
        self.timer = None
        self.retitle("播放", "播放")

    def rewind(self):
        if self.parts:
            self.stop()
            self.position = 0
            self.draw()

    def step(self):
        if self.parts:
            self.stop()
            self.advance(1)

    def advance(self, n):
        total = sum(len(p) for _, p in self.parts)
        if self.position in (None, total):
            self.position = 0
        self.position = min(total, self.position + n)
        self.draw()
        return self.position < total

    def play(self):
        if not self.parts:
            self.tell("請先重算預覽")
            return
        if self.timer is not None:
            self.stop()
            return
        self.retitle("播放", "暫停")

        def tick():
            self.timer = None
            if self.parts and self.advance(10):
                self.timer = self.after(60, tick)
            else:
                self.stop()

        tick()

    def draw(self, ghost=None):
        self.draw_canvas(ghost)
        if self.winfo_exists():
            ruler.draw(self.c, self.scale, *self.screen(0, 0), self.dpi_factor)
        paint_marks(self)

    def draw_canvas(self, ghost=None):
        c = self.c
        c.delete("all")
        self.drawing_panel()
        self.navigation()
        if not self.doc["objects"] and not self.mode and not self.photo:
            c.create_window(c.winfo_width()/2, c.winfo_height()/2, window=self.welcome)
        x0, y0 = self.screen(0, 0)
        x1, y1 = self.screen(50, 50)
        c.create_rectangle(x0, y0, x1, y1, fill="white", outline="")
        self.background()
        for j in range(51):
            if j % 5 and self.scale < 10:
                continue
            x, y = self.screen(j, j)
            ink = "#d5dfdc" if j % 5 == 0 else "#eef3f1"
            c.create_line(x, y0, x, y1, fill=ink)
            c.create_line(x0, y, x1, y, fill=ink)
        if self.parts:
            ox, oy = self.stitch_center
            count = sum(len(p) for _, p in self.parts)
            left = count if self.position is None else self.position
            self.info.config(
                text=f"{count} 針" if self.position is None else f"{left} / {count} 針"
            )
            last = None
            for col, points in self.parts:
                if left <= 0:
                    break
                xy = [self.screen(ox + x, oy + y) for x, y in points[:left]]
                last = xy[-1]
                left -= len(xy)
                if len(xy) > 1:
                    c.create_line(*xy, fill=col, width=1.4, tags="stitches")
                for x, y in xy:
                    c.create_oval(
                        x - 1.5, y - 1.5, x + 1.5, y + 1.5, fill=col, outline=""
                    )
            if last and self.position is not None:
                x, y = last
                c.create_oval(
                    x - 5,
                    y - 5,
                    x + 5,
                    y + 5,
                    fill="#ffca47",
                    outline=NAVY,
                    tags="needle",
                )
            self.paint_spots()
            self.retitle("重算預覽", "返回編輯")
            return
        self.stop()
        self.position = None
        if not self.busy:
            self.retitle("重算預覽", "重算預覽")
        self.info.config(
            text="還沒算針路" if self.doc["objects"] else ""
        )
        self.draw_objects(c, ghost)

    def draw_objects(self, c, ghost=None):
        handles = []
        for i, o in enumerate(
            self.doc["objects"] + [dict(kind=self.mode, points=self.draft, color=GREEN)]
        ):
            pts = o["points"][:]
            chosen = i == (len(self.doc["objects"]) if self.mode else self.index)
            rings = [r[:] for r in holes(o)]
            if chosen and ghost and not isinstance(self.drag, tuple):
                ring, k = nodes.split(o, self.drag)
                (rings[ring-1] if ring else pts)[k] = ghost

            def screen(points):
                return [self.screen(x, y) for x, y in points]

            if chosen:
                if self.mode or self.editing == "節點" and not self.panning:  # 選取工具不顯示可拖的點
                    handles = screen(sum(rings, pts))
                if self.mode == "satin":
                    self.satin_input.paint(c, self.screen)
                    continue
            col = o["color"]
            kw = dict(fill=col, tags=f"obj{i}")
            smooth = o.get("smooth", False)
            if o["kind"] == "ripple" and len(pts) > 2:
                c.create_line(*screen(pts + [pts[0]]), width=2, **kw)
            elif o["kind"] in FILL_METHODS and len(pts) > 2:
                xy = screen(pts)
                start = xy[0]
                for ring in rings:  # 每個洞都從外圈第一點連過去再回來，面才會空出洞
                    inner = screen(ring)
                    xy = xy + [start] + inner + [inner[0]]
                c.create_polygon(*xy, stipple="gray50", **kw)
                c.create_line(*screen(pts + [pts[0]]), fill=col, tags=f"obj{i}")
                picked = self.picked_hole() if chosen and handles and not self.mode else None
                for n, ring in enumerate(rings, 1):
                    lit = n == picked
                    c.create_line(*screen(ring + ring[:1]), fill="#ff7a00" if lit else col, width=3 if lit else 1,
                                  tags=(f"obj{i}", f"hole{n}"))
            elif o["kind"] == "satin" and len(pts) >= 4 and not len(pts) % 2:
                n = len(pts) // 2
                poly = sample(pts[:n], smooth) + sample(pts[n:], smooth)[::-1]
                c.create_polygon(*screen(poly), **kw)
            elif len(pts) > 1:
                if o["kind"] == "manual":
                    for x, y in screen(pts):
                        c.create_oval(x - 3, y - 3, x + 3, y + 3, outline=col, **kw)
                c.create_line(
                    *screen(sample(pts, smooth)),
                    width=4 if o["kind"] == "bean" else 2,
                    **kw,
                )
        lit = set()
        if self.node is not None and not self.mode and self.index >= 0:
            obj, lit = self.doc["objects"][self.index], {self.node}
            if obj["kind"] == "satin":  # 左右一對一起亮，刪的就是這一對
                half = len(obj["points"]) // 2
                lit.add((self.node + half) % (2*half))
        for j, (x, y) in enumerate(handles):
            c.create_rectangle(
                x - 5,
                y - 5,
                x + 5,
                y + 5,
                fill="#ff7a00" if j in lit else "white",
                outline=GREEN,
                width=2,
                tags=f"node{j}",
            )

        if self.index >= 0 and not self.mode and self.drag is None:
            obj = self.doc["objects"][self.index]
            if "centerline" in obj:
                line = centerline.dense(obj["centerline"]["points"], obj.get("smooth", False))[0]
                c.create_line(*screen(line), dash=(4, 3), fill="white", width=2, tags="centerline")

        if self.index >= 0 and not self.mode:
            lines = deepcopy(self.doc["objects"][self.index].get("rungs", []))
            if ghost and isinstance(self.drag, tuple):
                lines[self.drag[0]][self.drag[1]] = ghost
            for j, line in enumerate(lines):
                ends = screen(line)
                chosen = j == self.rung
                ink = "#ff7a00" if chosen else "#1667ca"
                c.create_line(*ends, fill=ink, width=4 if chosen else 2, tags=f"line{j}")
                c.create_text(ends[0][0]+8, ends[0][1]-8, text=str(j+1),
                              fill="#b34700" if chosen else "#124989", tags=f"line{j}")
                for k, (x, y) in enumerate(ends if self.editing == "節點" and not self.panning else ()):
                    c.create_rectangle(
                        x - 4,
                        y - 4,
                        x + 4,
                        y + 4,
                        fill=ink,
                        outline="white",
                        tags=f"rung{j}_{k}",
                    )

    def pack_sample(self):
        if self.busy:
            self.tell("正在計算，請稍等")
            return
        if not self.switch():
            return
        if not self.doc["objects"]:
            self.tell("請先開啟檔案、匯入 SVG 或繪製物件。")
            return
        parent = filedialog.askdirectory(title="選擇打樣 ZIP 儲存位置")
        if not parent:
            return

        def write():
            out = Path(parent) / datetime.now().strftime(
                "Needle-Sample-%Y%m%d-%H%M%S-%f.zip"
            )
            try:
                r = package(self.doc, self.cache, out)
                self.tell(
                    f"已建立打樣包  ·  最大針步 {r['max_stitch_mm']:.3f} mm  ·  {out}"
                )
            except Exception as e:
                self.tell(f"打包失敗  {e}")

        if self.cache:
            write()
        else:
            self.preview(write)

    def calculate(self, doc, folder):
        """在背景執行。太短的針一起算好，放在 self.found 等畫面來拿。"""
        parts, center = render_preview(doc, folder)
        try:
            self.found = folder, short_stitch.find(doc, folder, center)
        except Exception:
            self.found = None, None  # 只是提醒，失敗也不能擋預覽和匯出
        return parts, center

    def preview(self, done=None):
        if self.busy:
            self.tell("正在計算，請稍等")
            return
        if not self.switch():
            return
        if not self.doc["objects"]:
            self.tell("請先開啟檔案、匯入 SVG 或繪製物件。")
            return
        self.add_points(False)
        if self.parts:
            self.reset()
            return
        self.busy = True
        self.update_state()
        self.buttons["重算預覽"].config(text="重算中…", state="disabled")
        doc = self.doc
        folder = Path(self.temp.name) / datetime.now().strftime("%H%M%S%f")
        self.tell("Ink/Stitch 計算中…")
        job = self.pool.submit(self.calculate, doc, folder)

        def poll():
            if not job.done():
                self.after(60, poll)
                return
            self.busy = False
            self.update_state()
            self.retitle("重算預覽", "重算預覽")
            try:
                parts, center = job.result()
                shorts = self.found[1] if self.found[0] == folder else None
                if self.doc != doc or self.mode or self.pending():
                    self.tell("設計已變更，請重新計算")
                    return
                self.stale = False
                self.parts, self.cache, self.shorts = parts, folder, shorts
                self.last_parts, self.spots, self.aligned = parts, [], bool(center)
                self.stitch_center = center or (25, 25)
                self.draw()
                report = json.loads((folder / "audit.json").read_text(encoding="utf8"))
                self.show_warning(report, shorts)
                self.tell(
                    summary(report, warnings=False)
                    + ("" if center else "　預覽位置沒對準，匯出不受影響")
                )
                if done:
                    done()
            except Exception as e:
                self.tell("重算失敗，請檢查 INKSTITCH_CLI 與物件。" + str(e))

        poll()

    def open_folder(self, folder):
        try:
            if os.name == "nt":
                os.startfile(folder)
            else:
                import subprocess, sys
                subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(folder)])
        except OSError as exc:
            self.tell(exc)

    def output(self):
        if not self.switch():
            return
        if not self.cache and not self.busy:
            self.preview(self.output)
            return
        if self.busy:
            self.tell("正在重算預覽")
            return
        parent = filedialog.askdirectory()
        if parent:
            out = Path(parent) / datetime.now().strftime("Studio-%Y%m%d-%H%M%S-%f")
            try:
                shutil.copytree(self.cache, out)
                self.folder_button.config(command=lambda: self.open_folder(out))
                self.folder_button.pack(side="right", before=self.status)
                self.tell("已匯出 " + out.name)
            except OSError as e:
                self.tell(e)


if __name__ == "__main__":
    Studio().mainloop()
