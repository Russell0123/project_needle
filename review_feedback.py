"""Windows client-only annotation. Delivery is always initiated by a button."""
import base64
import ctypes as ct
import http.client
import io
import json
import math
import os
from pathlib import Path
import re
import struct
import tkinter as tk
import uuid

from PIL import Image, ImageDraw, ImageTk
from production import VERSION

OUTBOX = Path(__file__).resolve().parent / "private" / "annotations"
PORT = 8765
LIMIT = 8 * 1024 * 1024


def capture(app):
    # Print into a zero-initialized DIB. Never copy pixels from the screen DC.
    if os.name != "nt" or not app.winfo_viewable():
        raise OSError("目前無法擷取 Studio 視窗")
    app.update_idletasks()
    w, h = app.winfo_width(), app.winfo_height()
    if w * h > 24000000:
        raise OSError("請縮小視窗後重試")
    u, g = ct.windll.user32, ct.windll.gdi32
    ptr = ct.c_void_p
    g.CreateCompatibleDC.restype = g.CreateDIBSection.restype = g.SelectObject.restype = ptr
    dc = ptr(g.CreateCompatibleDC(None))
    if not dc.value:
        raise OSError("無法配置畫面")
    bits = ptr()
    header = struct.pack("<IiiHH24x", 40, w, -h, 1, 32)
    bitmap = ptr(g.CreateDIBSection(dc, header, 0, ct.byref(bits), None, 0))
    old = None
    try:
        if not bitmap.value or not bits.value:
            raise OSError("無法配置圖片")
        old = ptr(g.SelectObject(dc, bitmap))
        if not old.value or not u.PrintWindow(ptr(app.winfo_id()), dc, 3):
            raise OSError("Studio 視窗擷取失敗")
        g.GdiFlush()
        im = Image.frombytes("RGB", (w, h), ct.string_at(bits, w*h*4), "raw", "BGRX")
        if all(a == b for a,b in im.getextrema()):
            raise OSError("畫面空白，請返回後重試")
        return im
    finally:
        if old:
            g.SelectObject(dc, old)
        if bitmap:
            g.DeleteObject(bitmap)
        g.DeleteDC(dc)


def draw_marks(original, shapes):
    out = original.copy()
    pen = ImageDraw.Draw(out)
    width = max(3, round(out.width / 360))
    for kind, x, y, a, b in shapes:
        for color, n in (("white", width+3), ("#dc1641", width)):
            if kind == "圈選":
                pen.ellipse((min(x,a), min(y,b), max(x,a), max(y,b)), outline=color, width=n)
            else:
                angle = math.atan2(b-y, a-x)
                pen.line((x,y,a,b), fill=color, width=n)
                for delta in (-0.48, 0.48):
                    pen.line((a,b,a-width*5*math.cos(angle+delta),
                              b-width*5*math.sin(angle+delta)), fill=color, width=n)
    return out


