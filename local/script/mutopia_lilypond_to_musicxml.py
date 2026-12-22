#!/usr/bin/env python3
"""Convert Mutopia LilyPond sources directly to MusicXML with python-ly.

The converter inlines included files, resolves variables/voices, keeps the
first voice of simultaneous music, unfolds repeats, applies \\transpose,
simplifies conflicts that python-ly's parser mishandles, re-spells enharmonic
pitches for the active key signature, and writes one MusicXML score per
source score/movement.  See convert_mutopia_musicxml.py for packaging and
verification against Mutopia MIDI files.
"""
import os, re, io, sys, contextlib, json
import xml.etree.ElementTree as ET
from collections import Counter
from fractions import Fraction


def _patch_python_ly():
    """Fix python-ly chord notes being placed into the next measure.

    new_chordbase() adds the base note and then calls increase_bar_dura(),
    which may start a new measure when the base fills the bar. The remaining
    chord notes are later added through self.bar (now the new measure) with
    <chord/>, producing orphan chord notes. Keep the base note's bar for all
    chord members.
    """
    from ly.musicxml import ly2xml_mediator as _med
    if getattr(_med.Mediator, '_chord_bar_fixed', False):
        return
    _orig_chordnote = _med.Mediator.new_chordnote
    def new_chordbase(self, note, duration, rel=False):
        self.current_note = self.create_barnote_from_note(note)
        self.current_note.set_duration(duration)
        self.current_lynote = note
        self.check_current_note(rel)
        self._chord_base_bar = self.bar
        self.increase_bar_dura(duration)
    def new_chordnote(self, note, rel):
        orig_bar = self.bar
        bar = getattr(self, '_chord_base_bar', None)
        if bar is not None:
            self.bar = bar
        try:
            return _orig_chordnote(self, note, rel)
        finally:
            self.bar = orig_bar
    _orig_change_tuplet_type = _med.Mediator.change_tuplet_type
    def change_tuplet_type(self, index, newtype):
        if self.current_note is None:
            return
        if 0 <= index < len(self.current_note.tuplet):
            _orig_change_tuplet_type(self, index, newtype)
        elif self.current_note.tuplet:
            self.current_note.tuplet[-1].ttype = newtype
    _med.Mediator.change_tuplet_type = change_tuplet_type

    # \afterGrace: python-ly's handler always consumes exactly two items
    # from the source.  When the main note has post-events (slur, trill,
    # dynamic, tie, ...), those post-events become the second item and the
    # grace block escapes as ordinary notes (adding duration).  Consume all
    # post-events into the main argument, then wrap the grace argument.
    if not getattr(_med, '_aftergrace_fixed', False):
        from ly.music import read as _read, items as _items
        def handle_after_grace(self, t, source):
            item = self.factory(_items.AfterGrace, t)
            it = self.read(source)
            first = next(it, None)
            if first is None:
                return item
            item.append(first)
            note_like = (_items.Note, _items.Chord, _items.Rest, _items.Unpitched)
            graces = None
            if isinstance(first, _items.MusicList) and getattr(first, 'token', None) == '{':
                graces = next(it, None)
            else:
                while True:
                    nxt = next(it, None)
                    if nxt is None:
                        break
                    if isinstance(nxt, _items.MusicList) and getattr(nxt, 'token', None) == '{':
                        graces = nxt
                        break
                    if isinstance(nxt, note_like):
                        graces = nxt
                        break
                    item.append(nxt)
            if graces is not None:
                g = self.factory(_items.Grace, position=getattr(graces, 'position', item.position))
                g.append(graces)
                item.append(g)
            return item
        _read.Reader._commands.d['\\afterGrace'] = handle_after_grace
        _med._aftergrace_fixed = True

    from ly.musicxml import lymus2musxml as _w
    def _active_tuplet_scale(src):
        sc = Fraction(1, 1)
        for td in getattr(src, 'tuplet', []) or []:
            if td.get('_skip'):
                continue
            fr = td.get('fraction')
            if fr and fr[0]:
                try:
                    sc *= Fraction(fr[1], fr[0])
                except Exception:
                    pass
        return sc

    _orig_rest = _w.ParseSource.Rest
    def Rest(self, rest):
        self.mediator._grace_mode = bool(getattr(self, 'grace_seq', False))
        self.mediator._tuplet_scale = _active_tuplet_scale(self)
        try:
            _orig_rest(self, rest)
        finally:
            self.mediator._grace_mode = False
            self.mediator._tuplet_scale = None
        self.check_tuplet()
    _w.ParseSource.Rest = Rest
    # LilyPond bar checks (|) mark real measure boundaries.  After dropping
    # secondary voices a kept voice may be rhythmically incomplete inside a
    # measure (the other voice supplied the missing beat); without honoring
    # |, python-ly keeps appending notes from the next measure until the
    # duration reaches the time signature.  Force a new measure at | when
    # the current one is short; pad_short_measures() fills the gap later.
    _orig_pipe = _w.ParseSource.PipeSymbol
    def PipeSymbol(self, barcheck):
        m = self.mediator
        if m.bar is not None and m.bar.has_music() and 0 < m.bar_dura < m.current_time:
            m.new_bar()
            m.bar_dura = type(m.bar_dura)(0)
        return _orig_pipe(self, barcheck)
    _w.ParseSource.PipeSymbol = PipeSymbol

    # A top-level \score { \context Staff = "x" { ... } } does not create a
    # part up front; notes accumulate in the fallback section and the part is
    # materialised at check_score().  A mid-piece \set Staff.midiInstrument
    # (or instrumentName/shortInstrumentName) then sees an empty score and
    # calls new_part() immediately, resetting the bar and orphaning all music
    # written so far.  Defer those part properties until check_score().
    # A mid-measure \bar (e.g. \bar "||" before the last eighth of a bar)
    # is a visual barline, not a measure boundary.  python-ly closes the
    # measure there, creating two short fragments that padding later
    # inflates into full bars and shifts all following notes.  Ignore
    # mid-measure \bar when the current bar has music but is not full yet.
    if not getattr(_med.Mediator, '_midbar_fixed', False):
        _orig_create_barline = _med.Mediator.create_barline
        def create_barline(self, bl):
            if (self.bar is not None and self.bar.has_music()
                    and 0 < self.bar_dura < self.current_time):
                return
            return _orig_create_barline(self, bl)
        _med.Mediator.create_barline = create_barline
        _med.Mediator._midbar_fixed = True

    if not getattr(_med.Mediator, '_lazy_part_init_fixed', False):
        _orig_spm = _med.Mediator.set_partmidi
        def set_partmidi(self, midi):
            if self.part is None and self.score.is_empty():
                self._pending_part_midi = midi
                return
            return _orig_spm(self, midi)
        _med.Mediator.set_partmidi = set_partmidi
        _orig_spn = _med.Mediator.set_partname
        def set_partname(self, name):
            if self.part is None and self.score.is_empty():
                self._pending_part_name = name
                return
            return _orig_spn(self, name)
        _med.Mediator.set_partname = set_partname
        _orig_spa = _med.Mediator.set_partabbr
        def set_partabbr(self, abbr):
            if self.part is None and self.score.is_empty():
                self._pending_part_abbr = abbr
                return
            return _orig_spa(self, abbr)
        _med.Mediator.set_partabbr = set_partabbr
        _orig_check_score = _med.Mediator.check_score
        def check_score(self):
            _orig_check_score(self)
            if self.part is not None:
                for attr, pend in (('midi', '_pending_part_midi'),
                                   ('name', '_pending_part_name'),
                                   ('abbr', '_pending_part_abbr')):
                    val = getattr(self, pend, None)
                    if val is not None:
                        setattr(self.part, attr, val)
                        setattr(self, pend, None)
        _med.Mediator.check_score = check_score
        _med.Mediator._lazy_part_init_fixed = True

    _orig_skip = _w.ParseSource.Skip
    def Skip(self, skip):
        self.mediator._grace_mode = bool(getattr(self, 'grace_seq', False))
        self.mediator._tuplet_scale = _active_tuplet_scale(self)
        try:
            _orig_skip(self, skip)
        finally:
            self.mediator._grace_mode = False
            self.mediator._tuplet_scale = None
        self.check_tuplet()
    _w.ParseSource.Skip = Skip
    _orig_q = _w.ParseSource.Q
    def Q(self, q):
        self.mediator._tuplet_scale = _active_tuplet_scale(self)
        try:
            return _orig_q(self, q)
        finally:
            self.mediator._tuplet_scale = None
    _w.ParseSource.Q = Q

    # Grace notes have no metric duration.  python-ly still feeds their
    # written duration into bar_dura, so a grace note sitting near the end
    # of a bar triggers new_bar() too early and pushes the following notes
    # into the next measure.  Mark grace-note parsing on the mediator and
    # ignore increase_bar_dura() calls while that flag is active.
    _orig_note = _w.ParseSource.Note
    def Note(self, note):
        self.mediator._grace_mode = bool(getattr(self, 'grace_seq', False))
        self.mediator._tuplet_scale = _active_tuplet_scale(self)
        try:
            return _orig_note(self, note)
        finally:
            self.mediator._grace_mode = False
            self.mediator._tuplet_scale = None
    _w.ParseSource.Note = Note
    if hasattr(_w.ParseSource, 'Unpitched'):
        _orig_unpitched = _w.ParseSource.Unpitched
        def Unpitched(self, unpitched):
            self.mediator._grace_mode = bool(getattr(self, 'grace_seq', False))
            self.mediator._tuplet_scale = _active_tuplet_scale(self)
            try:
                return _orig_unpitched(self, unpitched)
            finally:
                self.mediator._grace_mode = False
                self.mediator._tuplet_scale = None
        _w.ParseSource.Unpitched = Unpitched
    _orig_increase = _med.Mediator.increase_bar_dura
    def increase_bar_dura(self, duration):
        if getattr(self, '_grace_mode', False):
            return
        sc = getattr(self, '_tuplet_scale', None)
        if sc is not None and sc != 1:
            duration = (duration[0], duration[1] * sc)
        target = getattr(self, '_partial_target', None)
        if target is None:
            target = self.current_time
        self.bar_dura += duration[0] * duration[1]
        if self.bar_dura >= target:
            self.bar_dura = 0
            if getattr(self, '_partial_target', None) is not None:
                self._partial_target = None
            self.new_bar()
    _med.Mediator.increase_bar_dura = increase_bar_dura

    # \partial sets the length of the first (pickup) measure.  python-ly
    # only sets a flag when the first note's Duration is visited, which is
    # after that note already created the bar, and it never shortens the bar
    # boundary.  Mark the current empty bar as a pickup and use the partial
    # length as its threshold.
    def Partial(self, partial):
        self.pickup = False
        m = self.mediator
        try:
            L = partial.partial_length()
        except Exception:
            L = None
        if L:
            if m.bar is None:
                m.new_bar()
            if not m.bar.has_music():
                m.bar.pickup = True
                m._partial_target = L
                m.bar_dura = 0
    _w.ParseSource.Partial = Partial

    _orig_scaler = _w.ParseSource.Scaler
    def Scaler(self, scaler):
        _orig_scaler(self, scaler)
        if scaler.token == '\\scaleDurations' and self.tuplet:
            td = self.tuplet[-1]
            sc = getattr(scaler, 'scaling', 1) or 1
            try:
                from fractions import Fraction
                f = sc if isinstance(sc, Fraction) else Fraction(sc).limit_denominator(1024)
            except Exception:
                f = Fraction(1, 1)
            if self.grace_seq or f == 1:
                td['_skip'] = True
            elif f > 0:
                td['fraction'] = (f.denominator, f.numerator)
            else:
                td['_skip'] = True
    _w.ParseSource.Scaler = Scaler

    # python-ly's CreateMusicXML.tuplet_note always calls
    # change_div_duration(), which writes to self.duration.  Grace notes have
    # no <duration>; self.duration still points at the PREVIOUS note's
    # element, so a grace note inside a tuplet overwrites the previous note's
    # duration with a fractional value (e.g. 32/3).  Skip duration scaling
    # for durationless notes (grace notes) and leave the previous element
    # untouched.
    from ly.musicxml import create_musicxml as _cm
    if not getattr(_cm.CreateMusicXML, '_grace_tuplet_fixed', False):
        _orig_tuplet_note = _cm.CreateMusicXML.tuplet_note
        def tuplet_note(self, fraction, bs, ttype, nr, divs, atyp='', ntyp=''):
            cur = self.current_note
            if cur is not None and cur.find('duration') is None:
                from fractions import Fraction
                self.mult = Fraction(fraction[1], fraction[0])
                if ttype:
                    self.add_notations()
                    if atyp and ttype != 'stop':
                        self.add_tuplet_type(nr, ttype, fraction[0], atyp, fraction[1], ntyp)
                    else:
                        self.add_tuplet_type(nr, ttype)
                return
            return _orig_tuplet_note(self, fraction, bs, ttype, nr, divs, atyp, ntyp)
        _cm.CreateMusicXML.tuplet_note = tuplet_note
        _cm.CreateMusicXML._grace_tuplet_fixed = True

    # Inline duration scaling such as `c16*2/3` scales the written duration
    # (and persists via prev_duration), but python-ly only emits
    # <time-modification> for explicit \times/\tuplet/\scaleDurations.  A
    # scaled note therefore carried a triplet <duration> with no
    # time-modification, which MusicXML importers cannot interpret.  Derive
    # the time-modification ratio from the duration scaling factor.
    from ly.musicxml import xml_objs as _xo
    if not getattr(_xo.IterateXmlObjs, '_scaled_tm_fixed', False):
        _orig_gener_xml_mus = _xo.IterateXmlObjs.gener_xml_mus
        def gener_xml_mus(self, obj):
            _orig_gener_xml_mus(self, obj)
            if (isinstance(obj, _xo.BarNote)
                    or (isinstance(obj, _xo.BarRest)
                        and not getattr(obj, 'skip', False))):
                dur = getattr(obj, 'duration', None)
                if dur and len(dur) > 1 and dur[1] != 1:
                    from fractions import Fraction
                    try:
                        scaling = (dur[1] if isinstance(dur[1], Fraction)
                                   else Fraction(dur[1]))
                    except Exception:
                        scaling = Fraction(1, 1)
                    if scaling != 1:
                        note = getattr(self.musxml, 'current_note', None)
                        if note is not None and note.find('duration') is not None:
                            tm = self.musxml.get_time_modify()
                            ratio = (scaling.denominator, scaling.numerator)
                            if tm is None:
                                self.musxml.add_time_modify(ratio)
                            else:
                                self.musxml.adjust_time_modify(tm, ratio)
        _xo.IterateXmlObjs.gener_xml_mus = gener_xml_mus
        _xo.IterateXmlObjs._scaled_tm_fixed = True

    if not getattr(_cm.CreateMusicXML, '_pickup_implicit_fixed', False):
        _orig_create_measure = _cm.CreateMusicXML.create_measure
        def create_measure(self, pickup=False, **bar_attrs):
            _orig_create_measure(self, pickup=pickup, **bar_attrs)
            # Mark any pickup/anacrusis measure (including mid-piece \partial)
            # implicit so pad_short_measures() does not pad it with silence.
            if pickup and getattr(self, 'current_bar', None) is not None:
                self.current_bar.set('implicit', 'yes')
            return None
        _cm.CreateMusicXML.create_measure = create_measure
        _cm.CreateMusicXML._pickup_implicit_fixed = True

    _orig_check_tuplet = _w.ParseSource.check_tuplet
    def check_tuplet(self):
        if self.tuplet and any(td.get('_skip') for td in self.tuplet):
            saved = self.tuplet
            self.tuplet = [td for td in saved if not td.get('_skip')]
            try:
                return _orig_check_tuplet(self)
            finally:
                self.tuplet = saved
        return _orig_check_tuplet(self)
    _w.ParseSource.check_tuplet = check_tuplet

    _orig_string = _w.ParseSource.String
    def String(self, string):
        _orig_string(self, string)
        if self.mark:
            self.mark = False
    _w.ParseSource.String = String

    _orig_markup = _w.ParseSource.Markup
    def Markup(self, markup):
        _orig_markup(self, markup)
        if self.mark:
            self.mark = False
    _w.ParseSource.Markup = Markup

    _orig_schemeitem = _w.ParseSource.SchemeItem
    def SchemeItem(self, item):
        if self.mark and not str(item.token).isdigit():
            self.mark = False
            return
        return _orig_schemeitem(self, item)
    _w.ParseSource.SchemeItem = SchemeItem

    # Assignment: python-ly leaves `val` unbound for unhandled value types
    # (e.g. Music/Context/Override), raising UnboundLocalError.
    from ly.music import items as _items
    def Assignment(self, a):
        v = a.value()
        val = None
        if isinstance(v, _items.Markup):
            val = v.plaintext()
        elif isinstance(v, _items.String):
            val = v.value()
        elif isinstance(v, _items.Scheme):
            val = v.get_string()
            if not val:
                self.schm_assignm = a.name()
                return
        elif isinstance(v, _items.UserCommand):
            return
        else:
            return
        if self.look_behind(a, _items.With):
            if self.with_contxt in _w.group_contexts:
                self.mediator.set_by_property(a.name(), val, True)
            else:
                self.mediator.set_by_property(a.name(), val)
        else:
            self.mediator.new_header_assignment(a.name(), val)
    _w.ParseSource.Assignment = Assignment

    # set_slur: an unmatched slur stop (e.g. generated by a closing brace
    # after a break) popped an empty stack.
    def set_slur(self, nr, slur_type, phrasing=False):
        if getattr(self, 'current_note', None) is None:
            return
        if slur_type == 'stop':
            if not self.slur_stack:
                return
            slur_start = self.slur_stack.pop()
        else:
            slur_start = None
        self.current_note.set_slur(nr, slur_type, phrasing, slur_start)
        if slur_type == 'start':
            self.slur_stack.append(self.current_note.slur[-1])
    _med.Mediator.set_slur = set_slur

    _med.Mediator.new_chordbase = new_chordbase
    _med.Mediator.new_chordnote = new_chordnote
    _med.Mediator._chord_bar_fixed = True

    # LilyPond's q shorthand repeats the last chord even when single notes
    # occurred since.  python-ly's clear_chord() overwrites q_chord with an
    # empty current_chord on every single note, so q after single notes emits
    # nothing (common in \alternative branches).  Only update q_chord when
    # there actually was a chord.
    if not getattr(_med.Mediator, '_qchord_fixed', False):
        def clear_chord(self):
            if self.current_chord:
                self.q_chord = self.current_chord
            self.current_chord = []
            self.prev_chord_pitch = None
        _med.Mediator.clear_chord = clear_chord
        _med.Mediator._qchord_fixed = True

