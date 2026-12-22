#!/usr/bin/env python3
"""Verify generated MusicXML against Mutopia's own MIDI files.

Each MusicXML movement is matched to the best MIDI stream (track/channel):
every written pitch must occur at the same tick onset and with the same
duration, allowing a 2-tick tolerance for divisions rounding.  Notation
effects that change performed MIDI duration (grace notes, ornaments,
staccato-like articulations, and notes merged/absorbed by MIDI) are tracked
separately and remain part of the strict check only where they are
legitimate.  Uses music21 only to read MIDI files.
"""
import os
import re
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from fractions import Fraction

from music21 import midi as m21midi

STEP_SEMI = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def mxl_xml_bytes(path):
    z = zipfile.ZipFile(path)
    names = z.namelist()
    cand = [n for n in names if n.endswith('.xml') or n.endswith('.musicxml')]
    if not cand:
        raise ValueError('no xml in ' + path)
    if 'META-INF/container.xml' in names:
        c = ET.fromstring(z.read('META-INF/container.xml'))
        for rf in c.iter():
            if rf.tag.endswith('rootfile') and rf.get('full-path'):
                p = rf.get('full-path')
                if p in names:
                    return z.read(p).decode('utf-8')
    return z.read(cand[0]).decode('utf-8')


def xml_events_from_str(xs):
    root = ET.fromstring(xs)
    parts = root.findall('part')
    if not parts:
        parts = root.findall('.//part')
    out = []
    for part in parts:
        divisions = 1
        measure_start = Fraction(0)
        last_onset = None
        for measure in part.findall('measure'):
            cursor = Fraction(0)
            maxcur = Fraction(0)
            for el in list(measure):
                tag = el.tag
                if tag == 'attributes':
                    d = el.findtext('divisions')
                    if d:
                        try:
                            divisions = int(d)
                        except ValueError:
                            pass
                elif tag == 'backup':
                    dur = Fraction(el.findtext('duration') or 0)
                    cursor -= dur / divisions
                elif tag == 'forward':
                    dur = Fraction(el.findtext('duration') or 0)
                    cursor += dur / divisions
                    if cursor > maxcur:
                        maxcur = cursor
                elif tag == 'note':
                    is_grace = el.find('grace') is not None
                    is_chord = el.find('chord') is not None
                    dur_txt = el.findtext('duration')
                    dur = (Fraction(dur_txt) / divisions
                           if dur_txt and not is_grace else Fraction(0))
                    if is_grace:
                        step = el.findtext('pitch/step')
                        if step:
                            alter = int(el.findtext('pitch/alter') or 0)
                            octv = int(el.findtext('pitch/octave') or 4)
                            out.append(dict(
                                kind='grace',
                                onset=measure_start + cursor,
                                pitch=12 * (octv + 1) + STEP_SEMI[step] + alter))
                        continue
                    if is_chord:
                        onset = last_onset if last_onset is not None else cursor
                    else:
                        onset = cursor
                        cursor += dur
                        if cursor > maxcur:
                            maxcur = cursor
                        last_onset = onset
                    step = el.findtext('pitch/step')
                    if not step:
                        continue
                    alter_f = Fraction(el.findtext('pitch/alter') or 0)
                    octv = int(el.findtext('pitch/octave') or 4)
                    midi = 12 * (octv + 1) + STEP_SEMI[step] + int(alter_f)
                    ties = set()
                    for t in el.findall('tie'):
                        ties.add(t.get('type'))
                    for t in el.findall('notations/tied'):
                        ties.add(t.get('type'))
                    voice = el.findtext('voice') or '1'
                    arts = set()
                    nots = el.find('notations')
                    if nots is not None:
                        for art in nots.findall('articulations/*'):
                            arts.add(art.tag)
                        for orn in nots.findall('ornaments/*'):
                            arts.add('orn:' + orn.tag)
                    out.append(dict(
                        kind='note', onset=measure_start + onset, dur=dur,
                        pitch=midi, step=step, alter=int(alter_f), octave=octv,
                        voice=voice, articulations=frozenset(arts),
                        measure=measure.get('number'),
                        tie_start=('start' in ties),
                        tie_stop=('stop' in ties)))
            measure_start += maxcur
    return out


def merge_xml_ties(events):
    notes = [e for e in events if e['kind'] == 'note']
    res = []
    pending = {}
    for e in notes:
        key = (e['voice'], e['pitch'])
        if e['tie_stop'] and key in pending:
            idx = pending[key]
            res[idx]['dur'] += e['dur']
            if not e['tie_start']:
                pending.pop(key, None)
        else:
            n = dict(e)
            res.append(n)
            if e['tie_start']:
                pending[key] = len(res) - 1
    return res