def enqueue(im, note, selection):
    note = note.strip()
    if not 1 <= len(note) <= 500:
        raise ValueError("請寫 1 到 500 字")
    buf = io.BytesIO()
    im.save(buf, "PNG")
    if buf.tell() > LIMIT:
        raise ValueError("圖片超過 8 MiB，請縮小 Studio 再標註")
    key = uuid.uuid4().hex
    obj = dict(key=key, note=note, selection=selection, version=str(VERSION),
               png=base64.b64encode(buf.getvalue()).decode("ascii"))
    OUTBOX.mkdir(parents=True, exist_ok=True)
    path = OUTBOX / (key + ".json")
    with path.with_suffix(".tmp").open("x", encoding="utf8") as f:
        json.dump(obj, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    path.with_suffix(".tmp").replace(path)
    return path


def deliver(path):
    payload = path.read_bytes()
    entry = json.loads(payload)
    if not isinstance(entry, dict) or entry.get("key") != path.stem:
        raise ValueError("待送檔編號不符")
    # Same user session as the local console page. No proxy or redirects.
    def request(method, url, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=3)
        try:
            conn.request(method, url, body, headers or {})
            r = conn.getresponse()
            if r.status != 200:
                raise OSError(f"HTTP {r.status}")
            return r.read(1024*1024)
        finally:
            conn.close()
    match = re.search(rb'const TOKEN="([A-Za-z0-9_-]+)"', request("GET", "/"))
    if not match:
        raise OSError("無法辨認本機中控台")
    result = json.loads(request("POST", "/api/annotation", payload,
                        {"X-Room-Token":match[1].decode(), "Content-Type":"application/json"}))
    if not isinstance(result, dict) or result.get("key") != path.stem or type(result.get("id")) is not int:
        raise OSError("未收到正確回執")
    path.unlink()
    return result["id"]


class Editor(tk.Toplevel):
    def __init__(self, app, image, selection):
        super().__init__(app)
        self.transient(app)
        self.title("標註 Studio   ·   送給 @總控")
        self.geometry(f"{image.width}x{image.height}+{max(0,app.winfo_rootx())}+{max(0,app.winfo_rooty())}")
        self.original, self.selection = image, selection
        self.marks = []
        self.start = None
        self.tool = tk.StringVar(self, "圈選")
        self.msg = tk.StringVar(self, selection+"  ·  拖曳標註，確認畫面無私人資料再送出")
        bar = tk.Frame(self, bg="#142e42", padx=10, pady=8)
        bar.pack(fill="x")
        for label in ("圈選","箭頭"):
            tk.Radiobutton(bar, text=label, value=label, variable=self.tool,
                           indicatoron=False, selectcolor="#71dace", width=6).pack(side="left", padx=2)
        self.saved_marks = ([], "")
        for label, fn in (("復原",self.undo), ("清除",self.clear), ("返回",self.leave)):
            tk.Button(bar, text=label, command=fn).pack(side="left", padx=4)
        self.retry = tk.Button(bar, command=self.resend)
        self.retry.pack(side="right")
        self.count()
        bottom = tk.Frame(self, padx=12, pady=8)
        bottom.pack(side="bottom", fill="x")
        tk.Label(bottom, textvariable=self.msg, anchor="w").pack(fill="x")
        self.send = tk.Button(bottom, text="送出給總控", command=self.submit,
                              bg="#00655d", fg="white", padx=12)
        self.send.pack(side="right", padx=5)
        self.note = tk.Entry(bottom)
        self.note.pack(fill="x", expand=True, ipady=5)
        self.view = tk.Canvas(self, bg="#263d50", highlightthickness=0)
        self.view.pack(fill="both", expand=True)
        self.view.bind("<Configure>", self.paint)
        self.view.bind("<Button-1>",self.begin)
        self.view.bind("<B1-Motion>",self.move)
        self.view.bind("<ButtonRelease-1>",self.end)
        self.bind("<Escape>",self.leave)
        self.protocol("WM_DELETE_WINDOW",self.leave)
        self.bind("<Control-z>",lambda e:self.undo())
        self.grab_set()
        self.note.focus_set()

    def leave(self, event=None):
        if (self.marks, self.note.get()) == self.saved_marks:
            self.destroy()
            return
        box = tk.Toplevel(self)
        box.transient(self)
        box.title("離開標註")
        box.geometry(f"+{self.winfo_rootx()+40}+{self.winfo_rooty()+60}")
        tk.Label(box, text="離開會丟掉尚未送出的修改。", padx=24, pady=16).pack()
        keep = tk.Button(box, text="繼續標註", command=box.destroy)
        keep.pack(side="left", padx=12, pady=12)
        tk.Button(box, text="丟掉標註", command=self.destroy).pack(side="right", padx=12)
        box.bind("<Escape>", lambda e: box.destroy())
        box.grab_set()
        keep.focus_set()
        self.wait_window(box)
        if self.winfo_exists():
            self.grab_set()
            self.note.focus_set()

    def count(self):
        def age(path):
            try:
                return path.stat().st_mtime
            except OSError:
                return 0
        self.pending = sorted(OUTBOX.glob("*.json"), key=age)
        self.retry.config(text=f"重送全部待送標註（{len(self.pending)}）",
                          state="normal" if self.pending else "disabled")

    def paint(self, event=None, extra=()):
        w,h = self.view.winfo_width(), self.view.winfo_height()
        self.scale = min(w/self.original.width, h/self.original.height)
        size = tuple(max(1,round(n*self.scale)) for n in self.original.size)
        self.dx,self.dy = (w-size[0])//2,(h-size[1])//2
        im = draw_marks(self.original,self.marks+list(extra)).resize(size,Image.Resampling.BILINEAR)
        self.bitmap = ImageTk.PhotoImage(im, master=self)
        self.view.delete("all")
        self.view.create_image(self.dx,self.dy,anchor="nw",image=self.bitmap)

    def point(self,e):
        return tuple(max(0,min(n-1,round(v/self.scale))) for v,n in
                     zip((e.x-self.dx,e.y-self.dy),self.original.size))

    def begin(self,e):
        self.view.focus_set()  # 畫完按 Ctrl+Z 是退標註；游標在文字框時只退文字
        self.start = self.point(e)

    def move(self,e):
        if self.start:
            self.paint(extra=[(self.tool.get(),*self.start,*self.point(e))])

    def end(self,e):
        if self.start and math.dist(self.start,self.point(e))>3:
            self.marks.append((self.tool.get(),*self.start,*self.point(e)))
        self.start = None
        self.paint()

    def undo(self):
        if self.marks:
            self.marks.pop()
        self.paint()

    def clear(self):
        self.marks.clear()
        self.paint()

    def submit(self):
        try:
            path = enqueue(draw_marks(self.original,self.marks),self.note.get(),self.selection)
        except (ValueError,OSError) as exc:
            self.msg.set(f"未送出，請保留畫面。{exc}")
            return
        self.saved_marks = (self.marks.copy(), self.note.get())
        self.send.config(state="disabled")
        self.transmit(path)

    def resend(self):
        failed = []
        for number, path in enumerate(self.pending, 1):
            try:
                deliver(path)
            except (OSError, ValueError, RecursionError, http.client.HTTPException):
                failed.append(f"第 {number} 筆（{path.stem[:10]}）")
        status = f"已送達 {len(self.pending)-len(failed)} 筆"
        if failed:
            status += "，未確認送達，已留本機：" + "、".join(failed)
        self.msg.set(status)
        self.count()

    def transmit(self,path):
        try:
            num = deliver(path)
            self.msg.set(f"已送到中控台 #{num}，請在中控台查看回覆")
        except (OSError, ValueError, http.client.HTTPException) as exc:
            self.msg.set(f"未確認送達，已存本機。中控台開啟後按重送。{exc}")
        self.count()


def annotate(app):
    if app.busy or app.grab_current() or getattr(app,"annotating",False):
        return
    app.annotating = True
    focus = app.focus_get()
    playing = app.timer is not None
    try:
        image = capture(app)
        if playing:
            app.stop()
        i = app.index
        items = app.doc["objects"]
        label = f"第 {i+1} 件 · {app.kinds[items[i]['kind']]}" if 0 <= i < len(items) else "未選物件"
        app.wait_window(Editor(app,image,label))
    except OSError as exc:
        app.tell(exc)
    finally:
        if focus and focus.winfo_exists():
            focus.focus_set()
        app.annotating = False
        if playing and not app.timer:
            app.play()
    return "break"