_patch_python_ly()

def _code_spans_mask(text, mask_chars=False):
    """Return a copy with comments/strings blanked (for structural scans)."""
    out = list(text)
    i = 0; n = len(text)
    while i < n:
        c = text[i]
        if c == '%':
            if i+1 < n and text[i+1] == '{':
                j = text.find('%}', i+2)
                j = n if j < 0 else j+2
                for k in range(i, j):
                    if out[k] != '\n': out[k] = ' '
                i = j
            else:
                j = text.find('\n', i)
                j = n if j < 0 else j
                for k in range(i, j): out[k] = ' '
                i = j
        elif c == '"':
            j = i+1
            while j < n:
                if text[j] == '\\': j += 2; continue
                if text[j] == '"': j += 1; break
                j += 1
            for k in range(i, j): out[k] = ' '
            i = j
        elif c == '#' and i+1 < n and text[i+1] == '"':
            j = text.find('"', i+2)
            j = n if j < 0 else j+1
            for k in range(i, j):
                if out[k] != '\n': out[k] = ' '
            i = j
        else:
            i += 1
    return ''.join(out)

def inline_includes(text, base_dir, root_dir, depth=0, seen=None):
    if depth > 20: return text
    masked = _code_spans_mask(text)
    res = []
    pos = 0
    search_pos = 0
    pat = re.compile(r'\\include(?![A-Za-z])')
    while True:
        m = pat.search(masked, search_pos)
        if not m:
            res.append(text[pos:]); break
        # parse after command
        j = m.end()
        while j < len(text) and text[j] in ' \t\r\n': j += 1
        if j < len(text) and text[j] == '"':
            k = j+1
            while k < len(text) and text[k] != '"': k += 1
            if k < len(text):
                fname = text[j+1:k]
                cand = None
                for d in (base_dir, root_dir, os.path.dirname(base_dir)):
                    p = os.path.normpath(os.path.join(d, fname))
                    if os.path.isfile(p): cand = p; break
                if cand and (seen is None or (cand, depth) not in seen):
                    if seen is not None: seen.add((cand, depth))
                    raw = open(cand, encoding='utf-8', errors='ignore').read()
                    inc = inline_includes(raw, os.path.dirname(cand), root_dir, depth+1, seen)
                    res.append(text[pos:m.start()])
                    res.append(inc)
                    pos = k+1
                    search_pos = k+1
                    continue
        elif j < len(text) and text[j] == '#':
            mm = re.match(r'#\s*\(\s*string-append\b([^)]*)\)', text[j:])
            if mm:
                env = {}
                for am in re.finditer(r'(?m)^[ \t]*([A-Za-z][A-Za-z0-9_-]*)[ \t]*=[ \t]*"([^"]*)"', text[:m.start()]):
                    env[am.group(1)] = am.group(2)
                parts = []
                ok = True
                for tok in re.findall(r'"((?:\\.|[^"\\])*)"|([^\s()]+)', mm.group(1)):
                    if tok[0] or tok[1]:
                        val = tok[0] if tok[0] else env.get(tok[1])
                        if val is None:
                            ok = False; break
                        parts.append(val)
                if ok and parts:
                    fname = ''.join(parts)
                    cand = None
                    for d in (base_dir, root_dir, os.path.dirname(base_dir)):
                        p = os.path.normpath(os.path.join(d, fname))
                        if os.path.isfile(p): cand = p; break
                    if cand and (seen is None or (cand, depth) not in seen):
                        if seen is not None: seen.add((cand, depth))
                        raw = open(cand, encoding='utf-8', errors='ignore').read()
                        inc = inline_includes(raw, os.path.dirname(cand), root_dir, depth+1, seen)
                        res.append(text[pos:m.start()])
                        res.append(inc)
                        pos = mm.end() + j
                        search_pos = pos
                        continue
        search_pos = m.end()
    return ''.join(res)

def find_matching_brace(text, open_idx, masked=None):
    if masked is None: masked = _code_spans_mask(text)
    depth = 0
    for i in range(open_idx, len(text)):
        c = masked[i]
        if c == '{': depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0: return i
    return -1

def unwrap_books(text):
    while True:
        masked = _code_spans_mask(text)
        m = None
        for mm in re.finditer(r'\\(bookpart|book)(?![A-Za-z])', masked):
            j = mm.end()
            while j < len(text) and text[j] in ' \t\r\n': j += 1
            if j < len(text) and text[j] == '{':
                m = (mm.start(), j); break
        if not m: return text
        end = find_matching_brace(text, m[1], masked)
        if end < 0: return text
        inner = text[m[1]+1:end]
        text = text[:m[0]] + inner + text[end+1:]

def top_scores(text):
    masked = _code_spans_mask(text)
    spans = []
    depth = 0
    i = 0; n = len(text)
    while i < n:
        c = masked[i]
        if c == '{': depth += 1; i += 1; continue
        if c == '}': depth -= 1; i += 1; continue
        if depth == 0 and masked.startswith('\\score', i) and not (i+6 < n and masked[i+6].isalpha()):
            j = i+6
            while j < n and text[j] in ' \t\r\n': j += 1
            if j < n and text[j] == '{':
                end = find_matching_brace(text, j, masked)
                if end > 0:
                    spans.append((i, end+1))
                    i = end+1
                    continue
        i += 1
    return spans

def blank_span(s, a, b):
    return s[:a] + ''.join('\n' if ch == '\n' else ' ' for ch in s[a:b]) + s[b:]

def split_sources(flat):
    unwrapped = unwrap_books(flat)
    spans = top_scores(unwrapped)
    out = []
    for idx, (a, b) in enumerate(spans):
        src = unwrapped[:b]
        for (aa, bb) in reversed(spans[:idx]):
            src = blank_span(src, aa, bb)
        out.append((idx, src, unwrapped[a:b]))
    return out, spans, unwrapped

def has_midi(block):
    return bool(re.search(r'\\midi\b|\\include\s+\\[A-Za-z]*midi', block))

_GOOD_SCORE_KEYS = ('solo', 'principal', 'principale')
_BAD_SCORE_KEYS = ('clarinet', 'clarinetti', 'clarinette', 'fagott', 'bassoon',
                   'corno', 'corni', 'horn', 'tromba', 'trombe', 'trumpet',
                   'timpan', 'flaut', 'flauto', 'flute', 'oboe', 'viola',
                   'violoncello', 'violoncelle', 'cello', 'basso', 'contrab',
                   'piano', 'organ', 'cembalo', 'arpa', 'harp')
_STRUCT_SCORE_CMDS = {'set', 'override', 'revert', 'transposition', 'transpose',
                      'clef', 'key', 'time', 'partial', 'tempo', 'relative',
                      'fixed', 'once', 'mark', 'bar', 'midiInstrument'}

def _match_simul_m(text, masked, i):
    """Given text[i:i+2] == '<<', return end index just past matching '>>'."""
    depth = 0
    k = i
    n = len(text)
    while k < n:
        if masked.startswith('<<', k):
            depth += 1; k += 2
        elif masked.startswith('>>', k):
            depth -= 1; k += 2
            if depth == 0:
                return k
        elif masked[k] == '{':
            k = _match_brace_m(text, masked, k)
        else:
            k += 1
    return n

def _strip_markup(s):
    r"""Blank out \markup { ... } blocks so their commands are not mistaken
    for music variables."""
    out = list(s)
    for m in re.finditer(r'\\markup\b', s):
        j = m.end()
        while j < len(s) and s[j].isspace(): j += 1
        if j < len(s) and s[j] == '{':
            end = _match_brace_m(s, _code_spans_mask(s), j)
            for k in range(m.start(), end):
                if out[k] != '\n': out[k] = ' '
        else:
            # \markup "..." already blanked by comments/strings mask
            pass
    return ''.join(out)

def _skip_with_blocks(text, masked, j):
    n = len(text)
    j = _skip_ws(text, j)
    while j < n and text.startswith('\\with', j):
        j += 5
        j = _skip_ws(text, j)
        if j < n and text[j] == '{':
            j = _match_brace_m(text, masked, j)
        elif j < n and text[j] == '\\':
            _, j = _read_cmd(text, j)
        j = _skip_ws(text, j)
    return j


