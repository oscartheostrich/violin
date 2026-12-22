#!/usr/bin/env python3
"""Copy well-known fiddle tunes from public-domain collections into the songbook.

The sources are ABC transcriptions of O'Neill's Music of Ireland (1903; tune
numbers follow the 1850 Melodies) and Ryan's Mammoth Collection (1883), as
shipped in the music21 corpus. Both books are in the public domain.

Usage: bin/fiddle-tunes.py <music21 corpus directory>
Writes src/library/fiddle/<id>.abc. Transcribers are credited by name only.
"""
import pathlib
import re
import sys

# (id, source folder, exact T: line, English name, Chinese name)
TUNES = [
    ('soldiers-joy', 'oneills1850', "The Soldier's Joy", "Soldier's Joy", '士兵的欢乐'),
    ('arkansas-traveller', 'ryansMammoth', 'ARKANSAS TRAVELLER -- REEL', 'Arkansas Traveller', '阿肯色旅人'),
    ('devils-dream', 'ryansMammoth', "DEVIL'S DREAM -- REEL.", "Devil's Dream", '魔鬼之梦'),
    ('drowsy-maggie', 'oneills1850', 'Drowsy Maggie', 'Drowsy Maggie', '瞌睡的玛吉'),
    ('swallowtail', 'oneills1850', "The Swallow's Tail", "The Swallow's Tail", '燕尾'),
    ('rakes-of-mallow', 'oneills1850', 'The Rakes Of Mallow', 'The Rakes of Mallow', '马洛的浪子'),
    ('fishers-hornpipe', 'oneills1850', "Fisher's Hornpipe (1st Setting)", "Fisher's Hornpipe", '费希尔角笛舞'),
    ('sailors-hornpipe', 'oneills1850', "The Sailor' Hornpipe", "Sailor's Hornpipe", '水手角笛舞'),
    ('haste-to-the-wedding', 'oneills1850', 'Haste to the Wedding', 'Haste to the Wedding', '快去婚礼'),
    ('garryowen', 'oneills1850', 'Garryowen', 'Garryowen', '加里欧文'),
    ('harvest-home', 'oneills1850', 'The Harvest Home', 'Harvest Home', '丰收归来'),
    ('liverpool-hornpipe', 'oneills1850', 'Liverpool hornpipe', 'Liverpool Hornpipe', '利物浦角笛舞'),
    ('cuckoos-nest', 'oneills1850', "The Cuckoo's Nest", "The Cuckoo's Nest", '杜鹃窝'),
    ('flowers-of-edinburgh', 'oneills1850', 'The Flowers Of Edinburgh', 'The Flowers of Edinburgh', '爱丁堡之花'),
    ('durangs-hornpipe', 'oneills1850', "Durang's Hornpipe", "Durang's Hornpipe", '杜朗角笛舞'),
    ('money-musk', 'oneills1850', 'The Money Musk', 'Money Musk', '曼尼马斯克'),
    ('off-to-california', 'oneills1850', 'Off To California', 'Off to California', '去加州'),
    ('boys-of-bluehill', 'oneills1850', 'The Boys of Bluehill', 'The Boys of Bluehill', '蓝山的小伙子'),
    ('kiss-the-maid', 'oneills1850', 'Kiss the Maid Behind the Barrel', 'Kiss the Maid Behind the Barrel', '桶后吻姑娘'),
    ('masons-apron', 'oneills1850', "The Mason's Apron", "The Mason's Apron", '石匠的围裙'),
    ('star-of-munster', 'oneills1850', 'The Star of Munster', 'The Star of Munster', '芒斯特之星'),
    ('cliffs-of-moher', 'oneills1850', 'The Cliffs of Moher', 'The Cliffs of Moher', '莫赫悬崖'),
    ('out-on-the-ocean', 'oneills1850', 'Out on the Ocean.', 'Out on the Ocean', '在大海上'),
    ('blarney-pilgrim', 'oneills1850', 'The Blarney Pilgrim', 'The Blarney Pilgrim', '布拉尼朝圣者'),
    ('miss-mcleods-reel', 'oneills1850', "Miss McLeod's Reel", "Miss McLeod's Reel", '麦克劳德小姐里尔舞'),
    ('minstrel-boy', 'oneills1850', 'The Minstrel Boy', 'The Minstrel Boy', '吟游少年'),
    ('st-patricks-day', 'oneills1850', "St. Patrick's Day", "St. Patrick's Day", '圣帕特里克节'),
    ('wearing-of-the-green', 'oneills1850', 'The Wearing of the Green', 'The Wearing of the Green', '佩戴绿色'),
    ('red-haired-girl', 'oneills1850', 'The Red Haired Girl', 'The Red Haired Girl', '红发姑娘'),
    ('bonapartes-retreat', 'oneills1850', "Bonaparte's Retreat", "Bonaparte's Retreat", '拿破仑撤退'),
    ('tobins-favorite', 'oneills1850', "Tobin's Favorite.", "Tobin's Favorite", '托宾的最爱'),
    ('groves-of-blarney', 'oneills1850', 'The Groves of Blarney', 'The Groves of Blarney', '布拉尼的树林'),
    ('londonderry-hornpipe', 'oneills1850', 'The Londonderry Hornpipe', 'The Londonderry Hornpipe', '伦敦德里角笛舞'),
    ('cuckoo-hornpipe', 'ryansMammoth', 'Cuckoo -- Hornpipe', 'Cuckoo Hornpipe', '杜鹃角笛舞'),
]

