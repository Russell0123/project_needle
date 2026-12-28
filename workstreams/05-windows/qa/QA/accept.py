from pathlib import Path
from unittest.mock import patch
import sys, json, subprocess, tempfile, re
q=Path(__file__).resolve().parent
root=q.parent
sys.path.insert(0,str(root))
from studio import Studio
from studio_dst_check import decode
import pyembroidery as pe
def check(folder):
    dst=folder/'design.dst'
    blocks=decode(dst)
    pts=[(x,y) for x,y,c in pe.read_dst(str(dst)).stitches if c==pe.STITCH]
    if len(blocks)!=3 or not all(blocks) or pts!=sum(blocks,[]): raise ValueError('DST points or blocks')
    colors=re.findall('#[0-9a-f]{6}',(folder/'threads.txt').read_text(encoding='utf8').lower())
    if colors[:3]!=['#cc425c','#137e79','#203957']: raise ValueError('thread order')
    print('PASS DST',len(pts),'penetrations',list(map(len,blocks)),colors[:3],flush=True)
if len(sys.argv)>1:
    check(Path(sys.argv[1]))
    sys.exit()
out=Path(tempfile.mkdtemp(prefix='ridge-',dir=q))
saved=out/'edited.json'
print(out,flush=True)
def opened(path):
    app=Studio()
    app.update()
    with patch('studio.filedialog.askopenfilename',return_value=str(path)):
        app.open()
    app.update()
    return app
a=opened(q/'ridge.json')
if a.doc['objects'][0]['color']!='#E68B32': raise ValueError('open')
a.vars['color'].set('#CC425C')
a.apply()
with patch('studio.filedialog.asksaveasfilename',return_value=str(saved)):
    a.save()
a.destroy()
b=opened(saved)
if b.doc['objects'][0]['color']!='#CC425C' or len(b.doc['objects'])!=3: raise ValueError('reopen')
b.destroy()
print('PASS Studio open edit save reopen',flush=True)
subprocess.run([sys.executable,'-B',str(root/'studio_core.py'),str(saved),str(out/'export')],cwd=root,check=True)
check(out/'export')