def _parse_context_head(text, masked, i):
    """Parse \\new/\\context <Type> [= "name"] [\\with { ... }] and return
    (ctype, name, body_start, body_end)."""
    cmd, j = _read_cmd(text, i)
    j = _skip_ws(text, j)
    tok, j = _read_token(text, j)
    ctype = tok.strip('"')
    name = ''
    j = _skip_ws(text, j)
    if j < len(text) and text[j] == '=':
        j = _skip_ws(text, j+1)
        if j < len(text) and text[j] == '\\':
            c2, j2 = _read_cmd(text, j)
            name = '\\' + c2
            j = j2
        else:
            tok2, j = _read_token(text, j)
            name = tok2.strip('"')
    j = _skip_with_blocks(text, masked, j)
    bend = parse_one_span(text, masked, j)
    return ctype, name, j, bend


def _search_summary(text, vars, depth=0, seen=None):
    if seen is None:
        seen = set()
    parts = [text]
    for cmd in set(re.findall(r'\\([A-Za-z][A-Za-z0-9_-]*)', _strip_markup(text))):
        parts.append(cmd)
        if depth < 3 and cmd in vars and cmd not in seen:
            parts.append(_search_summary(vars[cmd], vars, depth+1, seen | {cmd}))
    return ' '.join(parts)


def _has_staff_tokens(text, vars, depth=0):
    if depth > 5:
        return False
    resolved = _resolve_vars(text, vars, depth=3)
    return bool(re.search(
        r'\\(?:new|context)\s+(?:Staff|StaffGroup|ChoirStaff|PianoStaff|GrandStaff)\b',
        _strip_markup(resolved)))


def _split_top_items(text, masked, start, end):
    out = []
    i = start
    while i < end:
        i = _skip_ws(text, i)
        if i >= end:
            break
        if masked.startswith('\\\\', i):
            i += 2
            continue
        if masked.startswith('>>', i):
            break
        j = parse_one_span(text, masked, i)
        if j <= i:
            j = i + 1
        out.append((i, min(j, end)))
        i = min(j, end)
    return out


def _collect_candidates_expr(expr, vars, depth=0, seen=None, inherited=''):
    """Return (parts, candidates, has_staff) for a music expression.

    A candidate is {'expr': <replacement expression>, 'search': <text used
    for scoring>}.
    """
    if seen is None:
        seen = set()
    if depth > 12:
        return 0, [], False
    expr = expr.strip()
    if not expr:
        return 0, [], False
    masked = _code_spans_mask(expr)
    if expr.startswith('<<'):
        end = _match_simul_m(expr, masked, 0)
        parts = 0; cands = []; hs = False
        for (a, b) in _split_top_items(expr, masked, 2, end-2):
            p, c, h = _collect_candidates_expr(expr[a:b], vars, depth+1, seen, inherited)
            parts += p; cands.extend(c); hs = hs or h
        return parts, cands, hs
    if expr.startswith('{'):
        end = _match_brace_m(expr, masked, 0)
        inner = expr[1:end-1]
        if _has_staff_tokens(inner, vars):
            parts = 0; cands = []; hs = False
            for (a, b) in _split_top_items(inner, masked, 1, end-1):
                p, c, h = _collect_candidates_expr(inner[a-1:b-1], vars, depth+1, seen, inherited)
                parts += p; cands.extend(c); hs = hs or h
            if cands or hs:
                return parts, cands, hs
        search = expr + ' ' + inherited + ' ' + _search_summary(expr, vars, 0, seen)
        return 1, [{'expr': expr, 'search': search}], False
    if expr.startswith('<'):
        search = expr + ' ' + inherited + ' ' + _search_summary(expr, vars, 0, seen)
        return 1, [{'expr': expr, 'search': search}], False
    if expr.startswith('\\'):
        cmd, j = _read_cmd(expr, 0)
        if cmd in ('new', 'context'):
            ctype, name, bstart, bend = _parse_context_head(expr, masked, 0)
            full = expr[:bend]
            body = expr[bstart:bend]
            if ctype == 'Staff':
                search = full + ' ' + inherited + ' ' + name + ' ' + _search_summary(full, vars, 0, seen)
                return 1, [{'expr': full, 'search': search}], True
            if ctype in ('StaffGroup', 'ChoirStaff', 'PianoStaff', 'GrandStaff'):
                inh = inherited + ' ' + name + (' piano' if ctype in ('PianoStaff', 'GrandStaff') else '')
                p, c, h = _collect_candidates_expr(body, vars, depth+1, seen, inh)
                if c:
                    for cc in c:
                        cc['search'] = cc['search'] + ' ' + inh
                    return p, c, True
                return p, c, False
            # Other context (Voice, etc.): recurse into its body, preserving
            # the wrapper expression when a single candidate comes back.
            if _has_staff_tokens(body, vars):
                p, c, h = _collect_candidates_expr(body, vars, depth+1, seen, inherited)
                if p == 1 and len(c) == 1 and len(full) < 4000:
                    c[0]['expr'] = full
                return p, c, h
            if _has_notes(body) or body.lstrip().startswith('\\'):
                search = full + ' ' + inherited + ' ' + name + ' ' + _search_summary(full, vars, 0, seen)
                return 1, [{'expr': full, 'search': search}], False
            return 0, [], False
        if cmd in ('unfoldRepeats', 'removeWithTag', 'keepWithTag'):
            j2 = j
            if cmd in ('removeWithTag', 'keepWithTag'):
                j2 = _skip_ws(expr, j2)
                _, j2 = _read_token(expr, j2)
            j2 = _skip_ws(expr, j2)
            inner_end = parse_one_span(expr, masked, j2)
            inner = expr[j2:inner_end]
            p, c, h = _collect_candidates_expr(inner, vars, depth+1, seen, inherited)
            if len(c) == 1 and p == 1:
                # Keep the original wrapper for the chosen expression.
                raw = expr[:expr.find('\\midi')] if '\\midi' in expr else expr
                # Trim any trailing whitespace; expr is one item already.
                c[0]['expr'] = expr[:max(inner_end, len(expr))]
            return p, c, h
        if cmd in ('set', 'override', 'revert', 'unset', 'once', 'hide', 'omit',
                   'clef', 'key', 'time', 'partial', 'tempo', 'mark', 'bar',
                   'transpose', 'relative', 'fixed', 'midiInstrument',
                   'layout', 'midi', 'header', 'paper', 'version', 'include',
                   'language', 'pointAndClickOff', 'pointAndClickOn', 'default'):
            return 0, [], False
        # Variable reference (or single-command music).
        if cmd in vars and cmd not in seen:
            body = vars[cmd]
            p, c, h = _collect_candidates_expr(body, vars, depth+1, seen | {cmd}, inherited)
            if h:
                if p == 1 and len(c) == 1:
                    c[0]['expr'] = expr
                    c[0]['search'] = cmd + ' ' + c[0]['search']
                else:
                    for cc in c:
                        cc['search'] = cmd + ' ' + cc['search']
                return p, c, True
            search = expr + ' ' + inherited + ' ' + cmd + ' ' + _search_summary(body, vars, 0, seen | {cmd})
            return 1, [{'expr': expr, 'search': search}], False
        search = expr + ' ' + inherited + ' ' + cmd + ' ' + _search_summary(expr, vars, 0, seen)
        if _has_notes(expr):
            return 1, [{'expr': expr, 'search': search}], False
        return 0, [], False
    # Bare token: ignore structural tokens, treat note/rest groups as music.
    if _has_notes(expr):
        search = expr + ' ' + inherited
        return 1, [{'expr': expr, 'search': search}], False
    return 0, [], False


def _staff_score(search):
    low = search.lower()
    score = 0
    if any(k in low for k in _GOOD_SCORE_KEYS):
        score += 60
    if 'solo' in low:
        score += 20
    if any(k in low for k in ('violin', 'violino', 'violon', 'violine')):
        score += 18
    if re.search(r'(violino?|violin)\s*(i|1|one)\b', low) or 'violinoone' in low or 'violin1' in low:
        score += 8
    if re.search(r'(violino?|violin)\s*(ii|2|two)\b', low) or 'violinotwo' in low or 'violintwo' in low:
        score -= 10
    if 'violino a' in low or 'violino a' in low.replace('_', ' ') or 'violina' in low:
        score += 3
    if 'violino b' in low or 'violinb' in low:
        score -= 2
    bad_re = r'(?<![a-z])(?:' + '|'.join(re.escape(k) for k in _BAD_SCORE_KEYS) + r')'
    if re.search(bad_re, low):
        score -= 35
    if 'piano' in low or 'organo' in low or 'cembalo' in low:
        score -= 20
    return score


def _pick_score_staff(block, vars=None):
    """For a full score with multiple Staves, return the best single-staff
    replacement expression (solo/principal/first violin) or None."""
    if vars is None:
        vars = {}
    masked = _code_spans_mask(block)
    m = re.search(r'\\score\b', _strip_markup(masked))
    if not m:
        return None
    j = _skip_ws(block, m.end())
    if j >= len(block) or block[j] != '{':
        return None
    end = _match_brace_m(block, masked, j)
    inner_start, inner_end = j+1, end-1
    parts_total = 0
    cands = []
    for (a, b) in _split_top_items(block, masked, inner_start, inner_end):
        item = block[a:b].strip()
        if not item:
            continue
        # Skip trailing score directives if parse_one_span left them.
        if re.match(r'\\(midi|layout|header|paper|version|include|language)\b', item):
            continue
        p, c, h = _collect_candidates_expr(item, vars, 0, set(), '')
        if h or p:
            parts_total += p
            cands.extend(c)
    if parts_total <= 1 and len(cands) <= 1:
        return None
    if not cands:
        return None
    scored = [(_staff_score(c.get('search', '')), i, c) for i, c in enumerate(cands)]
    scored.sort(key=lambda t: (-t[0], t[1]))
    chosen = scored[0][2]
    # A full score often separates a silent \global staff (only skips/rests)
    # that carries the shared \time / \key / \partial.  Dropping it loses
    # the meter/key, so fold its leading directives into the kept staff.
    dirs = []
    for c in cands:
        if c is chosen:
            continue
        res = _resolve_vars(c.get('expr', ''), vars)
        if not _has_notes(res):
            dirs.extend(_leading_directives(res))
    if dirs:
        return _inject_directives_into_expr(chosen['expr'], dirs, vars)
    return chosen['expr']


def _inject_directives_into_expr(expr, dirs, vars):
    """Insert leading directives (\\time, \\key, \\partial) into a score
    expression, adding only those not already present."""
    if not dirs:
        return expr
    t = expr.strip()
    masked = _code_spans_mask(t)
    present = {k for k, _ in _leading_directives(_resolve_vars(t, vars))}
    seen = set(present)
    add = []
    for k, d in dirs:
        if k in seen:
            continue
        seen.add(k)
        add.append(d)
    if not add:
        return expr
    prefix = ' '.join(add)
    pos = _insert_pos_in_music(t)
    if pos is not None:
        return t[:pos] + ' ' + prefix + ' ' + t[pos:]
    if t.startswith('\\'):
        cmd, j = _read_cmd(t, 0)
        if cmd in ('new', 'context'):
            try:
                ctype, name, bstart, bend = _parse_context_head(t, masked, 0)
                body = t[bstart:bend].strip()
                if body.startswith('\\'):
                    return (t[:bstart] + '{ ' + prefix + ' ' + body + ' }'
                            + t[bend:])
            except Exception:
                pass
    return prefix + ' ' + t


def reduce_full_scores(text):
    """Replace orchestral full-score blocks (multiple Staves / StaffGroup) by a
    single-staff score of the solo/principal violin expression."""
    spans = top_scores(text)
    if not spans:
        return text
    out = list(text)
    for (a, b) in reversed(spans):
        vars = _build_vars(text[:a])
        block = text[a:b]
        expr = _pick_score_staff(block, vars)
        if expr:
            if ('\\unfoldRepeats' in _strip_markup(block)
                    and not expr.lstrip().startswith('\\unfoldRepeats')):
                expr = '\\unfoldRepeats ' + expr.lstrip()
            midi_part = ' \\midi { }' if has_midi(block) else ''
            repl = '\\score { ' + expr.strip() + midi_part + ' }'
            out[a:b] = list(repl)
    return ''.join(out)


def strip_paper_blocks(text):
    """Blank top-level \\paper { ... } blocks; some Mutopia paper markup
    confuses python-ly's parser and drops the whole score."""
    masked = _code_spans_mask(text)
    spans = []
    for m in re.finditer(r'\\paper\b', masked):
        j = _skip_ws(text, m.end())
        if j < len(text) and text[j] == '{':
            end = _match_brace_m(text, masked, j)
            spans.append((m.start(), end))
    if not spans:
        return text
    out = list(text)
    for a, b in spans:
        for k in range(a, b):
            if out[k] != '\n':
                out[k] = ' '
    return ''.join(out)


def _expand_group_vars(s, vars, depth=0, seen=None):
    if depth > 5:
        return s
    if seen is None:
        seen = set()
    masked = _code_spans_mask(s)
    out = []
    i = 0; n = len(s)
    while i < n:
        if masked[i] == '\\':
            cmd, j = _read_cmd(s, i)
            if cmd in vars and cmd not in seen:
                val = vars[cmd].strip()
                if val.startswith('<<'):
                    out.append(' ' + _expand_group_vars(val, vars, depth+1, seen | {cmd}) + ' ')
                    i = j; continue
            out.append(s[i:j]); i = j
        else:
            out.append(s[i]); i += 1
    return ''.join(out)


