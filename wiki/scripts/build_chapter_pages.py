#!/usr/bin/env python3
"""BRH36: build chapter pages from the 103 ABC corpus files + chapter_map.json.

Adapted from $MEMEX_ROOT/wiki/scripts/build_chapter_pages.py for this wiki:
- Input: data/chapter_map.json (volume scheme), corpus/raw/*.abc
- Output: docs/wiki/pages/<bucket>/<zh-slug>.md, type: chapter
- Also copies ABC files to docs/wiki/data/abc/ for machine download.
"""
import json, os, shutil, sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(os.environ.get('MEMEX_ROOT', str(Path.home() / 'memex'))) / 'wiki/scripts'))
from page_bucket import page_bucket  # noqa: E402

PAGES = ROOT / 'docs/wiki/pages'
MAP = ROOT / 'data/chapter_map.json'
RAW = ROOT / 'corpus/raw'
ABC_OUT = ROOT / 'docs/wiki/data/abc'


def abc_field(lines, key):
    for l in lines:
        if l.startswith(key + ':'):
            return l.split(':', 1)[1].strip()
    return ''


def slugify(title):
    return title.replace('/', '·').strip()


def license_of(source):
    s = source.lower()
    if 'cc by-sa' in s:
        return 'CC BY-SA 3.0/4.0（Mutopia 编码，署名—相同方式共享；乐谱本身公有领域）'
    if 'cc by 4' in s:
        return 'CC BY 4.0（Mutopia 编码，署名；乐谱本身公有领域）'
    return '公有领域（Public Domain）'


def main():
    data = json.loads(MAP.read_text(encoding='utf-8'))
    entries = data['entries']
    written = 0
    seen = set()
    for key, e in sorted(entries.items(), key=lambda kv: kv[1]['order']):
        if e.get('disposition') != 'page':
            continue
        src = ROOT / e['source']['file']
        abc = src.read_text(encoding='utf-8')
        lines = abc.splitlines()
        title_en = abc_field(lines, 'T') or e.get('title_en', '')
        composer = abc_field(lines, 'C')
        source = abc_field(lines, 'S')
        transcriber = abc_field(lines, 'Z')
        key_sig = abc_field(lines, 'K')
        meter = abc_field(lines, 'M')
        rhy = abc_field(lines, 'R')
        slug = slugify(e['title'])
        if slug in seen:
            slug = f"{slug}（{Path(src).stem}）"
        seen.add(slug)
        page_id = slug
        fm = {
            'id': page_id,
            'type': 'chapter',
            'label': e['title'],
            'aliases': [title_en] if title_en and title_en != e['title'] else [],
            'tags': ['chapter', 'work', 'abc'],
            'description': f"{e['title']}（{title_en}）— {composer or '传统曲调'}；ABC 谱与版本信息",
            'chapter': int(e['chapter']),
            'vol_seq': int(e['vol_seq']),
            'vol_id': str(e['vol_id']),
            'vol_title': e['vol_title'],
            'order': int(e['order']),
            'work_id': src.stem,
            'en_name': title_en,
            'composer': composer,
            'opus': '',
            'key': key_sig,
            'meter': meter,
            'rhythm': rhy,
            'source': source,
            'transcriber': transcriber,
            'license': license_of(source),
            'format': 'ABC',
            'abc': f"data/abc/{src.name}",
        }
        body = [f"# {e['title']}", '']
        body += [f"英文名：{title_en or '—'}；作曲家：{composer or '—'}；调性：{key_sig or '—'}；拍号：{meter or '—'}。", '']
        if rhy:
            body += [f"曲式类别：{rhy}。", '']
        body += ["## 版本与来源", '']
        body += [f"- 来源版本：{source or '见来源笔记（corpus/raw/notes/）'}"]
        if transcriber:
            body += [f"- 记谱整理：{transcriber}"]
        body += [f"- 许可证：{fm['license']}", '- 原始 ABC 文件：`' + e['source']['file'] + '`', '']
        body += ["## 乐谱（ABC）", '', '```abc', abc.rstrip(), '```', '']
        body += ["## 版权说明", '', '本曲作曲家与编曲者去世已满 70 年，底本出版于 1931 年以前，属公有领域；转录稿据公有领域底本整理。若来源标注 Creative Commons，则编码部分按该许可署名共享。', '']
        text = '---\n' + yaml.safe_dump(fm, allow_unicode=True, default_flow_style=False, sort_keys=False) + '---\n\n' + '\n'.join(body)
        bucket = page_bucket(page_id)
        out = PAGES / bucket / f'{page_id}.md'
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding='utf-8')
        e['page_id'] = page_id
        e['pn_prefix'] = f"{e['vol_id']}-{e['chapter']}"
        written += 1
        ABC_OUT.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, ABC_OUT / src.name)
    MAP.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'wrote {written} chapter pages; copied ABC to {ABC_OUT.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
