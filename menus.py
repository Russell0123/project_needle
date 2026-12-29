"""最上面的選單。每一項和同名按鈕走同一個函式、用同一份可用狀態。"""

import tkinter as tk

import theme

# (選單, [(顯示文字, 按鈕名稱, 快捷鍵)])；None 是分隔線
LAYOUT = [
    ("檔案", [("開啟…", "開啟", "Ctrl+O"), ("儲存", "儲存", "Ctrl+S"), ("另存新檔…", "另存", "Ctrl+Shift+S"), None,
              ("匯入 SVG…", "匯入 SVG", ""), ("匯入底圖…", "底圖", ""), None,
              ("匯出 DST", "匯出 DST", "Ctrl+E"), ("打樣包", "打樣包", ""), ("工作單", "工作單", ""), None,
              ("結束", "結束", "")]),
    ("編輯", [("復原", "復原", "Ctrl+Z"), ("重做", "重做", "Ctrl+Y"), None,
              ("完成", "完成", "Enter"), ("取消", "取消", "Esc"), None, ("刪除", "刪除", "Delete")]),
    ("檢視", [("放大", "＋", "滾輪"), ("縮小", "－", "滾輪"), ("適合視窗", "適合視窗", "Ctrl+0"), None,
              ("顯示參考底圖", "顯示參考底圖", "")]),
    ("工具", [("選取", "選取", ""), ("節點", "節點", ""), ("鋼筆", "鋼筆", ""), ("平移", "平移", "按住中鍵")]),
    ("物件", [("上移", "上移", ""), ("下移", "下移", ""), None,
              ("產生外框…", "產生外框", ""), ("起針與收針…", "起收針與移動", "")]),
    ("路徑", [("加點", "加點", ""), ("改成曲線", "曲線／折線", ""), ("新增洞", "畫孔洞", ""), None,
              ("刪點", "刪點", "Delete"), ("刪除洞", "移除孔洞", "")]),
    ("針路", [("重算預覽", "重算預覽", "Ctrl+Enter"), ("播放", "播放", "空白鍵"), ("單步", "單步", ""),
              ("回起點", "回起點", ""), None, ("針路檢查", "針路檢查", ""),
              ("建議繡的順序…", "建議順序", "")]),
    ("說明", [("標註問題給總控", "標註", "F8")]),
]
DANGER = ("刪除", "刪點", "移除孔洞")


class Item:
    """只放在選單裡、沒有按鈕的功能；用法和按鈕一樣。"""

    def __init__(self, app, label, fn):
        self.app, self.label, self.fn, self.state = app, label, fn, "normal"

    def __getitem__(self, key):
        return {"state": self.state}[key]

    def config(self, state="normal", **ignored):
        self.state = state

    def invoke(self):
        if self.state != "disabled":
            return self.fn()
        self.app.tell(self.app.why(self.label))

    def winfo_exists(self):
        return True

    def winfo_ismapped(self):
        return False


class Menus:
    def __init__(self, app):
        self.app, self.menus, self.places, self.off = app, {}, {}, {}
        self.before = None
        bar = self.bar = tk.Menu(app, tearoff=False)
        for title, items in LAYOUT:
            menu = self.menus[title] = tk.Menu(bar, tearoff=False, fg=theme.INK, bg="white",
                                               activebackground=theme.TINT, activeforeground=theme.INK)
            for item in items:
                if item is None:
                    menu.add_separator()
                    continue
                text, label, keys = item
                run = app.delete_selected if label == "刪除" else lambda label=label: app.press_button(label)
                if label == "顯示參考底圖":
                    menu.add_checkbutton(label=text, variable=app.ref_visible, command=app.draw)
                else:
                    menu.add_command(label=text, accelerator=keys, command=run)
                self.places[label] = menu, menu.index("end")
                self.off[label] = None
            menu.bind("<<MenuSelect>>", lambda e, m=menu: self.explain(m, e.widget))
            bar.add_cascade(label=title, menu=menu)
        app.configure(menu=bar)

    def enable(self, states):
        """灰色的只換字色、不真的停用：停用的項目 Windows 不會告訴我們滑鼠停在上面，就說不出原因。"""
        for label, enabled in states.items():
            if label in self.places and self.off[label] != (not enabled):
                self.off[label] = not enabled
                menu, i = self.places[label]
                ink = theme.INK if label not in DANGER else theme.RED
                menu.entryconfigure(i, foreground=ink if enabled else theme.OFF,
                                    activeforeground=ink if enabled else theme.OFF)

    def rename(self, label, text):
        menu, i = self.places[label]
        if menu.entrycget(i, "label") != text:
            menu.entryconfigure(i, label=text)

    def label_at(self, menu, i):
        return next((k for k, place in self.places.items() if place == (menu, i)), None)

    def explain(self, menu, widget):
        """滑到選單項目時，左下角說明用途；灰色的說明原因。"""
        i = self.app.tk.call(str(widget), "index", "active")
        label = self.label_at(menu, int(i)) if str(i).isdecimal() else None
        if label is None:
            if self.before is not None and self.app.status["text"] == self.before[1]:
                self.app.status.config(text=self.before[0])
            self.before = None
            return
        text = self.app.why(label) if self.off[label] else self.app.purpose(label)
        old = self.before[0] if self.before else self.app.status["text"]
        self.app.tell(text)
        self.before = old, self.app.status["text"]

    def popup(self, title, label):
        """在選單列的位置打開選單，並停在指定項目。"""
        menu, i = self.places[label]
        menu.activate(i)
        x, y = self.app.winfo_rootx(), self.app.winfo_rooty()
        self.app.tk.call("tk_popup", menu, x, y + menu.yposition(i), i)