def expand_score_top_vars(text):
    """Inline score variable references (and nested simultaneous-valued
    variables); python-ly fails to substitute inner variables in some of
    those forms."""
    spans = top_scores(text)
    if not spans:
        return text
    out = list(text)
    for (a, b) in reversed(spans):
        vars = _build_vars(text[:a])
        block = text[a:b]
        masked = _code_spans_mask(block)
        m = re.search(r'\\score\b', _strip_markup(masked))
        if not m:
            continue
        j = _skip_ws(block, m.end())
        if j >= len(block) or block[j] != '{':
            continue
        end = _match_brace_m(block, masked, j)
        items = _split_top_items(block, masked, j+1, end-1)
        # Replace direct top-level variable references with their values.
        pieces = []
        pos = 0
        for (ia, ib) in items:
            item = block[ia:ib]
            st = item.strip()
            mm = re.match(r'^\\([A-Za-z][A-Za-z0-9_-]*)$', st)
            if mm and mm.group(1) in vars:
                val = vars[mm.group(1)].strip()
                if val and val != st:
                    s0 = block.find(st, ia, ib)
                    pieces.append(block[pos:s0])
                    pieces.append(val)
                    pos = s0 + len(st)
        pieces.append(block[pos:])
        newblock = ''.join(pieces)
        newblock = _expand_group_vars(newblock, vars)
        if newblock != block:
            out[a:b] = list(newblock)
    return ''.join(out)


def pad_short_measures(xml_obj):
    """Pad measures shorter than their time signature with a <forward> gap.

    Dropping counter-voices (or honoring | on an isolated voice) leaves
    measures whose remaining time was carried by another voice.  MusicXML
    measures should still span a full bar so downstream readers keep the
    beat grid aligned.
    """
    root = getattr(xml_obj, 'root', xml_obj)
    if root is None:
        return
    div = None
    beats = 4
    beat_type = 4
    for part in root.iter('part'):
        cur_div = div
        cur_beats, cur_btype = beats, beat_type
        for measure in part.findall('measure'):
            for attr in measure.findall('attributes'):
                d = attr.find('divisions')
                if d is not None and d.text:
                    try: cur_div = int(d.text)
                    except Exception: pass
                t = attr.find('time')
                if t is not None:
                    b = t.find('beats'); bt = t.find('beat-type')
                    if b is not None and b.text:
                        try: cur_beats = int(b.text)
                        except Exception: pass
                    if bt is not None and bt.text:
                        try: cur_btype = int(bt.text)
                        except Exception: pass
            if cur_div is None or str(measure.get('number', '')) == '0' \
                    or measure.get('implicit') == 'yes':
                continue
            cursor = 0
            maxpos = 0
            for ch in list(measure):
                if ch.tag == 'note':
                    if ch.find('grace') is not None or ch.find('chord') is not None:
                        continue
                    dd = ch.find('duration')
                    if dd is not None and dd.text:
                        try:
                            cursor += int(dd.text)
                            if cursor > maxpos: maxpos = cursor
                        except Exception:
                            pass
                elif ch.tag == 'forward':
                    dd = ch.find('duration')
                    if dd is not None and dd.text:
                        try:
                            cursor += int(dd.text)
                            if cursor > maxpos: maxpos = cursor
                        except Exception:
                            pass
                elif ch.tag == 'backup':
                    dd = ch.find('duration')
                    if dd is not None and dd.text:
                        try: cursor -= int(dd.text)
                        except Exception:
                            pass
            expected = Fraction(cur_div * cur_beats * 4, cur_btype)
            if expected.denominator != 1:
                expected = int(round(float(expected)))
            else:
                expected = expected.numerator
            if maxpos > 0 and maxpos < expected:
                rem = expected - maxpos
                try:
                    from lxml import etree as _et
                except Exception:
                    import xml.etree.ElementTree as _et
                fwd = _et.Element('forward')
                dur = _et.SubElement(fwd, 'duration')
                dur.text = str(rem)
                # Insert before trailing barline(s) only; a repeat barline
                # may sit at the start of the measure (python-ly new_repeat),
                # so don't stop at the first barline.
                mlist = list(measure)
                idx = len(mlist)
                while idx > 0 and mlist[idx-1].tag == 'barline':
                    idx -= 1
                measure.insert(idx, fwd)
    return root


def _dedupe_unison_chords(root):
    """Drop duplicate pitch members inside a chord (e.g. <d d'> unison
    double-stops) so the output matches LilyPond's MIDI note count."""
    for part in root.findall('part'):
        for measure in part.findall('measure'):
            group = set()
            for n in list(measure):
                if n.tag == 'note':
                    if n.find('grace') is not None:
                        continue
                    p = n.find('pitch')
                    if p is None:
                        if n.find('chord') is None:
                            group = set()
                        continue
                    key = (p.findtext('step'), p.findtext('alter'),
                           p.findtext('octave'))
                    if n.find('chord') is None:
                        group = {key}
                    elif key in group:
                        measure.remove(n)
                    else:
                        group.add(key)
                elif n.tag in ('backup', 'forward'):
                    group = set()


def _move_grace_ties(root):
    """A tie written before an \\afterGrace grace block is emitted by
    python-ly as tie stop on the grace note; move the stop to the next
    normal note so the tie joins the main note with its continuation."""
    for part in root.findall('part'):
        pending = False
        for measure in part.findall('measure'):
            for n in list(measure):
                if n.tag != 'note':
                    continue
                is_grace = n.find('grace') is not None
                tie_stops = [t for t in n.findall('tie')
                             if t.get('type') == 'stop']
                if is_grace:
                    if tie_stops:
                        for t in tie_stops:
                            n.remove(t)
                        for nt in n.findall('notations'):
                            for td in list(nt.findall('tied')):
                                if td.get('type') == 'stop':
                                    nt.remove(td)
                        pending = True
                    continue
                if pending:
                    ne = ET.Element('tie', {'type': 'stop'})
                    voice = n.find('voice')
                    if voice is not None:
                        n.insert(list(n).index(voice), ne)
                    else:
                        n.append(ne)
                    nt = n.find('notations')
                    if nt is None:
                        nt = ET.SubElement(n, 'notations')
                    td = ET.Element('tied', {'type': 'stop'})
                    nt.insert(0, td)
                    pending = False



_LETTER_PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
_LETTER_FIFTHS = {'F': -1, 'C': 0, 'G': 1, 'D': 2, 'A': 3, 'E': 4, 'B': 5}
_SHARP_ORDER = 'FCGDAEB'
_FLAT_ORDER = 'BEADGCF'
_ALTER_NAMES = {-2: 'flat-flat', -1: 'flat', 0: 'natural',
                1: 'sharp', 2: 'double-sharp'}


def _key_default_alters(fifths):
    sharps = set(_SHARP_ORDER[:max(0, fifths)]) if fifths > 0 else set()
    flats = set(_FLAT_ORDER[:max(0, -fifths)]) if fifths < 0 else set()
    return {L: (1 if L in sharps else -1 if L in flats else 0)
            for L in 'CDEFGAB'}


def _spell_midi(midi, fifths, cur_step=None, cur_alter=0, cur_octave=0):
    """Pick an enharmonic spelling consistent with the key signature.

    Prefer the diatonic spelling of the active key, then the simplest
    accidental; for chromatic notes in sharp keys prefer sharps and in
    flat keys prefer flats.  C major keeps an unambiguous source spelling.
    """
    m_mod = midi % 12
    defaults = _key_default_alters(fifths)
    cands = []
    for L, nat in _LETTER_PC.items():
        diff = (m_mod - nat) % 12
        if diff > 6:
            diff -= 12
        if abs(diff) <= 2:
            alter = diff
            octv = (midi - nat - alter) // 12 - 1
            pos = _LETTER_FIFTHS[L] + 7 * alter
            cands.append((L, alter, octv, pos))
    if not cands:
        return cur_step, cur_alter, cur_octave

    def rank(c):
        L, alter, octv, pos = c
        diat = (alter == defaults[L])
        if fifths == 0:
            src_pen = 0
            if cur_step in _LETTER_PC and abs(cur_alter) <= 1:
                src_pen = 0 if (L == cur_step and alter == cur_alter) else 1
            return (src_pen, 0 if diat else 1, abs(alter), abs(pos), L, octv)
        tie = -pos if fifths > 0 else pos
        return (0 if diat else 1, abs(alter), tie, L, octv)

    best = min(cands, key=rank)
    return best[0], best[1], best[2]


def respell_by_key(root):
    """Re-spell every pitched note using the active key signature, then
    recompute the displayed <accidental> elements for each measure."""
    for part in root.findall('part'):
        fifths = 0
        for measure in part.findall('measure'):
            state = {}
            for el in list(measure):
                if el.tag == 'attributes':
                    k = el.find('key')
                    if k is not None:
                        f = k.findtext('fifths')
                        if f is not None:
                            try:
                                fifths = int(f)
                            except ValueError:
                                pass
                            state = {}
                    continue
                if el.tag != 'note':
                    continue
                pitch = el.find('pitch')
                if pitch is None:
                    continue
                step_el = pitch.find('step')
                if step_el is None or not step_el.text:
                    continue
                oct_el = pitch.find('octave')
                alter_el = pitch.find('alter')
                cur_step = step_el.text.strip().upper()
                cur_oct = int(oct_el.text) if oct_el is not None else 4
                cur_alter = 0
                if alter_el is not None and alter_el.text:
                    try:
                        cur_alter = int(round(float(alter_el.text)))
                    except ValueError:
                        cur_alter = 0
                midi = 12 * (cur_oct + 1) + _LETTER_PC[cur_step] + cur_alter
                step, alter, octv = _spell_midi(
                    midi, fifths, cur_step, cur_alter, cur_oct)
                # Update <pitch> when the spelling changed.
                if (step != cur_step or alter != cur_alter
                        or octv != cur_oct):
                    step_el.text = step
                    oct_el.text = str(octv)
                    if alter == 0:
                        if alter_el is not None:
                            pitch.remove(alter_el)
                    else:
                        if alter_el is None:
                            alter_el = ET.Element('alter')
                            children = list(pitch)
                            idx = children.index(oct_el)
                            pitch.insert(idx, alter_el)
                        alter_el.text = str(alter)
                # Recompute display accidental state for this measure.
                key = (step, octv)
                default = _key_default_alters(fifths)[step]
                cur_state = state.get(key, default)
                acc_el = el.find('accidental')
                if alter != cur_state:
                    name = _ALTER_NAMES.get(alter)
                    if name is not None:
                        if acc_el is None:
                            acc_el = ET.Element('accidental')
                            children = list(el)
                            tags = [c.tag for c in children]
                            ins = None
                            for stop in ('time-modification', 'stem',
                                         'notehead', 'staff', 'beam',
                                         'notations', 'lyric'):
                                if stop in tags:
                                    ins = tags.index(stop)
                                    break
                            if ins is None:
                                if 'type' in tags:
                                    ins = tags.index('type') + 1
                                    while (ins < len(children)
                                           and children[ins].tag == 'dot'):
                                        ins += 1
                                else:
                                    ins = len(children)
                            el.insert(ins, acc_el)
                        acc_el.text = name
                    state[key] = alter
                else:
                    if acc_el is not None:
                        el.remove(acc_el)
                    state[key] = alter


def to_xml_string(xml_obj):
    root = getattr(xml_obj, 'root', None)
    if root is not None:
        # Padding short measures is opt-in: it invents rests/silence that are
        # not in the source and breaks note-for-note MIDI verification.
        if os.environ.get('VIOLIN_PAD'):
            pad_short_measures(root)
        _dedupe_unison_chords(root)
        _move_grace_ties(root)
        respell_by_key(root)
        for el in root.iter():
            if el.text is not None and not isinstance(el.text, str):
                el.text = str(el.text)
            if el.tail is not None and not isinstance(el.tail, str):
                el.tail = str(el.tail)
            for k, v in list(el.attrib.items()):
                if not isinstance(v, str):
                    el.attrib[k] = str(v)
    return xml_obj.tostring().decode('utf-8')


_INLINE_SKIP_CMDS = {
    'override', 'revert', 'unset', 'set', 'clef', 'key', 'time', 'partial',
    'tempo', 'mark', 'bar', 'with', 'paper', 'header', 'layout', 'midi',
    'language', 'version', 'include', 'relative', 'fixed', 'pointAndClickOff',
    'pointAndClickOn', 'transpose',
}


