"""Offline, read-only input adapter for Needle-Timed 0.3.1."""
import argparse, csv, hashlib, json, re, subprocess, tempfile, sys
from pathlib import Path
from sources import cues

ROOT = Path(__file__).resolve().parent
BV = 'BV1LU4y1q74d'
NAME = re.compile(r'Needle-Audio-([1-9]\d?)(?: \(\d+\))?\.webm', re.I)
model = None


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def stamp(ms):
    h, rest = divmod(ms,3600000)
    m, rest = divmod(rest,60000)
    s, sub = divmod(rest,1000)
    return f'{h:02}:{m:02}:{s:02},{sub:03}'


def audio(path):
    probe = subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type,codec_name',
        '-of','json',path],stderr=subprocess.PIPE)
    streams = json.loads(probe)['streams']
    if len(streams)!=1 or streams[0]['codec_type']!='audio':
        raise ValueError('預期單一音軌')
    # Measure decoded samples, since MediaRecorder may omit duration metadata.
    with tempfile.TemporaryFile() as errors:
        with subprocess.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-i',path,
                '-ac','1','-ar','16000','-f','s16le','-'],stdout=subprocess.PIPE,stderr=errors) as proc:
            size, sound = 0, False
            while data := proc.stdout.read(65536):
                size += len(data)
                if not sound:
                    sound = any(abs(x)>100 for x in memoryview(data).cast('h'))
        if proc.returncode or errors.tell() or not size:
            raise ValueError('解碼失敗或檔案截斷')
    # Inspect timestamps without buffering a full episode in memory.
    gaps = []
    end = None
    with subprocess.Popen(['ffprobe','-v','error','-select_streams','a:0','-show_entries',
            'packet=pts_time,duration_time','-of','csv=p=0',path],stdout=subprocess.PIPE,text=True) as packets:
        for line in packets.stdout:
            fields=line.strip().split(',')
            if len(fields)<2 or 'N/A' in fields[:2]:
                continue
            start,length=map(float,fields[:2])
            if end is not None and abs(start-end)>.25:
                gaps.append(f'{end:.3f}→{start:.3f}')
            end=start+length
    if packets.returncode or end is None:
        raise ValueError('無法核對音訊時間軸')
    if gaps:
        raise ValueError('音訊時間不連續 '+' '.join(gaps[:10]))
    return streams[0]['codec_name'], round(size/32), sound


def transcribe(file, sub, args):
    global model
    if sub:
        return ('合成標記（非語音辨識）' if args.series=='demo' else '外部字幕（待校對）'), cues(sub)
    if not args.model:
        return 'skipped 未指定本機模型', []
    if model is None:
        from faster_whisper import WhisperModel
        model = WhisperModel(str(args.model.resolve()),device='cpu',compute_type='int8',local_files_only=True)
    segments,_ = model.transcribe(str(file),language='zh',beam_size=1)
    return '本機 ASR 草稿（待校對）', [dict(start_ms=round(s.start*1000),
        end_ms=round(s.end*1000),text=s.text.strip()) for s in segments]


