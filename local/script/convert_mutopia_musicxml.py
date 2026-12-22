#!/usr/bin/env python3
"""Convert Mutopia LilyPond sources to MusicXML (.mxl) and verify them.

Conversion uses python-ly directly (local/script/mutopia_lilypond_to_musicxml.py):
it preserves key signatures and enharmonic spelling, keeps only the first
voice of simultaneous music while preserving genuine double stops/chords,
applies \\transpose, and does not inject spurious key changes or tuplets.

Each produced .mxl is compared note-by-note (pitch, onset, duration) against
Mutopia's own MIDI files (local/script/mutopia_verify.py); the result is stored
as `verified` in data/mutopia-index.json.  Only entries with verified=true are
imported as MusicXML by the ZhouLang app.

Outputs docs/wiki/data/musicxml/mutopia-<id>.mxl (one merged single-part score
per piece, movements concatenated in order) and updates data/mutopia-index.json
with musicxml_local, musicxml_part, musicxml_measures, musicxml_movements,
musicxml_notes, conversion_status and verified.
Requires: python-ly, music21, and a local cache of Mutopia MIDI files
(local/tmp/midi by default; missing files are downloaded from midi_url).
"""
import copy
import json
import os
import re
import shutil
import sys
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
import multiprocessing as mp

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRATCH = os.environ.get("VIOLIN_CONV_SCRATCH",
                         os.path.join(ROOT, "local/tmp/conv_ly"))
MIDI_CACHE = os.environ.get("VIOLIN_MIDI_CACHE",
                            os.path.join(ROOT, "local/tmp/midi"))
OUT = os.path.join(ROOT, "docs/wiki/data/musicxml")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mutopia_lilypond_to_musicxml as lily2xml  # noqa: E402
import mutopia_verify as mverify  # noqa: E402