def filter_tags(text):
    """Apply \\keepWithTag / \\removeWithTag to \\tag blocks.

    Mutopia files often define two parts from one tagged variable, e.g.
    violinioneI = \\keepWithTag #'violinioneI \\taggedVioliniOne.  python-ly
    ignores tags and would mix both alternatives into one part.
    """
    vars = _build_vars(text)
    tag_re = re.compile(r"#\s*'\s*([A-Za-z][A-Za-z0-9_-]*)|#\s*\"([^\"]*)\"")
    tag_var_cache = {}

    def has_tag_var(name, stack):
        if name in tag_var_cache:
            return tag_var_cache[name]
        if name in stack or name not in vars:
            return False
        body = vars[name]
        ok = bool(re.search(r'\\(?:tag|keepWithTag|removeWithTag)\b', body))
        if not ok:
            for cm in re.findall(r'\\([A-Za-z][A-Za-z0-9_-]*)', _strip_comments_strings(body)):
                if cm in vars and has_tag_var(cm, stack | {name}):
                    ok = True
                    break
        if name not in stack:
            tag_var_cache[name] = ok
        return ok

    def read_tag(s, i):
        j = _skip_ws(s, i)
        m = tag_re.match(s, j)
        if not m:
            return None, j
        tag = m.group(1) or m.group(2) or ''
        return tag, m.end()

    def process_expr(expr, keep, exclude, depth, seen):
        if depth > 10:
            return expr
        masked = _code_spans_mask(expr)
        out = []
        i = 0
        n = len(expr)
        while i < n:
            if masked[i] == '\\':
                cmd, j = _read_cmd(expr, i)
                if cmd in ('keepWithTag', 'removeWithTag'):
                    tag, j2 = read_tag(expr, j)
                    if tag is not None:
                        bstart = _skip_ws(expr, j2)
                        bend = parse_one_span(expr, masked, bstart)
                        body = expr[bstart:bend]
                        if cmd == 'keepWithTag':
                            nk = set(keep) if keep is not None else set()
                            nk.add(tag)
                            out.append(process_expr(body, nk, exclude, depth + 1, seen))
                        else:
                            ne = set(exclude)
                            ne.add(tag)
                            out.append(process_expr(body, keep, ne, depth + 1, seen))
                        i = bend
                        continue
                if cmd == 'tag':
                    tag, j2 = read_tag(expr, j)
                    if tag is not None:
                        bstart = _skip_ws(expr, j2)
                        bend = parse_one_span(expr, masked, bstart)
                        body = expr[bstart:bend]
                        drop = tag in exclude or (keep is not None and tag not in keep)
                        if drop:
                            out.append(' ')
                        else:
                            out.append(process_expr(body, keep, exclude, depth + 1, seen))
                        i = bend
                        continue
                if (keep is not None or exclude) and cmd in vars and cmd not in seen:
                    if has_tag_var(cmd, set()):
                        out.append(process_expr(vars[cmd], keep, exclude, depth + 1, seen | {cmd}))
                        i = j
                        continue
                out.append(expr[i:j])
                i = j
            else:
                out.append(expr[i])
                i += 1
        return ''.join(out)

    # Only transform keepWithTag/removeWithTag wrappers (and tag blocks that
    # are resolved inside them).  Definitions of such wrappers become plain
    # filtered music, so later pipelines need no tag support.
    if not re.search(r'\\(?:keepWithTag|removeWithTag)\b', _code_spans_mask(text)):
        return text
    masked = _code_spans_mask(text)
    out = []
    i = 0
    n = len(text)
    while i < n:
        if masked[i] == '\\':
            cmd, j = _read_cmd(text, i)
            if cmd in ('keepWithTag', 'removeWithTag'):
                tag, j2 = read_tag(text, j)
                if tag is not None:
                    bstart = _skip_ws(text, j2)
                    bend = parse_one_span(text, masked, bstart)
                    body = text[bstart:bend]
                    if cmd == 'keepWithTag':
                        out.append(process_expr(body, {tag}, set(), 0, set()))
                    else:
                        out.append(process_expr(body, None, {tag}, 0, set()))
                    i = bend
                    continue
            out.append(text[i:j])
            i = j
        else:
            out.append(text[i])
            i += 1
    return ''.join(out)


def _inline_music_vars(text):
    """Inline bare-note music variables before make_absolute().

    ly.pitch.rel2abs() only converts synthetic notes; it does not follow
    variable references.  A bare variable (defined without \\relative)
    referenced inside a \\relative block must be relativized with the
    surrounding pitch state, so inline those variable bodies first.
    Variables already wrapped in \\relative / \\fixed are left alone: their
    own definition is converted independently.

    Assignments are processed in source order so files that reuse the same
    variable name for successive movements each get the definition active at
    that point."""
    masked = _code_spans_mask(text)
    matches = list(re.finditer(
        r'(?m)(^|[;{\s])([A-Za-z][A-Za-z0-9_-]*)\s*=', masked))
    env = {}
    cache = {}

    def suitable(name):
        if name in cache:
            return cache[name]
        val = env.get(name)
        if not val:
            return False
        st = val.strip()
        if not st:
            return False
        if st.startswith('\\'):
            cmd, _ = _read_cmd(st, 0)
            if cmd in _INLINE_SKIP_CMDS and cmd not in ('relative', 'fixed'):
                cache[name] = False
                return False
        ok = _has_notes(st)
        if not ok:
            for cm in re.findall(
                    r'\\([A-Za-z][A-Za-z0-9_-]*)',
                    _strip_comments_strings(st)):
                if cm in env and cm != name and suitable(cm):
                    ok = True
                    break
        cache[name] = ok
        return ok

    def expand(s, seen, depth):
        if depth > 12:
            return s
        msk = _code_spans_mask(s)
        out = []
        i = 0
        n = len(s)
        while i < n:
            if msk[i] == '\\':
                cmd, j = _read_cmd(s, i)
                if cmd in env and cmd not in seen and suitable(cmd):
                    out.append(expand(env[cmd].strip(), seen | {cmd}, depth + 1))
                    i = j
                    continue
                out.append(s[i:j])
                i = j
            else:
                out.append(s[i])
                i += 1
        return ''.join(out)

    out = []
    pos = 0
    for m in matches:
        name_start = m.start(2)
        if name_start < pos:
            # Assignment inside a previous value span; skip.
            continue
        name = m.group(2)
        out.append(expand(text[pos:name_start], set(), 0))
        i = _skip_ws(text, m.end())
        j = parse_one_span(text, masked, i)
        val = text[i:j] if j > i else ''
        if val:
            env[name] = expand(val, {name}, 0)
            cache.pop(name, None)
        out.append(text[name_start:j])
        pos = j
    out.append(expand(text[pos:], set(), 0))
    return ''.join(out)


def unfold_repeats(text, _depth=0, force=False):
    """Expand \\repeat volta / \\repeat unfold inline so generated MusicXML
    matches LilyPond's unfolded MIDI output."""
    if _depth > 12 or '\\repeat' not in text or (not force and '\\unfoldRepeats' not in text):
        return text
    masked = _code_spans_mask(text)
    out = []
    i = 0
    n = len(text)
    while i < n:
        if masked[i] == '\\':
            cmd, j = _read_cmd(text, i)
            if cmd == 'repeat':
                k = _skip_ws(text, j)
                rtype, k2 = _read_token(text, k)
                rtype = rtype.strip('"')
                if rtype in ('volta', 'unfold'):
                    k = _skip_ws(text, k2)
                    count_tok, k = _read_token(text, k)
                    k = _skip_ws(text, k)
                    try:
                        count = int(count_tok)
                    except Exception:
                        count = 0
                    if count > 0:
                        bstart = k
                        bend = parse_one_span(text, masked, bstart)
                        body = unfold_repeats(text[bstart:bend], _depth + 1, force)
                        alts = []
                        end = bend
                        k3 = _skip_ws(text, bend)
                        if rtype == 'volta' and masked.startswith('\\alternative', k3):
                            _, aj = _read_cmd(text, k3)
                            ak = _skip_ws(text, aj)
                            if ak < n and masked[ak] == '{':
                                aend = _match_brace_m(text, masked, ak)
                                p = ak + 1
                                while p < aend - 1:
                                    p = _skip_ws(text, p)
                                    if p >= aend - 1:
                                        break
                                    pe = parse_one_span(text, masked, p)
                                    if pe <= p:
                                        break
                                    alts.append(unfold_repeats(text[p:pe], _depth + 1, force))
                                    p = pe
                                end = aend
                        parts = []
                        for it in range(count):
                            parts.append(body)
                            if alts:
                                parts.append(alts[min(it, len(alts) - 1)])
                        out.append(' '.join(parts))
                        i = end
                        continue
        out.append(text[i])
        i += 1
    return ''.join(out)


def _current_ly_language():
    """Return the pitch-name language selected by the source, defaulting to
    LilyPond's standard Nederlands."""
    m = re.search(r'\\(?:language|include)\s+"([A-Za-z_]+)', _LY_LANG_PREFIX)
    if not m:
        return 'nederlands'
    name = m.group(1)
    return name if name != 'francais' else 'nederlands'


def _parse_ly_pitch(tok, lang):
    """Parse a single LilyPond pitch token into an ly.pitch.Pitch."""
    import ly.pitch
    tok = tok.strip()
    if not tok:
        return None
    octave = tok.count("'") - tok.count(",")
    base = tok.replace("'", '').replace(',', '')
    got = ly.pitch.pitchReader(lang)(base)
    if not got:
        return None
    note, alter = got
    return ly.pitch.Pitch(note=note, alter=alter, octave=octave)


def _apply_transpose(text):
    """Resolve \transpose commands before make_absolute().

    python-ly's MusicXML writer ignores \transpose, so notes inside such
    blocks are written at their written pitch instead of sounding pitch
    (e.g. 2116, where violin sounds an octave higher).  Use python-ly's own
    Transposer on each block's music expression and drop the wrapper."""
    if '\\transpose' not in text:
        return text
    try:
        import ly.document, ly.pitch.transpose
    except Exception:
        return text
    lang = _current_ly_language()
    for _ in range(64):
        masked = _code_spans_mask(text)
        m = re.search(r'\\transpose(?![A-Za-z])', masked)
        if not m:
            break
        j = _skip_ws(text, m.end())
        from_tok, j = _read_token(text, j)
        j = _skip_ws(text, j)
        to_tok, j = _read_token(text, j)
        bstart = _skip_ws(text, j)
        bend = parse_one_span(text, masked, bstart)
        fr = _parse_ly_pitch(from_tok, lang)
        to = _parse_ly_pitch(to_tok, lang)
        if fr is None or to is None or bstart >= len(text):
            # Cannot interpret this command; leave it for the tokenizer.
            break
        body = text[bstart:bend]
        try:
            doc = ly.document.Document(body)
            transposer = ly.pitch.transpose.Transposer(fr, to)
            ly.pitch.transpose.transpose(
                ly.document.Cursor(doc), transposer, language=lang,
                relative_first_pitch_absolute=True)
            new_body = doc.plaintext()
        except Exception:
            break
        text = text[:m.start()] + new_body + text[bend:]
    return text


def make_absolute(text):
    """Convert all \\relative music to absolute pitches before dropping
    voices.  Relative octave state depends on every parsed note, including
    counter-voices that simplify_simultaneous() later removes; doing the
    conversion first keeps the kept voice's later octaves correct."""
    try:
        import ly.document, ly.pitch.rel2abs
        doc = ly.document.Document(text)
        ly.pitch.rel2abs.rel2abs(ly.document.Cursor(doc))
        return doc.plaintext()
    except Exception:
        return text


_POST_EVENT_WORDS = None

def _space_post_event_directions(text):
    """python-ly's lexer combines a trailing `_`/`^` with the preceding
    post-event command (e.g. `f\\trill_(` loses the articulation because
    `\\trill_` is not recognized).  Insert a space before `_`/`^` after
    known articulation/ornament/script commands so both survive parsing.
    """
    global _POST_EVENT_WORDS
    if _POST_EVENT_WORDS is None:
        import ly.words as _w
        words = set()
        for name in ('articulations', 'ornaments', 'fermatas',
                     'instrument_scripts', 'repeat_scripts',
                     'ancient_scripts'):
            words.update(getattr(_w, name, ()))
        _POST_EVENT_WORDS = words
    masked = _code_spans_mask(text)
    out = []
    last = 0
    for m in re.finditer(r'\\([A-Za-z][A-Za-z0-9-]*)(?=[_^])', masked):
        if m.group(1) not in _POST_EVENT_WORDS:
            continue
        pos = m.end()
        out.append(text[last:pos])
        out.append(' ')
        last = pos
    out.append(text[last:])
    return ''.join(out)


def _strip_tempo_commands(text):
    """Remove \\tempo commands before python-ly parsing.

    python-ly's ParseTempo parser keeps consuming tokens after the tempo
    designation and swallows the duration of a following chord, turning
    <g' es''>4 into a stray note.  Tempo markings carry no written pitches
    or durations, so drop the command and its arguments.
    """
    masked = _code_spans_mask(text)
    out = []
    last = 0
    for m in re.finditer(r'\\tempo(?![A-Za-z])', masked):
        if m.start() < last:
            continue
        end = m.end()
        while True:
            k = _skip_ws(text, end)
            if k >= len(text):
                end = k
                break
            c = text[k]
            if c == '"':
                end = _literal_end(text, k)
                continue
            if masked.startswith('\\markup', k):
                _, j = _read_cmd(text, k)
                j = _skip_ws(text, j)
                end = parse_one_span(text, masked, j)
                continue
            mm = re.match(r'\d+\.*|\d*\.\d+|[-~=]', text[k:])
            if mm:
                end = k + len(mm.group(0))
                continue
            break
        out.append(text[last:m.start()])
        seg = text[m.start():end]
        out.append('\n' * seg.count('\n'))
        last = end
    out.append(text[last:])
    return ''.join(out)