def process(p, h, row, args):
    subs = [p.with_suffix(ext) for ext in ['.srt','.vtt'] if p.with_suffix(ext).is_file()]
    if len(subs)>1:
        raise ValueError('同時存在兩份字幕，請選定一份')
    sub = subs[0] if subs else None
    key = hashlib.sha256(str((h,row, digest(sub) if sub else '',str(args.model.resolve()) if args.model else '')).encode()).hexdigest()
    d = args.out / f"{row['id']:03}" / key
    if (d/'report.json').exists():
        print('resume',p.name)
        cached=json.loads((d/'report.json').read_text(encoding='utf8'))
        return {k:cached[k] for k in ('codec','ms','status','transcript','path')}
    codec, ms, sound = audio(p)
    issues = []
    if abs(ms-row['seconds']*1000)>1000:
        issues.append('疑似截斷或時長不符')
    if not sound:
        issues.append('疑似靜音')
    kind, segments = 'skipped 音訊待查', []
    if not issues:
        try:
            kind, segments = transcribe(p, sub, args)
            if any(not 0<=c['start_ms']<c['end_ms']<=ms+100 for c in segments):
                raise ValueError('時間碼超出錄音')
        except Exception as exc:
            print('skip', p.name, exc)
            # Retry failed backend/subtitle on the next run.
            return dict(codec=codec,ms=ms,status='待重試 '+str(exc),transcript='skipped')
    report = dict(codec=codec,ms=ms,status='、'.join(issues) or '音軌初檢通過，內容待核',
                  transcript=kind,path=d.relative_to(args.out).as_posix())
    note = [f"# {row['title']}｜未校對", '',row['source'],f'','錄音時間軸，畫面待核。'+kind,
        '',report['status'],'','|錄音時間|字幕或提示|畫面操作|','|---|---|---|']
    srt = []
    for i,c in enumerate(segments,1):
        span = stamp(c['start_ms'])+' --> '+stamp(c['end_ms'])
        srt.append(f"{i}\n{span}\n{c['text']}\n\n")
        text = c['text'].replace('|','／').replace('\n',' ')
        note.append(f'|{span}|{text}|待核|')
    if not segments:
        note.append(f'|00:00:00,000 → {stamp(ms)}|待轉錄|待核|')
    note.extend(['','## 待人工填寫','原話與時間碼＿＿　畫面位置與數值待核　操作目的＿＿',
                 '物件／針法／單位＿＿　布料與例外＿＿　推論＿＿　工具驗證＿＿　實繡＿＿'])
    d.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=d.parent) as tmp:
        stage = Path(tmp)/'stage'
        stage.mkdir()
        files = {'lesson.md':'\n'.join(note),'transcript.srt':''.join(srt),
                 'transcript.json':dict(origin=kind,segments=segments),
                 'report.json':dict(**report,source=row['source'],sha256=h)}
        for name,value in files.items():
            (stage/name).write_text(value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8')
        stage.rename(d)
    return report


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--series',choices=['demo',BV],required=True)
    parser.add_argument('--model',type=Path)
    args=parser.parse_args()
    if not args.folder.is_dir() or args.folder.resolve()==args.out.resolve():
        parser.error('請使用獨立輸入與輸出目錄')
    if args.model and not args.model.is_dir():
        parser.error('模型須為既有本機目錄')
    rows=json.loads((ROOT/'knowledge/catalog.json').read_text(encoding='utf8'))[:50]
    if args.series=='demo':
        rows=[dict(id=i,source=f'fixture:{i}',title=f'合成 {i}',seconds=4) for i in [1,2]]
    args.out.mkdir(parents=True,exist_ok=True)
    groups, owners, rejected = {}, {}, []
    for p in sorted(args.folder.iterdir()):
        if not p.is_file() or p.suffix.lower() not in ['.webm','.crdownload']:continue
        m=NAME.fullmatch(p.name)
        if not m or int(m[1])>len(rows):
            rejected.append(p.name)
            continue
        i=int(m[1])
        h=digest(p)
        owners.setdefault(h,set()).add(i)
        groups.setdefault(i,{}).setdefault(h,[]).append(p)
    result=[]
    for row in rows:
        group=groups.get(row['id'],{})
        item=dict(id=row['id'],source=row['source'],expected_s=row['seconds'],review='未核看',
                  origin='合成' if args.series=='demo' else '依使用者指定系列推定，待核',
                  files=' | '.join(p.name for paths in group.values() for p in paths),sha256=' '.join(group),
                  duplicates=sum(len(paths)-1 for paths in group.values()),codec='',ms='',status='缺集',transcript='skipped',path='')
        if len(group)>1:item['status']='同集多版本，待選'
        elif group:
            h,paths=next(iter(group.items()))
            if len(owners[h])>1:item['status']='跨集同檔，待核'
            else:
                p=min(paths,key=lambda f:(len(f.name),f.name))
                try:
                    item.update(process(p,h,row,args))
                except (ValueError,OSError,subprocess.SubprocessError) as e:
                    item['status']='音軌或輸入錯誤 '+str(e)
        result.append(item)
        print(item['id'],item['status'],item['transcript'],'duplicates',item['duplicates'])
    with (args.out/'coverage.tmp').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=result[0],lineterminator='\n')
        w.writeheader()
        w.writerows(result)
    (args.out/'coverage.tmp').replace(args.out/'coverage.csv')
    (args.out/'rejected.json').write_text(json.dumps(rejected,ensure_ascii=False),encoding='utf8')


if __name__=='__main__':main()
