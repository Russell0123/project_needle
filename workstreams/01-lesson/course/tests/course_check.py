import csv, json, shutil, subprocess, sys, tempfile
from pathlib import Path

catalog=json.loads(Path('knowledge/catalog.json').read_text(encoding='utf8'))
with open('knowledge/index/coverage.csv',encoding='utf-8-sig') as f:
    coverage=list(csv.DictReader(f))
assert len(catalog)==len(coverage)==54
for i,(r,c) in enumerate(zip(catalog,coverage),1):
    assert r['id']==int(c['id'])==i and r['source']==c['source']
    if i<=50:assert r['source']==f'https://www.bilibili.com/video/BV1LU4y1q74d/?p={i}'
assert sum(r['seconds'] for r in catalog[:50])==14164
cards=Path('knowledge/Project-Needle-Patch-Cards-zh-TW.md').read_text(encoding='utf8').split('\n## ')[1:]
assert len(cards)==7 and all('https://' in c and '限制' in c for c in cards)
print('PASS 54 JSON/CSV sources, 50 episode links, 14164 s, 7 linked cards')

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    out=root/'out'
    def run(folder,series='demo'):
        subprocess.run([sys.executable,'course.py',folder,out,'--series',series],check=True)
        with (out/'coverage.csv').open(encoding='utf-8-sig') as fp:
            return list(csv.DictReader(fp))
    rows=run('demo')
    for i,r in enumerate(rows):
        d=out/r['path']
        assert r['ms']=='4000' and r['codec']=='opus'
        assert '畫面待核' in (d/'lesson.md').read_text(encoding='utf8')
        assert ['01,400','01,500'][i] in (d/'transcript.srt').read_text(encoding='utf8')
        assert '非語音辨識' in r['transcript']
    print('PASS two audio-only files, synthetic timestamps and visual review flags')
    a,b=sorted(Path('demo').glob('*.webm'))
    folder=root/'batch'
    folder.mkdir()
    shutil.copy(b,folder/b.name)
    shutil.copy(b,folder/'Needle-Audio-2 (1).webm')
    (folder/'Needle-Audio-3.webm.crdownload').touch()
    rows=run(folder)
    assert rows[0]['status']=='缺集' and rows[1]['duplicates']=='1' and rows[1]['transcript'].startswith('skipped')
    assert 'crdownload' in (out/'rejected.json').read_text()
    mark=out/rows[1]['path']/'report.json'
    t=mark.stat().st_mtime_ns
    assert run(folder)==rows and mark.stat().st_mtime_ns==t
    print('PASS missing, duplicate, unfinished, no ASR and cached restart')
    (folder/a.name).write_bytes(a.read_bytes()[:len(a.read_bytes())//2])
    r=run(folder)[0]
    assert '截斷' in r['status'] or '錯誤' in r['status']
    print('PASS half-file rejected')
    conflict=root/'conflict'
    conflict.mkdir()
    shutil.copy(b,conflict/a.name)
    shutil.copy(b,conflict/b.name)
    assert all('跨集' in r['status'] for r in run(conflict))
    shutil.copy(a,conflict/'Needle-Audio-1 (1).webm')
    assert '多版本' in run(conflict)[0]['status']
    print('PASS cross-episode collision and conflicting versions')
    gap=root/'gap'
    gap.mkdir()
    subprocess.run(['ffmpeg','-v','error','-i',a,'-af',"aselect='not(between(t,1,1.6))'",'-c:a','libopus',gap/a.name],check=True)
    assert '不連續' in run(gap)[0]['status']
    print('PASS internal packet discontinuity')
