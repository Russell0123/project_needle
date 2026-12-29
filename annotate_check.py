"""Run on the isolated desktop only. No connection to the live console."""
import base64
from copy import deepcopy
import io
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import tempfile
from threading import Thread
from unittest.mock import patch
import uuid
from PIL import Image
import review_feedback as rf
import studio

ROOT = Path("output/anno-test") / uuid.uuid4().hex
ROOT.mkdir(parents=True)
received = []


class Mock(BaseHTTPRequestHandler):
    def do_GET(self):
        assert self.path == "/"
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'const TOKEN="review-user"')

    def do_POST(self):
        assert self.path == "/api/annotation"
        assert self.headers["X-Room-Token"] == "review-user"
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        received.append(data)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(dict(key=data["key"], id=123)).encode())


def check_exit(a):
    import tkinter as tk
    ed = rf.Editor(a,rf.capture(a),"未選物件")
    ed.update()
    ed.note.focus_force()
    ed.update()
    choices = []
    def choose(action):
        box = ed.grab_current()
        if box is ed:
            return
        choices.append(action)
        next(b for b in box.winfo_children()
             if isinstance(b,tk.Button) and b["text"]==action).invoke()
    ed.note.insert(0,"保留文字")
    ed.after(80,choose,"繼續標註")
    ed.note.event_generate("<Escape>")
    assert ed.winfo_exists() and ed.note.get()=="保留文字" and len(choices)==1
    ed.note.delete(0,"end")
    ed.marks.append(("圈選",5,5,80,80))
    ed.after(80,choose,"繼續標註")
    ed.tk.call(ed.protocol("WM_DELETE_WINDOW"))
    assert ed.winfo_exists() and ed.marks and len(choices)==2
    ed.after(80,choose,"丟掉標註")
    next(b for frame in ed.winfo_children() for b in frame.winfo_children()
         if isinstance(b,tk.Button) and b["text"]=="返回").invoke()
    assert not ed.winfo_exists() and len(choices)==3 and not received
    print("PASS Esc, window close, return, no automatic send")


def run():
    server = ThreadingHTTPServer(("127.0.0.1",0),Mock)
    rf.PORT = server.server_port
    assert rf.PORT != 8765
    rf.OUTBOX = ROOT/"queue"
    a = studio.Studio()
    a.update()
    doc = json.loads(Path("workstreams/05-windows/qa/QA/ridge.json").read_text("utf8"))
    a.update_doc(doc,0)
    a.update()
    state = deepcopy((a.doc,a.index,a.history,a.saved))
    errors=[]
    def exercise():
        try:
            ed=a.grab_current()
            assert isinstance(ed,rf.Editor)
            ed.update()
            print(ed.view.winfo_geometry(),ed.view.winfo_ismapped(),ed.original.size)
            ed.original.save(ROOT/"original.png")
            assert not received and not ed.pending
            for kind in ("圈選","箭頭"):
                ed.tool.set(kind)
                ed.view.event_generate("<Button-1>",x=230,y=180)
                ed.view.event_generate("<ButtonRelease-1>",x=410,y=350)
            assert len(ed.marks)==2
            marks=ed.marks[:]
            ed.undo()
            assert len(ed.marks)==1
            ed.clear()
            assert not ed.marks
            ed.marks=marks
            ed.paint()
            ed.note.insert(0,"這裡歪了")
            assert not received
            ed.send.invoke()
            assert not ed.pending and len(received)==1,ed.msg.get()
            data=received[0]
            assert data['note']=="這裡歪了" and data['selection']=="第 1 件 · 填針"
            assert data['version']==studio.production.VERSION
            im=Image.open(io.BytesIO(base64.b64decode(data['png'])))
            assert im.size==ed.original.size and im.tobytes()!=ed.original.tobytes()
            assert im.tobytes()==rf.draw_marks(ed.original,marks).tobytes()
            im.save(ROOT/'sent.png')
        except Exception as exc:
            errors.append(exc)
        finally:
            for child in a.winfo_children():
                if isinstance(child,rf.Editor):
                    child.destroy()
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        check_exit(a)
        a.after(1200,exercise)
        a.buttons['標註'].invoke()
        if errors:
            raise errors[0]
        assert len(received)==1,a.status['text']
        assert (a.doc,a.index,a.history,a.saved)==state
        print("PASS drawing, user, text, pixels, selection",ROOT)
        a.geometry("%dx%d"%a.minsize())
        a.update()
        small=rf.capture(a)
        assert small.size==a.minsize()
        small.thumbnail((660,480))
        small.save(ROOT/"min.png")
        # Closed local port, then retry against the mock.
        import socket
        port=rf.PORT
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            rf.PORT=sock.getsockname()[1]
            assert rf.PORT != 8765
            ed=rf.Editor(a,rf.capture(a),'未選物件')
            ed.note.insert(0,'離線重送')
            ed.send.invoke()
            assert len(ed.pending)==1 and '已存本機' in ed.msg.get()
            ed.destroy()
        rf.PORT=port
        ed=rf.Editor(a,rf.capture(a),'未選物件')
        assert len(received)==1 and len(ed.pending)==1
        import gc
        gc.collect()  # Tk 物件要在主執行緒回收，不能留給伺服器執行緒
        ed.retry.invoke()
        assert not ed.pending and received[1]['note']=='離線重送'
        ed.destroy()
        print("PASS manual retry")
        bad = rf.OUTBOX/"bad-first.json"
        bad.write_bytes(b"{")
        os.utime(bad,(1000000000,1000000000))
        good = rf.enqueue(small,"後一筆","未選物件")
        ed = rf.Editor(a,small,"未選物件")
        assert ed.pending==[bad,good] and len(received)==2
        ed.retry.invoke()
        assert ed.pending==[bad] and bad.read_bytes()==b"{"
        assert "bad-first" in ed.msg.get() and "第 1 筆" in ed.msg.get()
        assert len(received)==3 and received[-1]["note"]=="後一筆"
        ed.destroy()
        print("PASS corrupt first file retained, identified, next delivered")
        from review_start import prepare
        old = Path.cwd()
        source = (old/"workstreams/05-windows/qa/QA/ridge.json")
        with patch.dict(os.environ), patch.object(tempfile,"tempdir"):
            try:
                root = ROOT.resolve()/"review"
                a.review_dir = prepare(root)
                assert Path(a.review_dir)==Path.cwd()==root/"private/projects"
                assert Path(tempfile.gettempdir())==root/"private/temp"
                a.saved = a.doc
                with patch("studio.filedialog.askopenfilename",return_value=str(source)):
                    a.open()
                assert a.path is None and a.doc["objects"]
                assert not a.write(root/"forbidden.json")
                assert not (root/"forbidden.json").exists()
                with patch("studio.filedialog.asksaveasfilename",return_value=str(a.review_dir/"copy.json")):
                    assert a.save()
                assert a.path==a.review_dir/"copy.json" and a.path.exists()
                print("PASS review folders, save isolation")
            finally:
                os.chdir(old)
    finally:
        server.shutdown()
        server.server_close()
        a.destroy()


if __name__=='__main__':
    run()


