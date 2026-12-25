#!/usr/bin/env python3
"""Fold the Chinese versions (data/i18n/zh/pages) into the English pages, in the
single-file multilingual format of memex ref/spec/content-page-lang.md:

  frontmatter: English top-level fields, Chinese overrides under translations.zh
  body:        English version, then a line `<!-- lang: zh -->`, then the Chinese version

Run only after the memex `page-lang` plugin is released (without it both
languages render one after the other). Writes the merged pages into OUTDIR and
a list.tsv (id<TAB>file); apply them with edit_page.py, then delete
data/i18n/zh/pages.

Usage: python3 local/script/merge_zh_into_pages.py OUTDIR
"""
import glob, os, re, sys
import yaml

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
CJK = re.compile(r'[\u4e00-\u9fff]')
SKIP = {'id', 'type', 'lang', 'aliases', 'tags', 'zh_name', 'pn_prefix', 'abc', 'abc_download',
        'chapter', 'vol_seq', 'vol_id', 'order', 'work_id'}


def split(path):
    t = open(path, encoding='utf-8').read()
    _, fm, body = t.split('---', 2)
    return fm, yaml.safe_load(fm), body


rows = []
for zpath in sorted(glob.glob('data/i18n/zh/pages/*/*.md')):
    rel = os.path.relpath(zpath, 'data/i18n/zh/pages')
    epath = os.path.join('docs/wiki/pages', rel)
    if not os.path.exists(epath):
        print('no English page for', rel); continue
    efm_raw, efm, ebody = split(epath)
    _, zfm, zbody = split(zpath)
    if efm.get('type') == 'redirect' or '<!-- lang: zh -->' in ebody:
        continue
    tr = {'label': zfm['label']}
    zal = [a for a in (zfm.get('aliases') or []) + (efm.get('aliases') or []) if CJK.search(str(a)) and a != zfm['label']]
    if zal:
        tr['aliases'] = list(dict.fromkeys(zal))
    for k, v in zfm.items():
        if k in SKIP or k == 'label':
            continue
        if efm.get(k) != v and v not in ('', None):
            tr[k] = v
    efm.pop('zh_name', None)
    efm['aliases'] = [a for a in (efm.get('aliases') or []) if not CJK.search(str(a))]
    efm['lang'] = 'en'
    efm['translations'] = {'zh': tr}
    fm_text = yaml.safe_dump(efm, allow_unicode=True, sort_keys=False, width=1000)
    text = '---\n' + fm_text + '---\n' + ebody.rstrip() + '\n\n<!-- lang: zh -->\n\n' + zbody.strip() + '\n'
    out = os.path.join(OUT, f'{len(rows):03d}.md')
    open(out, 'w', encoding='utf-8').write(text)
    rows.append((efm['id'], out))

with open(os.path.join(OUT, 'list.tsv'), 'w', encoding='utf-8') as fh:
    for r in rows:
        fh.write('\t'.join(map(str, r)) + '\n')
print(len(rows), 'pages merged into', OUT)
