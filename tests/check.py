import json, subprocess, sys, wave, tempfile, sqlite3
from pathlib import Path
from PIL import Image
import numpy as np

def run(src,d,*opts):
    subprocess.run([sys.executable,'needlelearn.py',src,d,*opts],check=True)

def read(d,name):
    return json.loads((d/(name+'.json')).read_text())

def verify(d):
    events=read(d,'timeline')
    ts=[e['t'] for e in events]
    assert ts==sorted(set(ts))
    pics={e['t']:np.array(Image.open(d/e['frame']).convert('RGB'),dtype=float) for e in events}
    dialog=min(t for t,p in pics.items() if p[120,220,0]>170)
    change=min(t for t,p in pics.items() if np.sum(abs(p[245:290,70:110,1]-pics[0][245:290,70:110,1])>80)>30)
    with wave.open(str(d/'audio.wav')) as w:
        cue=np.argmax(abs(np.frombuffer(w.readframes(w.getnframes()),'<i2'))>3000)/16000
    print(d,'cue',cue,'dialog',dialog,'field',change)
    assert abs(cue-1.3)<.25 and abs(cue-dialog)<.25 and abs(change-2.5)<.3
    assert read(d,'ocr')['status']==read(d,'transcript')['status']=='skipped'

with tempfile.TemporaryDirectory() as temp:
    clean,resumed,browser=[Path(temp)/x for x in ('clean','resume','browser')]
    run(sys.argv[1],browser)
    for i in ['001','002']:verify(browser/i)
    print('PASS two recordings')
    src='samples/batch.json'
    run(src,clean)
    verify(clean/'001')
    assert read(clean/'002','timeline')[0]['audio_t']==-.35
    assert 'check sync' in read(clean/'002','processing_report')['gaps']
    assert len(read(clean/'003','timeline'))==3
    print('PASS three inputs + offset')
    assert 'missing audio' in read(clean/'004','processing_report')['gaps']
    assert 'ffprobe' in str(read(clean/'005','processing_report')['gaps'])
    assert read(clean/'006','processing_report')['gaps']==['missing audio','missing video']
    print('PASS missing track + malformed + absent')
    run(src,resumed,'--stop-after','1')
    assert not (resumed/'002').exists()
    run(src,resumed)
    def snapshot(d):
        return {p.relative_to(d):p.read_bytes() for p in d.rglob('*') if p.is_file() and p.suffix!='.sqlite'}
    assert snapshot(clean)==snapshot(resumed)
    def index(d):
        with sqlite3.connect(d/'index.sqlite') as db:
            return db.execute('select * from frames order by episode,t').fetchall()
    assert index(clean)==index(resumed)
    print('PASS restart exact files and unique SQL keys')
