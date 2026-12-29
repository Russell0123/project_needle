"""Exercise a disposable copy of the patched handler on a random loopback port."""
import http.client, io, json, os, shutil, subprocess, sys, uuid
from pathlib import Path
from threading import Thread
from http.server import ThreadingHTTPServer
from PIL import Image
import review_feedback as rf

base = Path("output/anno-test") / uuid.uuid4().hex
base.mkdir(parents=True)
for name in ("room.py","room.html",".gitignore","needle.py"):
    shutil.copyfile(Path("../../control")/name, base/name)
if "/api/annotation" not in (base/"room.py").read_text(encoding="utf8"):
    subprocess.run(["git","apply","--no-index","--directory="+base.as_posix(),
                    "annotate/console.patch"],check=True)
os.environ["ROOM_DIR"] = str((base/"room").resolve())
sys.path.insert(0,str(base.resolve()))
import room
assert not room.LIVE and room.DATA.parent == base.resolve()
room.DATA.mkdir(exist_ok=True)
room.tokens.update(local="user",guest="guest")
rf.OUTBOX = base/"queue"
with ThreadingHTTPServer(("127.0.0.1",0),room.Handler) as server:
    rf.PORT = room.PORT = server.server_port
    assert rf.PORT != 8765
    Thread(target=server.serve_forever,daemon=True).start()
    p=rf.enqueue(Image.new("RGB",(50,60),"red"),"重送測試","第 3 件 · 平針")
    raw=p.read_bytes()
    assert rf.deliver(p)==1
    p.write_bytes(raw)
    assert rf.deliver(p)==1
    m,=room.messages
    assert m["from"]=="user" and m["to"]==[room.BOSS]
    assert "第 3 件 · 平針" in m["text"] and "重送測試" in m["text"]
    def request(method,path,token="local",body=None):
        c=http.client.HTTPConnection("127.0.0.1",rf.PORT,timeout=3)
        c.request(method,path,body,{"X-Room-Token":token,"Content-Type":"application/json"})
        r=c.getresponse()
        data=r.read()
        c.close()
        return r.status,data
    url="/api/images/"+m["image"]
    status,data=request("GET",url)
    assert status==200 and Image.open(io.BytesIO(data)).getpixel((0,0))==(255,0,0)
    assert request("GET",url,"guest")[0]==403
    assert request("POST","/api/annotation","guest",raw)[0]==403
    assert request("POST","/api/annotation",body=json.dumps(dict(json.loads(raw),png="Zm9v")))[0]==400
    assert len(room.messages)==1
    assert "room/images/" in (base/".gitignore").read_text("utf8")
    server.shutdown()
print("PASS user, target, image, retry dedup, guest, invalid PNG")