def _drop_unsupported_commands(text):
    """Remove layout-only commands that python-ly does not know and would
    otherwise consume their argument as a stray note (e.g. \\tupletSpan 4).
    """
    masked = _code_spans_mask(text)
    out = []
    last = 0
    for m in re.finditer(r'\\tupletSpan(?=\s|\\|$)', masked):
        # Match the duration/token argument that follows the command.
        k = m.end()
        while k < len(text) and text[k].isspace():
            k += 1
        if k < len(text) and text[k] == '"':
            end = _literal_end(text, k)
        else:
            m2 = re.match(r'(?:\\?[A-Za-z0-9_.\'\-]+|#\([^)]*\))', text[k:])
            end = k + len(m2.group(0)) if m2 else k
        out.append(text[last:m.start()])
        last = end
    # Layout-only break commands carry no musical timing and are unknown to
    # python-ly, which can leak them into the next event.
    out.append(text[last:])
    text = ''.join(out)
    masked = _code_spans_mask(text)
    out = []
    last = 0
    for m in re.finditer(
            r'\\(?:noBreak|allowBreak|noPageBreak|allowPageBreak|'
            r'pageBreak|break)(?![A-Za-z])', masked):
        out.append(text[last:m.start()])
        last = m.end()
    out.append(text[last:])
    return _strip_tempo_commands(''.join(out))


def _extract_score_instrument_names(text):
    """Return instrumentName labels for each top-level \\score in text."""
    names = []
    for (a, b) in top_scores(text):
        seg = text[a:b]
        m = re.search(r'Staff\.instrumentName\s*=\s*(.+)', seg)
        if not m:
            names.append('')
            continue
        line = m.group(1).split('\n', 1)[0]
        quoted = re.findall(r'"([^"]*)"', line)
        if quoted:
            name = ' '.join(q.strip() for q in quoted if q.strip())
        else:
            name = re.sub(r'\\[A-Za-z]+', ' ', line)
            name = re.sub(r'[{}]', ' ', name)
            name = ' '.join(name.split())
        names.append(name)
    return names


def _attach_score_instrument_markers(text, names):
    """Insert invisible instrumentName markers inside each \\score block."""
    spans = top_scores(text)
    if len(spans) != len(names) or not any(names):
        return text
    out = []
    pos = 0
    for (a, b), name in zip(spans, names):
        seg = text[a:b]
        out.append(text[pos:a])
        if name:
            brace = seg.find('{')
            if brace >= 0:
                seg = (seg[:brace+1] + '\n% VIOLIN_INSTRUMENT: ' + name
                       + '\n' + seg[brace+1:])
        out.append(seg)
        pos = b
    out.append(text[pos:])
    return ''.join(out)

def convert_main(main, root_dir, verbose=False, force_unfold=False):
    raw = open(main, encoding='utf-8', errors='ignore').read()
    flat = inline_includes(raw, os.path.dirname(main), root_dir)
    flat = strip_comments(flat)
    flat = _drop_unsupported_commands(flat)
    flat = unwrap_books(flat)
    flat = strip_paper_blocks(flat)
    flat = reduce_full_scores(flat)
    flat = expand_score_top_vars(flat)
    flat = collapse_aliases(flat)
    global _LY_LANG_PREFIX
    _LY_LANG_PREFIX = _detect_ly_lang(flat)
    flat = _inline_music_vars(flat)
    flat = _apply_transpose(flat)
    flat = make_absolute(flat)
    flat = filter_tags(flat)
    flat = _space_post_event_directions(flat)
    inst_names = _extract_score_instrument_names(flat)
    flat = simplify_simultaneous(flat)
    flat = unfold_repeats(flat, force=force_unfold)
    flat = expand_score_top_vars(flat)
    flat = expand_multi_rests(flat)
    flat = _attach_score_instrument_markers(flat, inst_names)
    pieces, spans, unwrapped = split_sources(flat)
    # If a source has several scores with explicit instrument names, keep
    # only the violin score(s) when at least one is labelled Violin.
    def _inst_marker(block):
        m = re.search(r'% VIOLIN_INSTRUMENT:\s*([^\n]*)', block)
        return m.group(1).strip() if m else None
    if len(pieces) > 1:
        marked = [(_inst_marker(p[2]) or '') for p in pieces]
        if any('violin' in m.lower() for m in marked):
            kept = [p for p, m in zip(pieces, marked)
                    if not m or 'violin' in m.lower()]
            if kept and len(kept) < len(pieces):
                # Renumber pieces densely so output files/indices stay stable.
                pieces = [(new_i, p[1], p[2])
                          for new_i, p in enumerate(kept)]
    mids = [p for p in pieces if has_midi(p[2])]
    use = mids if mids else pieces
    import ly.musicxml
    results = []
    for idx, src, block in use:
        e = ly.musicxml.writer()
        buf = io.StringIO(); ebuf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(ebuf):
            try:
                e.parse_text(src, main)
                xml = e.musicxml()
                xs = to_xml_string(xml)
            except Exception as ex:
                results.append((idx, None, repr(ex), buf.getvalue()[:300], ebuf.getvalue()[:200]))
                continue
        results.append((idx, xs, None, buf.getvalue()[:200], ebuf.getvalue()[:200]))
    return results, raw, flat, unwrapped, spans, len(use), len(pieces)

# ---- simultaneous voice simplification ----
_NOTE_NAME_RE = r"[a-g](?:doublesharp|doubleflat|double-sharp|double-flat|sharpsharp|flatflat|isis|eses|sharp|flat|ss|ff|xx|is|es|s|f|x)?"
_PITCH_RE = re.compile(r"(?<![A-Za-z\\])([a-g](?:doublesharp|doubleflat|double-sharp|double-flat|sharpsharp|flatflat|isis|eses|sharp|flat|ss|ff|xx|is|es|s|f|x)?[',]*)(?:\d+\.*)?(?![A-Za-z])")

def _strip_comments_strings(text):
    masked = _code_spans_mask(text)
    # keep chars from text except comments/strings regions are spaces; reconstruct roughly
    out = []
    for a, b in zip(text, masked):
        out.append(a if b == a or a in '{}<>\\' or not b.isspace() else ' ')
    # simpler: use masked for scanning; for content keep text but blank % and strings
    res = list(text)
    i = 0; n = len(text)
    while i < n:
        c = text[i]
        if c == '%':
            if i+1 < n and text[i+1] == '{':
                j = text.find('%}', i+2); j = n if j < 0 else j+2
                for k in range(i, j):
                    if res[k] != '\n': res[k] = ' '
                i = j
            else:
                j = text.find('\n', i); j = n if j < 0 else j
                for k in range(i, j): res[k] = ' '
                i = j
        elif c == '"':
            j = i+1
            while j < n:
                if text[j] == '\\': j += 2; continue
                if text[j] == '"': j += 1; break
                j += 1
            for k in range(i, j): res[k] = ' '
            i = j
        else:
            i += 1
    return ''.join(res)

def _match_brace_m(text, masked, i):
    depth = 0
    for k in range(i, len(text)):
        c = masked[k]
        if c == '{': depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0: return k+1
    return len(text)

def _match_angle_chord(text, masked, i):
    # simple chord <...>
    j = text.find('>', i+1)
    return (j+1) if j >= 0 else i+1

def _skip_ws(text, i):
    n = len(text)
    while i < n and text[i].isspace(): i += 1
    return i

def _read_cmd(text, i):
    # text[i] == '\\'
    if i+1 < len(text) and text[i+1] == '\\':
        return '\\\\', i+2
    j = i+1
    if j < len(text) and text[j].isalpha():
        while j < len(text) and (text[j].isalpha() or text[j] in '-_'): j += 1
    elif j < len(text):
        j += 1
    return text[i+1:j], j

def _read_token(text, i):
    n = len(text)
    if text.startswith('#"', i):
        end = _literal_end(text, i+1)
        return text[i:end], end
    if i < n and text[i] == '"':
        end = _literal_end(text, i)
        return text[i:end], end
    j = i
    while j < n and not text[j].isspace() and text[j] not in '{}<>\\"': j += 1
    return text[i:j], j

def parse_one_span(text, masked, i):
    """Return end index of one music expression starting at i (after ws)."""
    i = _skip_ws(text, i)
    n = len(text)
    if i >= n: return n
    if text.startswith('<<', i):
        depth = 1; k = i+2
        while k < n and depth > 0:
            if masked.startswith('<<', k): depth += 1; k += 2
            elif masked.startswith('>>', k): depth -= 1; k += 2
            elif masked[k] == '{':
                k = _match_brace_m(text, masked, k)
            else:
                k += 1
        return k
    c = text[i]
    if c == '"':
        return _literal_end(text, i)
    if c == '{':
        return _match_brace_m(text, masked, i)
    if c == '<':
        return _match_angle_chord(text, masked, i)
    if c == '\\':
        cmd, j = _read_cmd(text, i)
        if cmd in ('new', 'context'):
            j = _skip_ws(text, j)
            tok, k = _read_token(text, j)
            j = k
            j = _skip_ws(text, j)
            if j < n and text[j] == '=':
                j = _skip_ws(text, j+1)
                if j < n and text[j] == '\\':
                    _, j = _read_cmd(text, j)
                else:
                    tok2, j = _read_token(text, j)
                j = _skip_ws(text, j)
            return parse_one_span(text, masked, j)
        if cmd == 'with':
            j = _skip_ws(text, j)
            if j < n and text[j] == '{':
                j = _match_brace_m(text, masked, j)
            elif j < n and text[j] == '\\':
                _, j = _read_cmd(text, j)
            return parse_one_span(text, masked, j)
        if cmd in ('removeWithTag', 'keepWithTag'):
            j = _skip_ws(text, j)
            tok, j = _read_token(text, j)
            return parse_one_span(text, masked, j)
        if cmd == 'unfoldRepeats':
            return parse_one_span(text, masked, j)
        if cmd in ('layout', 'midi', 'header', 'paper'):
            j = _skip_ws(text, j)
            if j < n and text[j] == '{':
                return _match_brace_m(text, masked, j)
            return j
        if cmd in ('relative', 'fixed', 'quoteDuring'):
            j = _skip_ws(text, j)
            m = re.match(r"[a-g](?:doublesharp|doubleflat|double-sharp|double-flat|sharpsharp|flatflat|isis|eses|sharp|flat|ss|ff|xx|is|es|s|f|x)?[',]*", text[j:])
            if m:
                t = m.group(0)
                after = j + len(t)
                if after >= n or text[after].isspace() or text[after] in '{\\<':
                    j = after
            return parse_one_span(text, masked, j)
        if cmd in ('transpose',):
            j = _skip_ws(text, j)
            for _ in range(2):
                tok, j = _read_token(text, j)
                j = _skip_ws(text, j)
            return parse_one_span(text, masked, j)
        if cmd == 'partcombine':
            j = parse_one_span(text, masked, j)
            j = parse_one_span(text, masked, _skip_ws(text, j))
            return j
        if cmd in ('repeat', 'times', 'tuplet'):
            j = _skip_ws(text, j)
            if cmd == 'repeat':
                tok, j = _read_token(text, j); j = _skip_ws(text, j)
                tok, j = _read_token(text, j); j = _skip_ws(text, j)
            elif cmd == 'times':
                tok, j = _read_token(text, j); j = _skip_ws(text, j)
            else:  # tuplet fraction
                tok, j = _read_token(text, j); j = _skip_ws(text, j)
            return parse_one_span(text, masked, j)
        if cmd in ('set', 'override', 'revert', 'unset', 'once', 'hide', 'omit'):
            return j
        if cmd == 'key':
            j = _skip_ws(text, j)
            tok, j = _read_token(text, j); j = _skip_ws(text, j)
            if j < n and text[j] == '\\':
                _, j = _read_cmd(text, j)
            return j
        if cmd in ('clef', 'time', 'partial', 'bar', 'mark', 'tempo', 'language'):
            j = _skip_ws(text, j)
            tok, j = _read_token(text, j)
            return j
        # variable or no-arg command
        return j
    # other token
    tok, j = _read_token(text, i)
    return j

def _build_vars(text):
    masked = _code_spans_mask(text)
    vars = {}
    for m in re.finditer(r'(?m)(^|[;{\s])([A-Za-z][A-Za-z0-9_-]*)\s*=', masked):
        name = m.group(2)
        i = m.end()
        i = _skip_ws(text, i)
        j = parse_one_span(text, masked, i)
        if j > i:
            vars[name] = text[i:j]
    return vars

def _resolve_vars(text, vars, depth=0, seen=None):
    if depth > 8: return text
    if seen is None: seen = set()
    out = []
    i = 0; n = len(text)
    masked = _code_spans_mask(text)
    while i < n:
        if masked[i] == '\\':
            cmd, j = _read_cmd(text, i)
            if cmd in vars and cmd not in seen:
                out.append(_resolve_vars(vars[cmd], vars, depth+1, seen | {cmd}))
                i = j; continue
            out.append(text[i:j]); i = j
        else:
            out.append(text[i]); i += 1
    return ''.join(out)