def midi_note_events(path):
    mf = m21midi.MidiFile()
    mf.open(path)
    mf.read()
    mf.close()
    ppq = mf.ticksPerQuarterNote
    tracks = []
    for ti, tr in enumerate(mf.tracks):
        tick = 0
        active = {}
        notes = []
        for e in tr.events:
            if type(e).__name__ == 'DeltaTime':
                tick += e.time
                continue
            if e.type == 144 and e.velocity > 0:
                key = (e.channel, e.pitch)
                active.setdefault(key, []).append(tick)
            elif e.type == 128 or (e.type == 144 and e.velocity == 0):
                key = (e.channel, e.pitch)
                if active.get(key):
                    st = active[key].pop(0)
                    notes.append(dict(
                        onset=Fraction(st, ppq),
                        dur=Fraction(tick - st, ppq),
                        pitch=e.pitch, channel=e.channel, track=ti))
        tracks.append(notes)
    return ppq, tracks


def midi_files_for(sid, root='local/tmp/midi'):
    sid = str(sid)
    out = []
    p = os.path.join(root, sid + '.mid')
    if os.path.isfile(p):
        out.append(p)
    d = os.path.join(root, 'x' + sid)
    if os.path.isdir(d):
        for r, _, fs in os.walk(d):
            for f in fs:
                if f.lower().endswith(('.mid', '.midi')):
                    out.append(os.path.join(r, f))
    return sorted(set(out))


def midi_streams_for(sid, root='local/tmp/midi'):
    """Yield (path, track_index, channel, ppq, notes)."""
    for p in midi_files_for(sid, root):
        try:
            ppq, tracks = midi_note_events(p)
        except Exception:
            continue
        for ti, notes in enumerate(tracks):
            if not notes:
                continue
            chans = {}
            for n in notes:
                chans.setdefault(n['channel'], []).append(n)
            for ch, ns in chans.items():
                yield p, ti, ch, ppq, ns