def candidate_score(p, txt, referenced):
    low = os.path.basename(p).lower()
    base = low[:-3] if low.endswith('.ly') else low
    if base in ('header', 'defs', 'definitions', 'paper', 'layout',
                'functions', 'cover', 'notes', 'staff', 'piece', 'common-defs',
                'mutopia-header', 'markings', 'globals', 'global', 'defs2',
                'variables'):
        return -1000
    score = 0
    if '\\score' in txt or '\\book' in txt:
        score += 20
    elif base == '_all_violin':
        score += 20
    else:
        score -= 200
    if base in referenced:
        score -= 50
    if base == '_all_violin':
        score += 80
    if re.search(r'solo[_-]?violin|violin[_-]?solo|violinsolo', base):
        score += 50
    if (re.search(r'(solo[_-]?violin|violin|violino|violon|vln|vl)[_-]?'
                  r'(1|i|one)(?![a-z0-9])', base)
            or base in ('violino', 'violin', 'violon', 'violinoone',
                        'violinoprincipale', 'violinp')):
        score += 40
    if re.search(r'violini+part$', base):
        ni = len(re.search(r'violin(i+)part$', base).group(1))
        if ni == 2:
            score += 45
        elif ni >= 3:
            score -= 80
    if re.search(r'(violino|violino|violin)[_-]?primo', base):
        score += 40
    if re.search(r'(violino|violin)[_-]?second', base):
        score -= 80
    if re.search(r'principal', base):
        score += 35
    if ('violin' in base or 'violino' in base
            or ('violon' in base and 'violone' not in base)):
        score += 20
    if 'violon' in base and 'violone' not in base:
        score += 20
    if re.search(r'\b(vn|violin)\b', base) and 'violin' in base:
        score += 5
    if base.endswith('_vn') or base.endswith('-vn') or base.endswith('vn'):
        score += 30
    if re.search(r'(violin|violino|violon)[_-]?(2|ii)(?![a-z])', base):
        score -= 80
    if re.search(r'(vln|vl)[_-]?2(?![a-z0-9])', base):
        score -= 80
    for k in ('viola', 'cello', 'violoncello', 'violoncelle', 'violone',
              'bass', 'contrab', 'piano', 'organ', 'clavier', 'clarin',
              'fagott', 'bassoon', 'corno', 'corni', 'horn', 'tromba',
              'trumpet', 'timbale', 'timpan', 'flaut', 'flute', 'oboe', 'oboi',
              'hautbois', 'arpa', 'harp', 'mandolin', 'soprano', 'alto',
              'tenor', 'basse', 'chor', 'voice', 'drum', 'percussion'):
        if k in base:
            score -= 60
            break
    if (re.search(r'^(header|defs|paper|layout|cover|notes)', base)
            or any(k in base for k in ('header', 'defs', 'layout',
                                       'functions', 'makefile', 'paper'))):
        score -= 200
    includes = len(re.findall(r'\\include\s+"', txt))
    score += min(includes * 2, 10)
    if 'score' in base:
        score += 5
    if 'midi' in base:
        score += 3
    if re.match(r'^\d+[-_]', base):
        score -= 20
    if re.search(r'^(mvmt|movement)\d+', base):
        score -= 20
    score += min(len(txt) // 5000, 5)
    return score


def main_candidates(src_dir):
    lys = []
    for r, _, fs in os.walk(src_dir):
        for f in fs:
            if f.endswith('.ly'):
                p = os.path.join(r, f)
                try:
                    txt = open(p, encoding='utf-8', errors='ignore').read()
                except OSError:
                    continue
                lys.append((p, txt))
    referenced = set()
    for p, txt in lys:
        for inc in re.findall(r'\\include\s+"([^"]+)"', txt):
            referenced.add(os.path.splitext(os.path.basename(inc))[0])
    scored = []
    for p, txt in lys:
        scored.append((candidate_score(p, txt, referenced), len(txt), p))
    scored.sort(reverse=True)
    return [p for _, _, p in scored]


def _strip_paper_block(txt):
    i = txt.find('\\paper')
    if i < 0:
        return txt
    j = txt.find('{', i)
    if j < 0:
        return txt
    depth = 0
    k = j
    while k < len(txt):
        if txt[k] == '{':
            depth += 1
        elif txt[k] == '}':
            depth -= 1
            if depth == 0:
                return txt[:i] + txt[k + 1:]
        k += 1
    return txt


def normalize_sources(workdir):
    """Repair old-version constructs that can confuse LilyPond parsing."""
    for r, _, fs in os.walk(workdir):
        for f in fs:
            if not f.endswith(('.ly', '.ily')):
                continue
            p = os.path.join(r, f)
            try:
                txt = open(p, encoding='utf-8', errors='ignore').read()
            except OSError:
                continue
            orig = txt
            if 'print-page-number-check-first' in txt:
                txt = _strip_paper_block(txt)
            txt = re.sub(r'(?m)^(\s*)\\mark\s*$', r'\1\\mark \\default', txt)
            txt = re.sub(r'\\mark\s+(?=\\undo\b)', '', txt)
            if txt != orig:
                open(p, 'w', encoding='utf-8').write(txt)


def prepare(item, workdir):
    src = os.path.join(ROOT, 'docs/wiki', item['local_file'])
    os.makedirs(workdir, exist_ok=True)
    if src.endswith('.zip'):
        zipfile.ZipFile(src).extractall(workdir)
    else:
        shutil.copyfile(src, os.path.join(workdir, os.path.basename(src)))
    normalize_sources(workdir)
    numbered = {}
    for r, _, fs in os.walk(workdir):
        for f in fs:
            m = re.match(r'^(\d+)-violin\.ly$', f)
            if m:
                numbered[int(m.group(1))] = f
    if len(numbered) >= 2:
        for r, _, fs in os.walk(workdir):
            if any(f in fs for f in ('%d-violin.ly' % min(numbered),)):
                with open(os.path.join(r, '_all_violin.ly'), 'w',
                          encoding='utf-8') as fh:
                    for k in sorted(numbered):
                        fh.write('\\include "%d-violin.ly"\n' % k)
                break


def ensure_midi_cache(item):
    """Ensure Mutopia MIDI files for an item exist in MIDI_CACHE."""
    sid = str(item['id'])
    if mverify.midi_files_for(sid, MIDI_CACHE):
        return True
    os.makedirs(MIDI_CACHE, exist_ok=True)
    url = item.get('midi_url')
    zip_path = os.path.join(MIDI_CACHE, sid + '.zip')
    mid_path = os.path.join(MIDI_CACHE, sid + '.mid')
    if url and url.endswith('.zip') and os.path.isfile(zip_path):
        pass
    elif url and not os.path.isfile(mid_path) and not os.path.isfile(zip_path):
        try:
            req = urllib.request.Request(
                url, headers={'User-Agent': 'violin-wiki-converter/1.0'})
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read()
            if data[:2] == b'PK' or url.endswith('.zip'):
                open(zip_path, 'wb').write(data)
            else:
                open(mid_path, 'wb').write(data)
        except Exception:
            return False
    if os.path.isfile(zip_path):
        xdir = os.path.join(MIDI_CACHE, 'x' + sid)
        os.makedirs(xdir, exist_ok=True)
        try:
            zipfile.ZipFile(zip_path).extractall(xdir)
        except Exception:
            return False
    return bool(mverify.midi_files_for(sid, MIDI_CACHE))


def merge_movements(pieces, item):
    """Merge movement MusicXML strings into one score-partwise part."""
    roots = []
    for _idx, xs in pieces:
        roots.append(ET.fromstring(xs))
    first = roots[0]
    part = first.find('part')
    if part is None:
        raise ValueError('no <part> in first movement')
    all_measures = []
    for root in roots:
        rpart = root.find('part')
        if rpart is None:
            continue
        all_measures.extend(copy.deepcopy(m)
                            for m in rpart.findall('measure'))
    for m in list(part.findall('measure')):
        part.remove(m)
    pl = first.find('part-list')
    if pl is not None:
        sp = pl.find('score-part')
        if sp is not None:
            pn = sp.find('part-name')
            if pn is None:
                pn = ET.SubElement(sp, 'part-name')
            pn.text = 'Violin'
            if sp.find('part-abbreviation') is None:
                pab = ET.Element('part-abbreviation')
                pab.text = 'Vln'
                sp.insert(list(sp).index(pn) + 1, pab)
            inst = sp.find('.//score-instrument/instrument-name')
            if inst is not None:
                inst.text = 'Violin'
    if first.find('work') is None and item.get('title'):
        work = ET.Element('work')
        wt = ET.SubElement(work, 'work-title')
        wt.text = item['title']
        first.insert(0, work)
    if first.find('movement-title') is None and item.get('title'):
        mt = ET.Element('movement-title')
        mt.text = item['title']
        idx = 1 if first.find('work') is not None else 0
        first.insert(idx, mt)
    n = 0
    for mm in all_measures:
        n += 1
        mm.set('number', str(n))
        if mm.get('implicit') == 'no':
            del mm.attrib['implicit']
        part.append(mm)
    if n == 0:
        raise ValueError('no measures')
    body = ET.tostring(first, encoding='unicode')
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!DOCTYPE score-partwise PUBLIC '
            '"-//Recordare//DTD MusicXML 3.0 Partwise//EN" '
            '"http://www.musicxml.org/dtds/partwise.dtd">\n' + body)


