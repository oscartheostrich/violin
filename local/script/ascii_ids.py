#!/usr/bin/env python3
"""Give every page an ASCII id (English URLs); old Chinese ids become redirects.

Decided by 鲍捷 2026-12-24: rename, keep the old ids as redirect pages.

  python3 local/script/ascii_ids.py plan OUTDIR   # writes OUTDIR/map.tsv, new/*.md, stub/*.md
Then apply with add_page.py (new) and edit_page.py --allow-shrink (stub); see
the loop in the shift log. Wikilinks in every page are rewritten to the new ids.
"""
import glob, json, os, re, sys
import yaml

COMPOSER = {
 '巴赫': 'bach', '贝多芬': 'beethoven', '勃拉姆斯': 'brahms', '柴可夫斯基': 'tchaikovsky', '德沃夏克': 'dvorak',
 '东特': 'dont', '费奥里洛': 'fiorillo', '弗兰克': 'franck', '古诺': 'gounod', '亨德尔': 'handel', '开塞': 'kayser',
 '克莱采尔': 'kreutzer', '科雷利': 'corelli', '罗德': 'rode', '马扎斯': 'mazas', '马斯涅': 'massenet',
 '门德尔松': 'mendelssohn', '莫扎特': 'mozart', '帕格尼尼': 'paganini', '帕赫贝尔': 'pachelbel', '萨拉萨蒂': 'sarasate',
 '圣桑': 'saint-saens', '舍夫契克': 'sevcik', '塔蒂尼': 'tartini', '维尼亚夫斯基': 'wieniawski', '维瓦尔第': 'vivaldi',
 '沃尔法特': 'wohlfahrt',
 '东特op37预备练习': 'dont-op37', '费奥里洛36首练习曲': 'fiorillo-op3', '开塞op20练习曲集': 'kayser-op20',
 '克莱采尔42首练习曲': 'kreutzer-42-etudes', '罗德24首随想曲': 'rode-op22', '马扎斯op36练习曲集': 'mazas-op36',
 '舍夫契克op1学校': 'sevcik-op1', '沃尔法特op45练习曲集': 'wohlfahrt-op45',
 '古典小提琴作曲家索引': 'composer-index', '小提琴练习曲与教程目录': 'etudes-and-methods',
}
CJK = re.compile(r'[\u4e00-\u9fff]')
WL = re.compile(r'\[\[([^\]|$#]+)((?:[$#][^\]|]*)?)(\|[^\]]*)?\]\]')


def split(t):
    _, fm, body = t.split('---', 2)
    return fm, body


def main():
    out = sys.argv[2]
    os.makedirs(f'{out}/new', exist_ok=True)
    os.makedirs(f'{out}/stub', exist_ok=True)
    pages = {}
    for f in glob.glob('docs/wiki/pages/*/*.md'):
        t = open(f, encoding='utf-8').read()
        fm = yaml.safe_load(split(t)[0])
        pages[fm['id']] = (f, t, fm)
    m = {}
    for pid, (f, t, fm) in pages.items():
        if not CJK.search(pid) or fm.get('type') == 'redirect':
            continue
        if fm.get('type') == 'chapter':
            m[pid] = fm['work_id']
        else:
            m[pid] = COMPOSER[pid]
    assert len(set(m.values())) == len(m)
    assert not set(m.values()) & set(pages)

    def relink(text):
        def sub(mo):
            tgt, anc, disp = mo.group(1), mo.group(2) or '', mo.group(3)
            new = m.get(tgt.strip())
            if not new:
                return mo.group(0)
            return f'[[{new}{anc}{disp if disp else "|" + tgt}]]'
        return WL.sub(sub, text)

    with open(f'{out}/map.tsv', 'w', encoding='utf-8') as mf:
        for old, new in m.items():
            f, t, fm = pages[old]
            fmt, body = split(t)
            fmt = re.sub(r"^id: .*$", f"id: {new}", fmt, count=1, flags=re.M)
            open(f'{out}/new/{new}.md', 'w', encoding='utf-8').write('---' + fmt + '---' + relink(body))
            label = fm['label']
            stub = (f"---\nid: '{old}'\ntype: redirect\nlabel: '{label.replace(chr(39), chr(39)*2)} (old URL)'\n"
                    f"redirect: {new}\n---\n\n#REDIRECT [[{new}]]\n")
            open(f'{out}/stub/{new}.md', 'w', encoding='utf-8').write(stub)
            mf.write(f'{old}\t{new}\n')
    # pages that keep their id but link to renamed ones
    with open(f'{out}/relink.tsv', 'w', encoding='utf-8') as rf:
        for pid, (f, t, fm) in pages.items():
            if pid in m:
                continue
            fmt, body = split(t)
            if fm.get('type') == 'redirect':
                tgt = fm.get('redirect')
                if tgt in m:
                    fmt = fmt.replace(f"redirect: '{tgt}'", f"redirect: {m[tgt]}")
                    body = body.replace(f'[[{tgt}]]', f'[[{m[tgt]}]]')
                    p = f'{out}/stub/_keep_{len(os.listdir(out + "/stub"))}.md'
                    open(p, 'w', encoding='utf-8').write('---' + fmt + '---' + body)
                    rf.write(f'{pid}\t{p}\n')
                continue
            nb = relink(body)
            if nb != body:
                p = f'{out}/new/_keep_{pid}.md'
                open(p, 'w', encoding='utf-8').write('---' + fmt + '---' + nb)
                rf.write(f'{pid}\t{p}\n')
    # data files keyed by page id
    for p in ('data/chapter_map.json', 'docs/wiki/data/chapter_map.json'):
        d = json.load(open(p, encoding='utf-8'))
        for e in d['entries'].values():
            if e.get('page_id') in m:
                e['page_id'] = m[e['page_id']]
        open(p, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    p = 'docs/wiki/data/catalog.json'
    raw = open(p, encoding='utf-8').read()
    d = json.loads(raw)
    for it in d['items']:
        if it.get('page_id') in m:
            it['page_id'] = m[it['page_id']]
    indent = 2 if raw.startswith('{\n  ') else None
    open(p, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, indent=indent) + ('\n' if raw.endswith('\n') else ''))
    print(len(m), 'renamed')


if __name__ == '__main__':
    main()
