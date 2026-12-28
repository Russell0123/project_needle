import csv
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def run(manifest, out):
    subprocess.run([sys.executable, 'sources.py', manifest, out], check=True)
    with (out/'coverage.csv').open(encoding='utf-8-sig') as fp:
        return list(csv.DictReader(fp))


with TemporaryDirectory() as tmp:
    root = Path(tmp)
    out = root/'mixed'
    rows = run('samples/sources.json',out)
    first, second = [(out/f'{i:03}-cues.json').read_bytes() for i in (1,2)]
    assert first == second and json.loads(first)[0]['text'] == '顯示儲存對話框'
    assert json.loads(rows[0]['subtitle_intervals_ms']) == [[1300,1550],[2500,3125]]
    print('PASS SRT = VTT, exact ms and UTF-8')
    assert rows[0]['video'] == '[0, 4.0]' and rows[0]['audio'] == '[0.0, 4.0]'
    assert (out/'003-guide.txt').read_bytes() == Path('samples/guide.txt').read_bytes()
    assert rows[3]['issues'] and rows[3]['inputs'] == '無'
    assert rows == run('samples/sources.json',out)
    print('PASS combined media, text, link and restart')
    (root/'bad.srt').write_text('1\n00:00:02,000 --> 00:00:01,000\nbad')
    manifest = root/'bad.json'
    manifest.write_text(json.dumps([dict(id=1,subtitle='bad.srt'),dict(id=2,guide='missing.txt')]))
    bad = run(manifest, root/'bad')
    assert 'invalid cue order' in bad[0]['issues'] and 'missing.txt' in bad[1]['issues']
    print('PASS reversed timestamps and missing guide')
    catalog = run('knowledge/catalog.json',root/'catalog')
    assert len(catalog)==54 and sum(int(r['catalog_seconds']) for r in catalog[:50])==14164
    assert all(r['review']=='未核看' and r['cues']=='0' for r in catalog)
    assert (root/'catalog/EMB-reference-index.md').is_file()
    assert 't=2315s' in (root/'catalog/052-card.md').read_text(encoding='utf8')
    print('PASS 54 sources, 14164 s catalog, chapter card and EMB link')
