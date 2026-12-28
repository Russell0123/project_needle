"""Local-only NeedleLearn 0.1.0. All timeline units are seconds."""
import argparse, csv, hashlib, json, shutil, sqlite3, subprocess, wave
from pathlib import Path
import numpy as np
from PIL import Image

def save(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8')

def probe(path):
    data=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams',
        '-show_format','-of','json',str(path)],stderr=subprocess.PIPE))
    return {'types':[x['codec_type'] for x in data['streams']],
            'duration':data['format'].get('duration'),
            'starts':[x.get('start_time') for x in data['streams']]}

def decode(path,folder,events):
    # Fixed-rate analysis grid. Retain periodic frames and both sides of local changes.
    cmd=['ffmpeg','-v','error','-i',str(path),'-an','-vf','fps=10,scale=640:360',
         '-pix_fmt','rgb24','-f','rawvideo','-']
    prev=None
    n=0
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        while raw:=proc.stdout.read(640*360*3):
            pixels=np.frombuffer(raw,np.uint8).reshape(360,640,3)
            gray=pixels[:,:,1].astype(np.int16)
            if prev is not None:
                mask=np.abs(gray-old)>36
                if mask.reshape(18,20,32,20).sum((1,3)).max()>=12:
                    retain(folder,events,(n-1)/10,prev,'before')
                    retain(folder,events,n/10,pixels,'change')
            if n%20==0:
                retain(folder,events,n/10,pixels,'periodic')
            prev,old=pixels,gray
            n+=1
    if proc.returncode or not n:
        raise ValueError('video decode failed')
    return n/10

def retain(folder,events,t,pixels,reason):
    if t in events:
        events[t]['why'].append(reason)
        return
    name=f'frames/{t:010.3f}.png'
    Image.fromarray(pixels).save(folder/name)
    events[t]=dict(t=t,frame=name,why=[reason])

def process(row,base,d):
    events={}
    warnings=[]
    meta=dict(row)
    audio=video=None
    offset=float(row.get('offset',0))
    v=base/row['video'] if row.get('video') else None
    a=base/row['audio'] if row.get('audio') else v
    if v:
        try:
            meta['video_probe']=probe(v)
            if 'video' in meta['video_probe']['types']:
                video=decode(v,d,events)
        except (ValueError,OSError,subprocess.SubprocessError) as e:
            warnings.append('video '+str(e))
    for t,file in row.get('shots',{}).items():
        try:
            with Image.open(base/file) as im:
                retain(d,events,float(t),np.asarray(im.convert('RGB')),'provided')
        except OSError as e:
            warnings.append(str(e))
    if a:
        try:
            meta['audio_probe']=probe(a)
            if 'audio' in meta['audio_probe']['types']:
                subprocess.run(['ffmpeg','-v','error','-y','-i',str(a),'-vn','-ac','1','-ar','16000',str(d/'audio.wav')],check=True)
                with wave.open(str(d/'audio.wav')) as w:
                    audio=w.getnframes()/16000
        except (OSError,subprocess.SubprocessError,wave.Error) as e:
            warnings.append('audio '+str(e))
    if not audio:warnings.append('missing audio')
    if not video:warnings.append('sparse stills only' if events else 'missing video')
    if abs(offset)>.2 or (audio and video and abs(audio+offset-video)>.2):
        warnings.append('check sync')
    timeline=[events[t] for t in sorted(events)]
    for event in timeline:
        event['audio_t']=round(event['t']-offset,4)
    save(d/'metadata.json',meta)
    save(d/'timeline.json',timeline)
    for name,model in [('transcript','faster-whisper'),('ocr','PaddleOCR')]:
        save(d/(name+'.json'),dict(status='skipped',reason=model+' backend unavailable',segments=[]))
    (d/'transcript.srt').touch()
    report=dict(id=row['id'],duration=max(video or 0,audio+offset if audio else 0,max(events,default=0)),
        audio=[offset,round(offset+audio,4)] if audio else [],video=[0,video] if video else [],
        gaps=warnings,review='unreviewed',path=d.name,asr='skipped',ocr='skipped')
    lines=[f"# 第 {row['id']:03} 集｜待校對",'', '來源 '+str(row.get('source') or row.get('video') or row.get('audio') or '缺件'),
        '',f"音訊 {report['audio']} 秒 ／ 影片 {report['video']} 秒。{'、'.join(warnings)}",
        '','語音與 OCR skipped。以下為待填證據，未驗證教學內容。','',
        '|時間及畫面|選取原因|老師原話|畫面觀察|推論|程式驗證|實繡驗證|','|---|---|---|---|---|---|---|']
    for e in timeline:
        lines.append(f"|[{e['t']:.3f} 秒]({e['frame']})|{','.join(e['why'])}||||||")
    lines+=['','## 知識卡','操作目的、物件、順序、針法、密度與單位、底針、補償、布料、例外、錯誤與修正、規則、舊版與新版差異均待核對。']
    (d/'lesson.md').write_text('\n'.join(lines),encoding='utf8')
    return report

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('input',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--stop-after',type=int)
    parser.add_argument('--expected',type=int)
    args=parser.parse_args()
    src,out=args.input.resolve(),args.out
    if src.is_dir():
        base=src
        rows=[dict(id=int(p.stem[3:]),video=p.name,source='http://127.0.0.1:8765/?p='+p.stem[3:]) for p in sorted(src.glob('PN-*.webm'))]
    else:
        base=src.parent
        rows=json.loads(src.read_text(encoding='utf8'))
    ids={r['id'] for r in rows}
    if len(ids)!=len(rows) or any(type(i)!=int or i<=0 for i in ids):parser.error('invalid IDs')
    rows.extend(dict(id=i) for i in range(1,(args.expected or 0)+1) if i not in ids)
    if not rows:parser.error('no episodes')
    out.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(out/'index.sqlite')
    db.execute('create table if not exists frames(episode int,t real,path text,primary key(episode,t))')
    db.execute('delete from frames')
    with (out/'coverage.csv').open('w',encoding='utf8',newline='') as fp:
        count=0
        for row in sorted(rows,key=lambda r:r['id']):
            d=out/f"{row['id']:03}"
            key=hashlib.sha256(json.dumps(row,sort_keys=True).encode())
            for f in [row.get('video'),row.get('audio'),*row.get('shots',{}).values()]:
                if f and (base/f).is_file():
                    with (base/f).open('rb') as stream:key.update(hashlib.file_digest(stream,'sha256').digest())
            mark=d/'processing_report.json'
            if mark.exists():
                report=json.loads(mark.read_text())
                if report['fingerprint']!=key.hexdigest():parser.error('input changed, choose new output')
                print(d,'resume')
            else:
                if d.exists():parser.error('incomplete folder, choose new output')
                import tempfile
                with tempfile.TemporaryDirectory(dir=out) as tmp:
                    work=Path(tmp)/d.name
                    (work/'frames').mkdir(parents=True)
                    report=process(row,base,work)
                    report['fingerprint']=key.hexdigest()
                    save(work/mark.name,report)
                    work.rename(d)
                print(d,report['gaps'])
                count+=1
            if not fp.tell():
                writer=csv.DictWriter(fp,fieldnames=report)
                writer.writeheader()
            writer.writerow(report)
            for e in json.loads((d/'timeline.json').read_text()):
                db.execute('insert into frames values(?,?,?)',(row['id'],e['t'],d.name+'/'+e['frame']))
            db.commit()
            if args.stop_after and count>=args.stop_after:break
    db.close()

if __name__=='__main__':main()
