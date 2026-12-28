import json,csv,hashlib
from pathlib import Path
a,b=[json.loads(Path(n+'.json').read_text(encoding='utf8')) for n in ['base','sense']]
assert a['sha256']==b['sha256']==hashlib.sha256(Path('decoded.wav').read_bytes()).hexdigest()
assert len(b['tokens'])==len(b['timestamps']) and b['timestamps']==sorted(b['timestamps']) and 0<=min(b['timestamps'])<=max(b['timestamps'])<=8
assert all(0<=s['start']<s['end']<=8 for s in a['segments'])
with open('score.csv','w',encoding='utf-8-sig') as f:
 w=csv.writer(f)
 w.writerow(['詞','base','SenseVoice'])
 for term in ['刺绣','布料','针脚','密度','颜色','线条']:
    w.writerow([term]+[int(term in ''.join(d['text'].split()).translate(str.maketrans('繡針腳顏線條','绣针脚颜线条'))) for d in (a,b)])
assert '0.42' not in a['text']+b['text']+Path('reference.txt').read_text(encoding='utf8')
assert Path('ocr.txt').read_text().strip()=='0.42 mm'