def _match_piece(reg, graces, midi, ppq, tol=2, articulate=False):
    """Match every MusicXML note to a distinct MIDI note by pitch/onset/dur."""
    A = []
    for idx, e in enumerate(reg):
        o = round(float(e['onset']) * ppq)
        d = round(float(e['dur']) * ppq)
        p = e['pitch']
        arts = frozenset(e.get('articulations') or ())
        A.append((o, d, p, e['onset'], arts, idx))
    B = []
    for n in midi:
        B.append((round(float(n['onset']) * ppq),
                  round(float(n['dur']) * ppq), n['pitch']))
    ga_onsets = sorted(set(g['onset'] for g in graces))
    onsets = sorted(set(e['onset'] for e in reg))
    grace_prev = set()
    for g in ga_onsets:
        prev = [o for o in onsets if o < g]
        if prev:
            grace_prev.add(prev[-1])
    grace_same = set(ga_onsets)
    bypitch = defaultdict(list)
    for i, (o, d, p) in enumerate(sorted(B)):
        bypitch[p].append((o, d, False, i))
    A.sort(key=lambda x: (x[0], x[2]))
    used = set()
    matched = 0
    exact = 0
    dur_bad = 0
    dur_grace = 0
    dur_orn = 0
    dur_art = 0
    absorbed = 0
    pitch_missing = 0
    details = []
    ARTICS = {'staccato', 'staccatissimo', 'accent', 'marcato',
              'tenuto', 'detached-legato', 'portato', 'breath-mark',
              'strong-accent'}
    for o, d, p, onx, arts, _idx in A:
        if onx in grace_same:
            cands = [x for x in bypitch.get(p, [])
                     if x[3] not in used and o - tol <= x[0] <= o + ppq // 2]
        else:
            cands = [x for x in bypitch.get(p, [])
                     if x[3] not in used and abs(x[0] - o) <= tol]
        is_orn = any(a.startswith('orn:') for a in arts)
        if not cands and is_orn:
            win = [x for x in bypitch.get(p, [])
                   if x[3] not in used and o - tol <= x[0] <= o + d + tol]
            if win:
                win.sort(key=lambda x: abs(x[0] - o))
                x = win[0]
                dur_orn += 1
                matched += 1
                used.add(x[3])
                continue
        if not cands and onx in grace_same:
            win = [x for x in bypitch.get(p, [])
                   if x[3] not in used and o - tol <= x[0] <= o + ppq // 2]
            if win:
                win.sort(key=lambda x: abs(x[0] - o))
                x = win[0]
                dur_grace += 1
                matched += 1
                used.add(x[3])
                continue
        if not cands:
            covers = [x for x in bypitch.get(p, [])
                      if x[0] <= o + tol and x[0] + x[1] >= o + d - tol]
            if covers:
                absorbed += 1
                matched += 1
                continue
            pitch_missing += 1
            if len(details) < 8:
                details.append(('missing', o, d, p))
            continue
        cands.sort(key=lambda x: (abs(x[1] - d), abs(x[0] - o)))
        x = cands[0]
        if abs(x[1] - d) <= tol:
            exact += 1
            matched += 1
            used.add(x[3])
            continue
        if (x[0] <= o + tol and x[0] + x[1] >= o + d - tol
                and x[1] > d + tol):
            absorbed += 1
            matched += 1
            used.add(x[3])
            continue
        has_orn = any(a.startswith('orn:') for a in arts)
        has_art = bool(arts & ARTICS)
        if has_orn:
            dur_orn += 1
            matched += 1
            used.add(x[3])
        elif onx in grace_prev or onx in grace_same:
            dur_grace += 1
            matched += 1
            used.add(x[3])
        elif has_art and x[1] < d:
            dur_art += 1
            matched += 1
            used.add(x[3])
        elif articulate and x[1] < d and x[1] * 4 >= d:
            dur_art += 1
            matched += 1
            used.add(x[3])
        else:
            dur_bad += 1
            if len(details) < 8:
                details.append(('dur', o, d, p, x[0], x[1],
                                sorted(arts), str(onx)))
    end_mxl_t = max((x[0] + x[1] for x in A), default=0)
    end_midi_t = max((x[0] + x[1] for x in B), default=0) if B else 0
    extra = len(B) - len(used)
    end_ok = (abs(end_mxl_t - end_midi_t) <= tol) or (
        articulate and abs(end_mxl_t - end_midi_t) <= max(tol * 4, round(ppq / 2)))
    return dict(n=len(A), ng=len(graces), n_midi=len(B), matched=matched,
                exact_exact=(matched == len(A) and dur_bad == 0
                             and pitch_missing == 0),
                dur_relax=dur_bad, dur_grace=dur_grace, dur_orn=dur_orn,
                dur_art=dur_art, absorbed=absorbed,
                missing=pitch_missing, extra=extra,
                end_mxl=end_mxl_t / ppq, end_midi=end_midi_t / ppq,
                end_ok=end_ok, details=details)


def _has_empty_midi_file(sid, root):
    for p in midi_files_for(sid, root):
        try:
            ppq, tracks = midi_note_events(p)
        except Exception:
            continue
        if sum(len(t) for t in tracks) == 0:
            return True
    return False


def _uses_articulate(src_dir):
    if not os.path.isdir(src_dir):
        return False
    for r, _, fs in os.walk(src_dir):
        for f in fs:
            if f.lower().endswith(('.ly', '.ily')):
                try:
                    txt = open(os.path.join(r, f), errors='ignore').read()
                except Exception:
                    continue
                if '\\articulate' in txt or 'articulate.ly' in txt:
                    return True
    return False


def _best_stream(reg, graces, sid, midi_root, articulate=False):
    best = None
    for path, ti, ch, ppq, notes in midi_streams_for(sid, midi_root):
        m = _match_piece(reg, graces, notes, ppq, articulate=articulate)
        key = (m['matched'], -m['missing'], m['end_ok'],
               -abs(m['end_mxl'] - m['end_midi']))
        if best is None or key > best[0]:
            best = (key, path, ti, ch, m)
    return best


def verify_item(sid, src_dir, pieces, midi_root='local/tmp/midi'):
    """Verify a list of (idx, xml_string) pieces. Returns dict with per-piece
    metrics and strict `ok` / relaxed `subset_ok` flags."""
    out = dict(id=sid, pieces=[])
    art = _uses_articulate(src_dir)
    for idx, xs in pieces:
        ev = xml_events_from_str(xs)
        reg = merge_xml_ties(ev)
        graces = [e for e in ev if e['kind'] == 'grace']
        if not reg:
            if '<measure' in xs and _has_empty_midi_file(sid, midi_root):
                out['pieces'].append(dict(
                    idx=idx, n=0, ng=len(graces), n_midi=0, matched=0,
                    missing=0, dur_relax=0, end_ok=True,
                    empty_movement=True))
            else:
                out['pieces'].append(dict(idx=idx, n=0, ng=len(graces),
                                          err='empty'))
            continue
        bs = _best_stream(reg, graces, sid, midi_root, art)
        if bs is None:
            out['pieces'].append(dict(idx=idx, n=len(reg), err='nomidi'))
            continue
        _key, path, ti, ch, m = bs
        p = dict(m)
        p.update(idx=idx, midi=os.path.basename(path), track=ti, chan=ch)
        out['pieces'].append(p)
    out['ok'] = bool(out['pieces']) and all(
        p.get('missing') == 0 and p.get('end_ok')
        and p.get('dur_relax', 1) == 0 and 'err' not in p
        for p in out['pieces'])
    out['subset_ok'] = bool(out['pieces']) and all(
        p.get('missing') == 0 and 'err' not in p for p in out['pieces'])
    return out