def write_mxl(dest, sid, xml_text):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    container = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                 '<container>\n  <rootfiles>\n'
                 '    <rootfile full-path="mutopia-%s.musicxml"/>\n'
                 '  </rootfiles>\n</container>\n' % sid)
    with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('mutopia-%s.musicxml' % sid, xml_text.encode('utf-8'))
        z.writestr('META-INF/container.xml', container.encode('utf-8'))


def convert_item(item):
    i = item['id']
    workdir = os.path.join(SCRATCH, str(i), 'src')
    if os.path.exists(workdir):
        shutil.rmtree(workdir)
    prepare(item, workdir)
    cands = main_candidates(workdir)
    if not cands:
        return dict(id=i, status='no_main')
    used = None
    pieces = None
    for main in cands[:5]:
        try:
            res, raw, flat, unw, spans, nu, np = lily2xml.convert_main(
                main, workdir)
        except Exception:
            continue
        if not res:
            continue
        if any(xs is None for _idx, xs, _err, *_ in res):
            continue
        pieces = [(idx, xs) for idx, xs, _err, *_ in res]
        used = main
        break
    if not pieces:
        return dict(id=i, status='convert_failed')
    try:
        merged = merge_movements(pieces, item)
        ET.fromstring(merged)
    except Exception as e:
        return dict(id=i, status='merge_failed', error=str(e)[:200])
    rel = 'data/musicxml/mutopia-%s.mxl' % i
    dest = os.path.join(ROOT, 'docs/wiki', rel)
    try:
        write_mxl(dest, i, merged)
    except Exception as e:
        return dict(id=i, status='write_failed', error=str(e)[:200])
    if not ensure_midi_cache(item):
        return dict(id=i, status='no_midi_reference', rel=rel)
    ver = mverify.verify_item(i, workdir, pieces, MIDI_CACHE)
    n_notes = sum(int(p.get('n', 0)) for p in ver['pieces'])
    return dict(id=i, status='ok', rel=rel, part='Violin',
                measures=merged.count('<measure '),
                notes=n_notes, movements=len(pieces),
                verified=bool(ver['ok']),
                subset_ok=bool(ver.get('subset_ok')),
                verify=ver,
                main=os.path.relpath(used, workdir))


def main():
    items = json.load(open(os.path.join(ROOT, 'data/mutopia-index.json')))
    only = set(sys.argv[1:]) if len(sys.argv) > 1 else None
    todo = [x for x in items
            if x.get('conversion_status') == 'ok'
            and (not only or str(x['id']) in only)]
    with mp.Pool(6) as pool:
        results = pool.map(convert_item, todo)
    by_id = {str(x['id']): x for x in results}
    for x in items:
        r = by_id.get(str(x['id']))
        if not r:
            continue
        if r['status'] == 'ok':
            x['musicxml_local'] = r['rel']
            x['musicxml_part'] = r['part']
            x['musicxml_measures'] = r['measures']
            x['musicxml_notes'] = r['notes']
            x['musicxml_movements'] = r['movements']
            x['verified'] = bool(r['verified'])
            x['conversion_status'] = 'ok'
        else:
            print('FAIL', r['id'], r['status'], r.get('error', ''))
    json.dump(items, open(os.path.join(ROOT, 'data/mutopia-index.json'), 'w'),
              ensure_ascii=False, indent=2)
    from collections import Counter
    print('status', Counter(r['status'] for r in results))
    if results:
        ok = [r for r in results if r['status'] == 'ok']
        print('converted', len(ok), 'verified',
              sum(1 for r in ok if r['verified']))
        for r in ok:
            if not r['verified']:
                bad = [p for p in r['verify']['pieces']
                       if p.get('err') or p.get('missing', 1)
                       or p.get('dur_relax', 1) or not p.get('end_ok', True)]
                print('UNVERIFIED', r['id'], len(bad),
                      [(p.get('idx'), p.get('n'), p.get('missing'),
                        p.get('dur_relax'), p.get('end_ok'), p.get('err'))
                       for p in bad[:4]])


if __name__ == '__main__':
    main()
