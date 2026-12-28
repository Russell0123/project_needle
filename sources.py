"""Offline catalog builder. Source URLs are metadata only."""
import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def millis(value):
    match = re.fullmatch(r'(?:(\d{2,}):)?([0-5]\d):([0-5]\d)[.,](\d{3})', value)
    if not match:
        raise ValueError('invalid timestamp ' + value)
    h, m, s, ms = map(int, match.groups('0'))
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def cues(file):
    content = file.read_text(encoding='utf-8-sig').strip()
    blocks = re.split(r'\n[ \t]*\n+', content)
    if file.suffix.lower() == '.vtt':
        if not re.match(r'^WEBVTT(?:[ \t]|$)', blocks.pop(0).split('\n')[0]):
            raise ValueError('missing WEBVTT header')
    elif file.suffix.lower() != '.srt':
        raise ValueError('expected SRT or VTT')
    result = []
    for block in blocks:
        lines = block.splitlines()
        if lines[0].split()[0] in ('NOTE', 'STYLE', 'REGION'):
            continue
        if '-->' not in lines[0]:
            lines.pop(0)
        match = re.fullmatch(r'(\S+)\s+-->\s+(\S+)(?:\s+.*)?', lines[0] if lines else '')
        if not match or len(lines) < 2:
            raise ValueError('invalid cue')
        start, end = map(millis, match.groups())
        if end <= start or (result and start < result[-1]['start_ms']):
            raise ValueError('invalid cue order')
        result.append(dict(start_ms=start, end_ms=end, text='\n'.join(lines[1:])))
    if not result:
        raise ValueError('empty subtitles')
    return result


def build(src, out):
    rows = json.loads(src.read_text(encoding='utf-8-sig'))
    ids = [r['id'] for r in rows]
    if not ids or any(type(i) != int or i < 1 for i in ids) or len(set(ids)) != len(ids):
        raise ValueError('expected unique positive IDs')
    out.mkdir(parents=True, exist_ok=True)
    coverage = []
    md = ['# 來源索引', '', '目錄秒數不計入已看時間。所有項目均待人工校對。', '',
          '|ID|來源|存取|已匯入|缺件或錯誤|', '|---|---|---|---|---|']
    reference = Path(__file__).parent / 'docs' / 'EMB-reference-index.md'
    if reference.exists():
        shutil.copyfile(reference, out / reference.name)
        md[2] += ' [EMB 參考索引](EMB-reference-index.md)'
    for r in rows:
        i = r['id']
        name = f'{i:03}'
        title = r.get('title', name)
        url = r.get('source', '')
        access = r.get('access', '僅連結' if url else '本機')
        imported, gaps, segments = [], [], []
        media = {}
        for field in ('subtitle', 'guide', 'card'):
            if not r.get(field):
                continue
            try:
                path = src.parent / r[field]
                if field == 'subtitle':
                    segments = cues(path)
                    text = json.dumps(segments, ensure_ascii=False, indent=2)
                    dest = name + '-cues.json'
                else:
                    text = path.read_text(encoding='utf-8-sig')
                    if not text.strip():
                        raise ValueError('empty text')
                    dest = name + '-' + field + ('.md' if field == 'card' else '.txt')
                (out / dest).write_text(text, encoding='utf8')
                imported.append(f'[{field}]({dest})')
            except (ValueError, OSError) as exc:
                gaps.append(f'{field} {exc}')
        if any(r.get(k) for k in ('video', 'audio', 'shots')):
            item = dict(r)
            for k in ('video', 'audio'):
                if item.get(k):
                    item[k] = str((src.parent / item[k]).resolve())
            if item.get('shots'):
                item['shots'] = {t:str((src.parent / p).resolve()) for t,p in item['shots'].items()}
            manifest = out / (name + '-media.json')
            manifest.write_text(json.dumps([item]), encoding='utf8')
            folder = out / (name + '-media')
            subprocess.run([sys.executable, str(Path(__file__).with_name('needlelearn.py')),
                            manifest, folder], check=True)
            media = json.loads((folder / name / 'processing_report.json').read_text(encoding='utf8'))
            gaps.extend(media['gaps'])
            imported.append(f'[音畫報告]({folder.name}/{name}/lesson.md)')
        if not (segments or media.get('audio') or media.get('video') or
                any(x.startswith('[guide]') for x in imported)):
            gaps.append('無完整教材輸入')
        summary = ' '.join(imported) or '無'
        err = '、'.join(gaps)
        link = f'[{title}]({url})' if url else title
        md.append(f'|{name}|{link}|{access}|{summary}|{err}|')
        coverage.append(dict(id=i, title=title, source=url, access=access,
            catalog_seconds=r.get('seconds',''), audio=media.get('audio',[]),
            video=media.get('video',[]), cues=len(segments),
            subtitle_intervals_ms=[[c['start_ms'],c['end_ms']] for c in segments],
            inputs=summary, issues=err, review='未核看'))
    with (out/'coverage.csv').open('w', newline='', encoding='utf-8-sig') as fp:
        writer = csv.DictWriter(fp, fieldnames=coverage[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(coverage)
    (out/'index.md').write_text('\n'.join(md)+'\n', encoding='utf8')
    print(len(rows), 'sources,', sum(x['cues'] for x in coverage), 'cues')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('manifest', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    build(args.manifest, args.output)