def _has_notes(text):
    s = _strip_markup(_strip_comments_strings(text))
    s = re.sub(r"\\relative\s+[a-g](?:doublesharp|doubleflat|double-sharp|double-flat|sharpsharp|flatflat|isis|eses|sharp|flat|ss|ff|xx|is|es|s|f|x)?[',]*", ' ', s)
    s = re.sub(r"\\key\s+[a-g](?:doublesharp|doubleflat|double-sharp|double-flat|sharpsharp|flatflat|isis|eses|sharp|flat|ss|ff|xx|is|es|s|f|x)?[',]*\s*\\[A-Za-z]+", ' ', s)
    s = re.sub(r'\\time\s+\S+', ' ', s)
    s = re.sub(r'\\clef\s+\S+', ' ', s)
    s = re.sub(r'\\bar\s+\S+', ' ', s)
    s = re.sub(r'\\mark\s+\S+', ' ', s)
    s = re.sub(r'\\partial\s+\S+', ' ', s)
    s = re.sub(r'\\tempo\s+\S+', ' ', s)
    s = re.sub(r'\\set\s+\S+\s*=\s*\S+', ' ', s)
    s = re.sub(r'\\override\s+\S+\s*=?\s*\S*', ' ', s)
    s = re.sub(r'\\revert\s+\S+', ' ', s)
    s = re.sub(r'\\repeat\s+\S+\s+\S+', ' ', s)
    s = re.sub(r'\\times\s+\S+', ' ', s)
    s = re.sub(r'\\tuplet\s+\S+', ' ', s)
    s = re.sub(r'\\[A-Za-z_][A-Za-z0-9_-]*', ' ', s)
    out = []; i = 0
    while i < len(s):
        if s.startswith('#(', i):
            depth = 1; j = i+2
            while j < len(s) and depth:
                if s[j] == '(': depth += 1
                elif s[j] == ')': depth -= 1
                j += 1
            i = j
        else:
            out.append(s[i]); i += 1
    s = ''.join(out)
    # scheme literals (##t, ##f, #'prop, #number, #\char) and music-function args
    s = re.sub(r"##[tf]", ' ', s)
    s = re.sub(r"#'[A-Za-z0-9_-]+", ' ', s)
    s = re.sub(r"#\\[A-Za-z]+", ' ', s)
    s = re.sub(r"#[0-9.]+", ' ', s)
    s = re.sub(r"\$[A-Za-z0-9_-]+", ' ', s)
    s = _strip_markup(s)
    for m in _PITCH_RE.finditer(s):
        return True
    return False

def _has_silence(text):
    s = _strip_comments_strings(text)
    s = _strip_markup(s)
    return bool(re.search(r'(?<![A-Za-z\\])(?:s|R)(?:\d+\.*)?(?![A-Za-z])', s))


def _child_spans(text, masked, start, end):
    """Split content between << and >> at top-level into expression spans."""
    spans = []
    i = start
    while i < end:
        i = _skip_ws(text, i)
        if i >= end: break
        if masked.startswith('\\\\', i):
            i += 2; continue
        if masked.startswith('>>', i): break
        j = parse_one_span(text, masked, i)
        if j <= i: j = i+1
        spans.append((i, min(j, end)))
        i = j
    return spans

_EXCL_CMDS = ('relative', 'fixed', 'new', 'context', 'repeat', 'tuplet',
              'transpose', 'key', 'clef', 'time', 'set', 'override',
              'partial', 'tempo', 'with', 'removeWithTag', 'keepWithTag',
              'unfoldRepeats')

def _literal_end(text, i):
    """End of a string/comment literal starting at i (used to copy raw)."""
    n = len(text)
    if i < n and text[i] == '"':
        j = i + 1
        while j < n:
            if text[j] == '\\': j += 2; continue
            if text[j] == '"': return j + 1
            j += 1
        return n
    if i < n and text[i] == '%':
        if i+1 < n and text[i+1] == '{':
            j = text.find('%}', i+2)
            return n if j < 0 else j + 2
        j = text.find('\n', i)
        return n if j < 0 else j
    return None

_LY_LANG_PREFIX = ''


def _detect_ly_lang(text):
    """Return a \\include line for the note-name language used by text."""
    m = re.search(r'\\include\s+"([A-Za-z_]+)\.ly"', text)
    if m:
        name = m.group(1)
        if name in ('english', 'nederlands', 'deutsch', 'francais', 'espanol', 'italiano', 'suomi', 'norsk', 'dansk', 'svenska', 'portugues', 'vlaams', 'catalan'):
            return '\\include "%s.ly"\n' % name
    m = re.search(r'\\language\s+"([A-Za-z_]+)"', text)
    if m:
        return '\\language "%s"\n' % m.group(1)
    return ''


def _ly_duration(text):
    """Total written duration (in whole notes) of a LilyPond fragment,
    according to python-ly's music item length().  Returns Fraction or None."""
    try:
        import ly.document, ly.music
        src = _LY_LANG_PREFIX + '{ ' + text + ' }'
        doc = ly.document.Document(src)
        m = ly.music.document(doc)
        def find(it):
            for ch in it:
                if getattr(ch, 'token', None) == '{':
                    return ch
                r = find(ch)
                if r is not None:
                    return r
            return None
        ml = find(m)
        if ml is None:
            return None
        L = ml.length()
        return Fraction(L) if L is not None else None
    except Exception:
        return None


def _pad_to_longest(kept_text, other_texts, vars):
    """When dropping counter-voices from a simultaneous block, pad the kept
    voice with trailing skip if a dropped voice lasts longer (typical: the
    dropped voice completes the final measure of the block)."""
    d0 = _ly_duration(_resolve_vars(kept_text, vars))
    if d0 is None:
        return kept_text
    others = []
    for t in other_texts:
        rt = _resolve_vars(t, vars)
        # A sibling voice with no explicit durations inherits its duration
        # from the surrounding context; python-ly assumes quarter notes and
        # overestimates it (e.g. << { fis''8[ e''] } \\ { d''[ cis''] } >>).
        if not re.search(r"(?<![A-Za-z\\])[a-grRsA-G](?:doublesharp|doubleflat|double-sharp|double-flat|sharpsharp|flatflat|isis|eses|sharp|flat|ss|ff|xx|is|es|s|f|x)?[',!?]*\d", rt):
            continue
        d = _ly_duration(rt)
        if d is not None:
            others.append(d)
    if not others:
        return kept_text
    dm = max(others)
    if dm > d0:
        rem = dm - d0
        kept_text = kept_text + ' s1*%d/%d' % (rem.numerator, rem.denominator)
    return kept_text


def _leading_directives(text):
    """Extract leading \\time, \\key and \\partial directives from a
    LilyPond fragment (before any musical duration).  Used to preserve
    shared timing/key declarations when dropping counter-voices or \\global
    variables in simplify_simultaneous()."""
    s = text.strip()
    for _ in range(6):
        s = s.strip()
        if not s:
            break
        masked = _code_spans_mask(s)
        if s.startswith('\\'):
            cmd, j = _read_cmd(s, 0)
            if cmd in ('relative', 'fixed'):
                j = _skip_ws(s, j)
                m = re.match(r"[a-g](?:doublesharp|doubleflat|double-sharp|double-flat|sharpsharp|flatflat|isis|eses|sharp|flat|ss|ff|xx|is|es|s|f|x)?[',]*", s[j:])
                if m:
                    j += len(m.group(0))
                s = s[j:]
                continue
            if cmd in ('new', 'context'):
                try:
                    _, _, bs, be = _parse_context_head(s, masked, 0)
                    s = s[bs:be]
                    continue
                except Exception:
                    break
        if s.startswith('{') and _match_brace_m(s, masked, 0) == len(s):
            s = s[1:-1]
            continue
        break
    res = []
    i = 0
    n = len(s)
    while i < n:
        i = _skip_ws(s, i)
        if i >= n or s[i] != '\\':
            break
        cmd, j = _read_cmd(s, i)
        if cmd == 'time':
            j2 = _skip_ws(s, j)
            tok, k = _read_token(s, j2)
            if re.match(r'^\d+\s*/\s*\d+$', tok):
                res.append(('time', '\\time ' + tok.replace(' ', '')))
                i = k
                continue
            break
        if cmd == 'partial':
            j2 = _skip_ws(s, j)
            tok, k = _read_token(s, j2)
            if re.match(r'^\d+\.*$', tok):
                res.append(('partial', '\\partial ' + tok))
                i = k
                continue
            break
        if cmd == 'key':
            j2 = _skip_ws(s, j)
            tok, k = _read_token(s, j2)
            if re.match(r"^[a-g](?:doublesharp|doubleflat|double-sharp|double-flat|sharpsharp|flatflat|isis|eses|sharp|flat|ss|ff|xx|is|es|s|f|x)?[',]*$", tok):
                j3 = _skip_ws(s, k)
                if j3 < n and s[j3] == '\\':
                    tok2, k2 = _read_cmd(s, j3)
                    res.append(('key', '\\key ' + tok + ' \\' + tok2))
                    i = k2
                    continue
            break
        if cmd == 'clef':
            j2 = _skip_ws(s, j)
            _, k = _read_token(s, j2)
            i = k
            continue
        if cmd == 'set':
            # Preserve instrumentName as an invisible marker so multi-score
            # sources (e.g. Violin + Ground Bass) can pick the right score.
            m_in = re.match(r'\s*Staff\.instrumentName\s*=\s*', s[j:])
            if m_in:
                start = j + m_in.end()
                line_end = s.find('\n', start)
                if line_end < 0:
                    line_end = len(s)
                seg = s[start:line_end]
                quoted = re.findall(r'"([^"]*)"', seg)
                if quoted:
                    name = ' '.join(q.strip() for q in quoted if q.strip())
                else:
                    name = re.sub(r'\\[A-Za-z]+', ' ', seg)
                    name = re.sub(r'[{}]', ' ', name)
                    name = ' '.join(name.split())
                if name:
                    res.append(('instrument',
                                '% VIOLIN_INSTRUMENT: ' + name + '\n'))
            # skip Staff.foo = value (3 tokens)
            j2 = j
            for _ in range(3):
                j2 = _skip_ws(s, j2)
                _, j2 = _read_token(s, j2)
            i = j2
            continue
        if cmd in ('override', 'revert', 'unset'):
            # skip until the next top-level backslash command
            j2 = j
            while j2 < n and s[j2] != '\\':
                j2 += 1
            i = j2
            continue
        if cmd in ('mark', 'tempo', 'bar'):
            # non-timing marks: skip their argument(s) best-effort
            j2 = _skip_ws(s, j)
            if j2 < n and s[j2] == '"':
                _, k = _read_token(s, j2)
                i = k
                continue
            if j2 < n and s[j2] == '\\':
                _, k = _read_cmd(s, j2)
                i = k
                continue
            _, k = _read_token(s, j2)
            k2 = _skip_ws(s, k)
            if k2 < n and s[k2] == '=':
                k3 = _skip_ws(s, k2+1)
                _, k3 = _read_token(s, k3)
                i = k3
            else:
                i = k
            continue
        # Unknown zero-arg variable/command (e.g. \noTupletBracket):
        # continue scanning the preamble.
        i = j
    return res


def _insert_pos_in_music(s):
    """Return the index just inside the outermost music brace of s, skipping
    \\new/\\context/\\relative wrappers; None if no music brace."""
    masked = _code_spans_mask(s)
    i = _skip_ws(s, 0)
    if i >= len(s):
        return None
    if s.startswith('\\', i):
        cmd, j = _read_cmd(s, i)
        if cmd in ('relative', 'fixed'):
            j = _skip_ws(s, j)
            m = re.match(r"[a-g](?:doublesharp|doubleflat|double-sharp|double-flat|sharpsharp|flatflat|isis|eses|sharp|flat|ss|ff|xx|is|es|s|f|x)?[',]*", s[j:])
            if m:
                j += len(m.group(0))
            return _insert_pos_offset(s, j)
        if cmd in ('new', 'context'):
            try:
                _, _, bs, be = _parse_context_head(s, masked, i)
                return _insert_pos_offset(s, bs)
            except Exception:
                pass
    if s[i] == '{':
        return i + 1
    return None


def _insert_pos_offset(s, start):
    sub = s[start:]
    p = _insert_pos_in_music(sub)
    return None if p is None else start + p


def _inject_leading_directives(kept_text, directives, vars):
    if not directives:
        return kept_text
    body = kept_text
    # Expand only a pure top-level variable reference, one level at a time,
    # so inner music variables stay untouched (our simple var parser may not
    # capture complex \override assignments correctly).
    for _ in range(5):
        t = body.strip()
        mm = re.match(r'^\\([A-Za-z][A-Za-z0-9_-]*)$', t)
        if mm and mm.group(1) in vars:
            body = vars[mm.group(1)]
        else:
            break
    present = {k for k, _ in _leading_directives(body)}
    add = []
    seen = set(present)
    for k, d in directives:
        if k in seen:
            continue
        seen.add(k)
        add.append(d)
    if not add:
        return kept_text
    prefix = ' '.join(add)
    pos = _insert_pos_in_music(body)
    if pos is None:
        return prefix + ' ' + body
    return body[:pos] + ' ' + prefix + ' ' + body[pos:]