# Slips in the source transcriptions, checked against other settings of the tune.
FIXES = {
    'harvest-home': [('dAFA fgec d2 d2 d2:|', 'dAFA fgec|d2 d2 d2:|')] * 2,
    'minstrel-boy': [('(e3/2f//e//d//e/f/) Hg3g', 'e2f2 Hg3g')],
}

KEEP = re.compile(r'^(M|L|Q|K|R|P|V|W|w):')


def tunes(folder: pathlib.Path):
    for path in sorted(folder.glob('*.abc')):
        text = path.read_text(encoding='utf-8', errors='replace').replace('\r', '')
        for block in re.split(r'\n(?=X:)', text):
            if block.startswith('X:'):
                yield block


def clean(block: str, en: str, zh: str, book: str) -> str:
    head, body, header_done = [], [], False
    transcriber = number = None
    for line in block.strip().split('\n'):
        if not header_done:
            if line.startswith('Z:'):
                # Keep the transcriber's name; drop e-mail addresses and dates.
                name = re.sub(r'\S+@\S+|\S+:\S+\.\S+|\b\d{8,}\b|\d+/\d+/\d+|\b(19|20)\d\d\b|"[^"]*"|"|'
                              r'[Cc]ontributed|[Tt]ranscribed|[Cc]orrected|\bby\b', ' ', line[2:])
                name = ' '.join(name.split()).strip(' ,;.')
                if re.fullmatch(r"[A-Z][a-z]+(?: [A-Z]\.)?(?: [A-Z][a-zA-Z']+)+", name):
                    transcriber = name
            elif line.startswith('B:') and re.search(r'\d+', line):
                number = re.search(r'\d+', line).group()
            elif KEEP.match(line.replace(': ', ':', 1)):
                line = line.replace(': ', ':', 1)
                head.append(line)
                if line.startswith('K:'):
                    header_done = True
            continue
        if line.strip() and not line.startswith('%'):
            body.append(line.rstrip())
    source = f'{book}, No. {number}' if number and 'Ryan' not in book else book
    out = [f'% en: {en}', f'% zh: {zh}', 'X:1', f'T:{en}', 'C:Trad.', f'S:{source}']
    if transcriber:
        out.append(f'Z:{transcriber}')
    order = {'M': 0, 'L': 1, 'Q': 2, 'R': 3, 'P': 4}
    fields = sorted((h for h in head if not h.startswith('K:')), key=lambda h: order.get(h[0], 9))
    out += fields + [h for h in head if h.startswith('K:')] + body
    return '\n'.join(out) + '\n'


def main():
    corpus = pathlib.Path(sys.argv[1])
    target = pathlib.Path(__file__).resolve().parent.parent / 'src/library/fiddle'
    target.mkdir(parents=True, exist_ok=True)
    books = {'oneills1850': "O'Neill's Music of Ireland", 'ryansMammoth': "Ryan's Mammoth Collection (1883)"}
    index = {folder: list(tunes(corpus / folder)) for folder in books}
    for tune_id, folder, title, en, zh in TUNES:
        found = [b for b in index[folder] if re.search(r'^T:\s*' + re.escape(title) + r'\s*$', b, re.M)]
        if not found:
            sys.exit(f'not found: {title}')
        abc = clean(found[0], en, zh, books[folder])
        for old, new in FIXES.get(tune_id, []):
            if old not in abc:
                sys.exit(f'{tune_id}: fix no longer applies: {old}')
            abc = abc.replace(old, new, 1)
        (target / f'{tune_id}.abc').write_text(abc, encoding='utf-8')
    print(len(TUNES), 'tunes written to', target)


if __name__ == '__main__':
    main()
