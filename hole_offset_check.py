"""Measure actual stitches only. Run --gui and --cli via quiet.py."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
from unittest.mock import patch
from uuid import uuid4
from xml.etree import ElementTree as ET

from dst_audit import records
from hole_corners_check import main_cases, metrics
from ink.export import export
from studio_core import execute, find_cli, svg
from studio_geometry import sharp_hole, hole_spacing_tip

KEY = "around_holes"
CASES = {name: doc for name, doc, _ in main_cases()}


def check():
    digest = hashlib.sha256()
    count = 0
    for path in subprocess.check_output(["git","ls-tree","-r","--name-only","0a5906e"]).decode().splitlines():
        if not path.endswith(".json"):
            continue
        doc = json.loads(Path(path).read_text("utf-8-sig"))
        if isinstance(doc,dict) and doc.get("version")==2 and "objects" in doc:
            digest.update(svg(doc))
            count += 1
    assert count == 37 and digest.hexdigest() == "169731e3889cce56c038d30b6bf688d7a7693dc7bfd90fca80ad3d4ab987ae22"
    for name,doc in CASES.items():
        assert sharp_hole(doc["objects"][0]["hole"]) == (not name.startswith("circle")),name
        old = svg(doc)
        assert b"underpath" not in old
        on = execute(doc,"set",params={KEY:True})
        for key in ("underpath","underlay_underpath"):
            assert f'inkstitch:{key}="false"'.encode() in svg(on)
        off = execute(on,"set",params={KEY:False})
        assert KEY not in off["objects"][0]["params"] and svg(off)==old
        assert KEY not in execute(on,"delete_hole",hole=1)["objects"][0]["params"]
    print("PASS 37 legacy SVG, 30 classifications, both attributes, off and delete")


def measure(cli):
    dest = Path("output")/("native-"+uuid4().hex) if cli else Path("output/corners581")
    if cli:
        dest.mkdir(parents=True)
        engine = find_cli()
    print(dest)
    for name,doc in CASES.items():
        if not name.startswith("diamond"):
            continue
        data = svg(execute(doc,"set",params={KEY:True}))
        if cli:
            src = dest/(name+".svg")
            src.write_bytes(data)
            folder = dest/name
            export(src,folder,engine)
        else:
            folder = dest/(name+"-0-1")
            # The earlier sweep explicitly set the default underlay inset.
            previous = ET.fromstring((folder/"design.svg").read_bytes())[-1]
            assert previous.attrib.pop("{http://inkstitch.org/namespace}fill_underlay_inset_mm")=="0.0"
            assert previous.attrib == ET.fromstring(data)[-1].attrib
        raw = (folder/"design.dst").read_bytes()
        depth,tip,stack,hits = metrics(doc,raw)
        longest = max(math.dist(a,b)/10 for _,k,a,b in records(raw) if k=="stitch")
        print(name,"depth",depth,"hits",len(hits),"tip",tip,"stack",stack,"max",round(longest,4))
        assert depth + .005 <= .2,name


def gui():
    from layout_check import scaled_app
    from hole_tool_check import start, box, now
    root = (Path("output")/uuid4().hex).absolute()
    root.mkdir(parents=True)
    try:
        with patch.dict(os.environ,APPDATA=str(root)), patch("studio.tempfile.TemporaryDirectory") as tmp:
            tmp.return_value.name = str(root)
            app = scaled_app(144)
        try:
            start(app)
            assert KEY not in app.toggles
            before = app.doc
            def add(points):
                app.buttons["畫孔洞"].invoke()
                app.draft = points
                app.finish()
                app.update()
            add(box(8,8))
            assert "連接線繞開洞" in app.status["text"]
            assert app.toggles[KEY]["text"]=="連接線繞開洞" and app.vars[KEY].get()
            assert app.doc["objects"][0]["params"][KEY]
            app.undo()
            assert app.doc == before and not now(app) and KEY not in app.toggles
            add(CASES["circle-10-0"]["objects"][0]["hole"])
            assert not app.vars[KEY].get()
            start(app,[box(8,8)])
            assert not app.vars[KEY].get()
            add(box(15,8))
            hint = hole_spacing_tip(app.doc["objects"][0])
            assert hint and any(w.cget("text")==hint for row in app.panel.winfo_children()
                                for w in row.winfo_children() if w.winfo_class()=="Label")
            for enabled in (True,False):
                if not enabled:
                    app.toggles[KEY].invoke()
                    app.update()
                path = root/"test.json"
                assert app.write(path)
                saved = json.loads(path.read_bytes())
                assert (KEY in saved["objects"][0]["params"]) == enabled
                app.update_doc(before,0)
                app.saved = before
                with patch("studio.filedialog.askopenfilename",return_value=str(path)):
                    app.open()
                assert app.doc==saved and app.vars[KEY].get()==enabled
            print("PASS GUI auto, undo, circle, gap, reopen on/off")
        finally:
            app.pool.shutdown()
            app.destroy()
    finally:
        shutil.rmtree(root)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--gui",action="store_true")
    parser.add_argument("--cli",action="store_true")
    parser.add_argument("--replay",action="store_true")
    args = parser.parse_args()
    check()
    if args.gui:
        gui()
    if args.cli or args.replay:
        measure(args.cli)