def _simplify_expr(text, masked, i, vars, out):
    """Parse expression at i, append simplified text to out, return end."""
    i = _skip_ws(text, i)
    n = len(text)
    if i >= n: return n
    lend = _literal_end(text, i)
    if lend is not None:
        out.append(text[i:lend])
        return lend
    if text.startswith('<<', i):
        j = i + 2
        children = []
        has_voice_sep = False
        first_voice_end = None
        voice_groups = [[]]
        while j < n:
            j = _skip_ws(text, j)
            if j >= n: break
            if masked.startswith('>>', j):
                j += 2; break
            if masked.startswith('\\\\', j):
                if not has_voice_sep:
                    first_voice_end = len(children)
                has_voice_sep = True
                voice_groups.append([])
                j += 2; continue
            cstart = j
            bend = parse_one_span(text, masked, j)
            if bend <= cstart: bend = cstart+1
            children.append((cstart, bend))
            voice_groups[-1].append(len(children)-1)
            j = bend
        simplified = []
        raw_children = []
        for (a, b) in children:
            sub = []
            _simplify_span_into(text, masked, a, b, vars, sub)
            simplified.append(''.join(sub))
            raw_children.append(text[a:b])
        # Drop non-playable contexts (chord names, lyrics, figured bass, etc.)
        # and chordmode blocks when they appear alongside real notes.
        nonmusic = []
        for idx, ch in enumerate(simplified):
            raw = raw_children[idx]
            res = _resolve_vars(ch, vars)
            is_nm = bool(
                re.search(r'\\(?:new|context)\s+(?:ChordNames|Lyrics|FiguredBass|FretBoards|Dynamics|NoteNames|PitchNames)\b', raw)
                or re.match(r'^\\chordmode\b', res.strip())
                or re.match(r'^\\chordmode\b', raw.strip())
            )
            nonmusic.append(is_nm)
        if not has_voice_sep and any(nonmusic) and any(not x for x in nonmusic):
            filtered = [(i, simplified[i], raw_children[i]) for i in range(len(simplified)) if not nonmusic[i]]
            # Renumber children conceptually: keep indices aligned with filtered.
            children = [(0, 0)] * len(filtered)
            raw_children = [x[2] for x in filtered]
            simplified = [x[1] for x in filtered]
        if has_voice_sep:
            # Multiple voices: keep only the first voice (all expressions
            # appearing before the first \\ separator).  If the dropped
            # voices carry extra time in the block's final measure, add a
            # trailing skip so the kept voice still ends on a barline.
            cnt = first_voice_end if first_voice_end is not None else len(children)
            kept = simplified[:cnt]
            kept_note_idx = [x for x in range(cnt)
                             if _has_notes(_resolve_vars(simplified[x], vars))]
            drop_idx = [x for x in range(len(simplified))
                        if x not in kept_note_idx]
            dirs = []
            for x in drop_idx:
                dirs.extend(_leading_directives(_resolve_vars(simplified[x], vars)))
            if kept_note_idx:
                kept_parts = [simplified[x] for x in kept_note_idx if simplified[x].strip()]
            else:
                kept_parts = [x for x in kept if x.strip()]
            kept_text = ' '.join(kept_parts)
            others = []
            for grp in voice_groups[1:]:
                txt = ' '.join(simplified[x] for x in grp if simplified[x].strip())
                if txt.strip():
                    others.append(txt)
            kept_text = _pad_to_longest(kept_text, others, vars)
            if kept_note_idx:
                kept_text = _inject_leading_directives(
                    kept_text, dirs, vars)
            out.append(kept_text)
            return j
        notes_idx = []
        for idx, ch in enumerate(simplified):
            if _has_notes(_resolve_vars(ch, vars)):
                notes_idx.append(idx)
        if len(notes_idx) == 1:
            # A single music child plus context setup / \\global / silent
            # marking voices: drop the non-music children but keep their
            # leading \\time / \\key / \\partial declarations, which
            # apply to the shared Staff.
            single = notes_idx[0]
            dirs = []
            for idx, ch in enumerate(simplified):
                if idx == single:
                    continue
                dirs.extend(_leading_directives(_resolve_vars(ch, vars)))
            kept = _inject_leading_directives(simplified[single], dirs, vars)
            out.append(kept)
        elif len(notes_idx) > 1:
            first = simplified[notes_idx[0]]
            others = [simplified[idx] for idx in notes_idx[1:]]
            dirs = []
            for idx, ch in enumerate(simplified):
                if idx == notes_idx[0]:
                    continue
                dirs.extend(_leading_directives(_resolve_vars(ch, vars)))
            kept = _inject_leading_directives(first, dirs, vars)
            out.append(_pad_to_longest(kept, others, vars))
        else:
            # No pitched notes in any simultaneous child.  Keeping a << >>
            # block here (e.g. << { R1*18 } { s_"Allegro" } >>) confuses
            # python-ly's measure placement; keep the first child that has
            # actual rests/skips and drop annotation-only voices.
            rest_idx = [idx for idx, ch in enumerate(simplified)
                        if re.search(r'(?<![A-Za-z\\])R(?:\d+\.*)?(?![A-Za-z])',
                                     _strip_comments_strings(_resolve_vars(ch, vars)))]
            sil_idx = [idx for idx, ch in enumerate(simplified)
                       if _has_silence(_resolve_vars(ch, vars))]
            pick = rest_idx or sil_idx
            # Keep mode blocks (figured bass, chord names, lyrics) wrapped:
            # \figuremode changes lexing so figures such as <6-> parse.
            mode_re = re.compile(r'^\s*\\(?:figuremode|chordmode|drummode|notemode|lyricmode)\b')
            keep_mode = any(mode_re.match(ch.strip()) for ch in simplified)
            if keep_mode:
                out.append('<<')
                for ch in simplified:
                    out.append(' ')
                    out.append(ch)
                out.append(' >>')
            elif pick:
                out.append(simplified[pick[0]])
            elif simplified:
                out.append(simplified[0])
            else:
                out.append('<<')
                for ch in simplified:
                    out.append(' ')
                    out.append(ch)
                out.append(' >>')
        return j
    c = text[i]
    if c == '{':
        end = _match_brace_m(text, masked, i)
        out.append('{')
        _simplify_span_into(text, masked, i+1, end-1, vars, out)
        out.append('}')
        return end
    if c == '<':
        end = _match_angle_chord(text, masked, i)
        out.append(text[i:end])
        return end
    if c == '\\':
        cmd, j = _read_cmd(text, i)
        if cmd == 'with':
            k = _skip_ws(text, j)
            if k < n and text[k] == '{':
                end = _match_brace_m(text, masked, k)
                out.append(text[i:end])
                return end
            if k < n and text[k] == '\\':
                _, end = _read_cmd(text, k)
                out.append(text[i:end])
                return end
            out.append(text[i:j])
            return j
        if cmd in ('new', 'context'):
            k = _skip_ws(text, j)
            tok, k2 = _read_token(text, k)
            k3 = _skip_ws(text, k2)
            tok_base = tok.split('=', 1)[0]
            has_eq = '=' in tok or (k3 < n and text[k3] == '=')
            if cmd == 'context' and tok_base == 'Staff' and not has_eq:
                out.append(text[j:k])
                return _simplify_expr(text, masked, k3, vars, out)
            if has_eq:
                if '=' in tok:
                    body_k = k3
                    head_end = k2
                else:
                    kk = _skip_ws(text, k3+1)
                    if kk < n and text[kk] == '\\':
                        _, k4 = _read_cmd(text, kk)
                    else:
                        tok2, k4 = _read_token(text, kk)
                    body_k = _skip_ws(text, k4)
                    head_end = body_k
                if tok_base == 'Voice':
                    # We keep only one voice; a bare Voice context at score
                    # top makes python-ly emit an empty part.  Drop the
                    # wrapper and keep its body.
                    out.append(' ')
                    return _simplify_expr(text, masked, body_k, vars, out)
                if body_k < n and text[body_k] == '\\':
                    bodycmd, _ = _read_cmd(text, body_k)
                    if bodycmd not in _EXCL_CMDS:
                        # unwrap \context Voice=X \var: python-ly drops the var
                        out.append(' ')
                        return _simplify_expr(text, masked, body_k, vars, out)
                out.append(text[i:head_end])
                return _simplify_expr(text, masked, body_k, vars, out)
            body_k = k3
            if tok_base == 'Voice':
                out.append(' ')
                return _simplify_expr(text, masked, body_k, vars, out)
            if body_k < n and text[body_k] == '\\':
                bodycmd, _ = _read_cmd(text, body_k)
                if bodycmd not in _EXCL_CMDS:
                    # unwrap \context Staff / \new Voice around a single variable
                    out.append(' ')
                    return _simplify_expr(text, masked, body_k, vars, out)
            out.append(text[i:j])
            out.append(text[j:k2])
            out.append(text[k2:k3])
            out.append(text[k3:body_k])
            return _simplify_expr(text, masked, body_k, vars, out)
        if cmd == 'partcombine':
            k = _skip_ws(text, j)
            e1 = parse_one_span(text, masked, k)
            e2 = parse_one_span(text, masked, _skip_ws(text, e1))
            out.append(' ')
            _simplify_span_into(text, masked, k, e1, vars, out)
            return e2
        if cmd in ('relative', 'fixed'):
            out.append(text[i:j])
            k = _skip_ws(text, j)
            m = re.match(r"[a-g](?:doublesharp|doubleflat|double-sharp|double-flat|sharpsharp|flatflat|isis|eses|sharp|flat|ss|ff|xx|is|es|s|f|x)?[',]*", text[k:])
            if m:
                t = m.group(0); after = k + len(t)
                if after >= n or text[after].isspace() or text[after] in '{\\<':
                    out.append(text[j:after])
                    k = after
                    k_ws = _skip_ws(text, k)
                    out.append(text[k:k_ws])
                    k = k_ws
                else:
                    out.append(text[j:k])
            else:
                out.append(text[j:k])
            return _simplify_expr(text, masked, k, vars, out)
        out.append(text[i:j])
        return j
    tok, j = _read_token(text, i)
    if j <= i:
        out.append(text[i])
        return i + 1
    out.append(tok)
    return j

def _simplify_span_into(text, masked, start, end, vars, out):
    i = start
    while i < end:
        raw_i = i
        i = _skip_ws(text, i)
        if i >= end:
            if raw_i < end: out.append(text[raw_i:end])
            break
        if i > raw_i:
            out.append(text[raw_i:i])
        if masked.startswith('\\\\', i):
            if i+2 <= end: out.append(text[i:i+2])
            i += 2; continue
        if masked.startswith('>>', i):
            out.append('>>'); i += 2; continue
        lend = _literal_end(text, i)
        if lend is not None:
            out.append(text[i:lend]); i = lend; continue
        new_i = _simplify_expr(text, masked, i, vars, out)
        if new_i <= i: new_i = i+1
        i = min(new_i, end)

def simplify_simultaneous(text):
    masked = _code_spans_mask(text)
    spans = top_scores(text)
    out = []
    if not spans:
        vars = _build_vars(text)
        _simplify_span_into(text, masked, 0, len(text), vars, out)
        return ''.join(out)
    pos = 0
    for (a, b) in spans:
        if a > pos:
            # Definitions before this score; resolve against the variables
            # defined up to this movement, not the file's final values.
            vars = _build_vars(text[:a])
            _simplify_span_into(text, masked, pos, a, vars, out)
        vars = _build_vars(text[:a])
        _simplify_span_into(text, masked, a, b, vars, out)
        pos = b
    if pos < len(text):
        vars = _build_vars(text)
        _simplify_span_into(text, masked, pos, len(text), vars, out)
    return ''.join(out)


if __name__ == '__main__':
    main = sys.argv[1]
    results, raw, flat, unwrapped, spans, nuse, ntot = convert_main(main, os.getcwd())
    print('scores total', ntot, 'use', nuse)
    for idx, xs, err, out, eout in results:
        print('--- score', idx, 'err', err, 'xml len', len(xs) if xs else 0)
        if xs:
            print('measures', xs.count('<measure'), 'parts', xs.count('<part id'), 'chords', xs.count('<chord'), 'voices', Counter(re.findall(r'<voice>([^<]+)</voice>', xs)))
            print('warn', out[:150].replace('\n',' | '))

def strip_comments(text):
    res = list(text)
    i = 0; n = len(text)
    while i < n:
        c = text[i]
        if c == '%':
            if i+1 < n and text[i+1] == '{':
                j = text.find('%}', i+2); j = n if j < 0 else j+2
                for k in range(i, j):
                    if res[k] != '\n': res[k] = ' '
                i = j
            else:
                j = text.find('\n', i); j = n if j < 0 else j
                for k in range(i, j): res[k] = ' '
                i = j
        elif c == '"':
            j = i+1
            while j < n:
                if text[j] == '\\': j += 2; continue
                if text[j] == '"': j += 1; break
                j += 1
            i = j
        else:
            i += 1
    return ''.join(res)


def expand_multi_rests(text):
    """Expand R<dur>*N into N separate full-measure rests.

    python-ly mishandles the *N multiplier on R: it emits empty/renumbered
    measures and merges the rest into the following measure, losing time.
    """
    masked = _code_spans_mask(text)
    out = []
    last = 0
    pat = re.compile(r'(?<![A-Za-z\\])R(\d+\.*)\s*\*\s*(\d+)(?![A-Za-z0-9./])')
    for m in pat.finditer(masked):
        n = int(m.group(2))
        if n < 1:
            continue
        dur = m.group(1)
        rep = ' '.join(['R' + dur] * n)
        out.append(text[last:m.start()])
        out.append(rep)
        last = m.end()
    out.append(text[last:])
    return ''.join(out)


def collapse_aliases(text):
    alias = {}
    for m in re.finditer(r'(?m)^[ \t]*([A-Za-z][A-Za-z0-9_-]*)[ \t]*=[ \t]*(\\[A-Za-z][A-Za-z0-9_-]*)[ \t]*$', text):
        a, b = m.group(1), m.group(2)[1:]
        if a != b:
            alias[a] = b
    if not alias:
        return text
    def resolve(a):
        seen = set()
        while a in alias and a not in seen:
            seen.add(a); a = alias[a]
        return a
    alias = {a: resolve(a) for a in alias}
    masked = _code_spans_mask(text)
    out = []; i = 0; n = len(text)
    while i < n:
        if text[i] == '\\' and masked[i] == '\\':
            cmd, j = _read_cmd(text, i)
            if cmd in alias:
                out.append('\\' + alias[cmd])
                i = j; continue
            out.append(text[i:j]); i = j
        else:
            out.append(text[i]); i += 1
    return ''.join(out)
