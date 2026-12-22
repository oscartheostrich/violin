# Famous pieces batch: notes (2026-12-22)

Shelf: `src/library/classical/`. All files below were created in this batch; nothing else was touched.
Method: where a Mutopia LilyPond source existed, it was compiled with LilyPond 2.24 plus an event-dump
engraver, converted to ABC by script, and checked note-for-note (onset + MIDI pitch) against abcjs playback.
The result was then compared by eye with a PD scan from IMSLP. Pieces without a Mutopia source were
transcribed by eye from a PD scan and their pitch sequences cross-checked against an IMSLP MIDI.
`npx vitest run test/library.test.ts`: all my files pass. The only failure at the end is
`builtin-wohlfahrt-45-21 bar 11`, a file from the other agent, not mine.

## Added

### bach-gavotte-en-rondeau: Bach, Gavotte en Rondeau (Partita No. 3 BWV 1006)
- Source: Mutopia #1471 (CC BY-SA 3.0, from Bach-Gesellschaft), https://www.mutopiaproject.org/
- Cross-check: BG vol. 27.1, IMSLP #01309, pp. 5-6, compared by eye. Note check: 0 mismatches.
- Decisions: removed Mutopia's spacer rests at the repeat and the end.
- Copyright: Bach (d. 1750); the BG edition is PD; the Mutopia encoding is CC BY-SA, so reuse is allowed with attribution.

### pachelbel-canon: Pachelbel, Canon in D (violin 1)
- Source: Mutopia #2047 (CC BY 4.0). Rejected: Mutopia "CanonInD" (a modern arrangement).
- Cross-check: Berlin manuscript (IMSLP #346264) and Seiffert's Organum edition (IMSLP #44549). Bars 3-12 and 27-31 compared and match.
- Copyright: Pachelbel (d. 1706); PD.

### gounod-ave-maria: Bach/Gounod, Ave Maria (violin)
- Source: Mutopia #2167 (PD), from Heugel 1856 (Gallica).
- Cross-check: Mutopia's own violin-part PDF. Note check: only tie continuations differ.
- Decisions: wrote 1st/2nd endings by hand.
- Copyright: Gounod (d. 1893); PD.

### paganini-caprice-24: Paganini, Caprice No. 24 (theme, 11 variations, finale)
- Source: Mutopia #2000 (CC BY-SA 4.0); cross-check against Ricordi 2nd edition, IMSLP #29587.
- Edits: Var. I bar 5 is written `^c`: the line is an A-major arpeggio, and the print shows no natural.
- DOUBT: Var. VIII (three voices, duplets against 3/4) is approximated with dotted-eighth chords and tied held notes; some upper notes sound up to a 16th early. These are the only 7 mismatches in the note check.
- Theme and Var. I-III compared with the scan by eye.
- Copyright: Paganini (d. 1840); PD.

### beethoven-romance-2: Beethoven, Romance No. 2 in F, Op. 50 (solo part)
- Source: Mutopia (PD), from the Breitkopf Werke (IMSLP #00839).
- Cross-check: solo part IMSLP #19977. Tutti bars are rests; the solo comes back in bar 20, as in the Breitkopf score. The modern part's bar numbers are one off from that score.
- Copyright: Beethoven (d. 1827); PD.

### mozart-nachtmusik-1: Mozart, Eine kleine Nachtmusik, I. Allegro (violin 1)
- Source: Mutopia (PD). Cross-check: score IMSLP #01776; bars 1-14 compared and match.
- DOUBT: bar 21 is written as single notes, but the score shows double stops there. The Mutopia source has a MIDI-only branch with trills; I used the written-out notes instead.
- Copyright: Mozart (d. 1791); PD.

### vivaldi-spring-1: Vivaldi, Spring RV 269, I. Allegro (solo violin)
- Source: Mutopia (CC BY-SA 3.0), from the Le Cène c.1725 parts. Some LilyPond syntax was fixed so it compiles.
- Cross-check: Le Cène print, IMSLP #310699; only page 1 compared by eye (DOUBT: the rest was checked only against the LilyPond source).
- Copyright: Vivaldi (d. 1741); PD.

### bach-air-g-string: Bach/Wilhelmj, Air on the G String
- Source: Bach BWV 1068 violin I from Mutopia (CC BY-SA 3.0, BG). Transposed down a ninth to C major, as Wilhelmj does.
- Cross-check: Wilhelmj's edition (Raabe & Plothow, IMSLP #67269).
- DOUBT: Wilhelmj writes out some of Bach's ornaments (e.g. bar 2, a trilled double-dotted note); my file keeps Bach's grace-note appoggiaturas.
- Copyright: Bach (d. 1750), Wilhelmj (d. 1908); PD.

### massenet-meditation: Massenet, Méditation from Thaïs (Marsick's violin-and-piano transcription)
- Source: violin part, Paris: Heugel 1894, plate H. et Cie 9625, IMSLP #935755
  (https://imslp.org/wiki/Tha%C3%AFs_(Massenet,_Jules)). Transcribed by eye.
- Cross-check: MIDI by P. Gouin, IMSLP #284218, solo track. 323 vs 327 notes, sequence ratio 0.988.
  The differences: Gouin repeats the tied a'' (bar 64-65); the final bars differ (Gouin follows the orchestral ending, the Marsick part ends on a harmonic A, `D4 a4 | a8`); in bars 8/45 Gouin re-strikes the b'. I untied b' there, matching the print's tenuto marks.
- Decisions: the 32nd triplets are written as `(3:2:2a2g` etc. (a quarter + eighth in triplet time); dynamics and fingerings omitted.
- Copyright: Massenet (d. 1912), Marsick (d. 1924), published 1894; PD.

### saint-saens-swan: Saint-Saëns, The Swan (violin version)
- Source: "Transcription pour violon ou flûte", Paris: Durand & Schoenewerk n.d. [1888], plate D.S. 3891, IMSLP #27110
  (https://imslp.org/wiki/Le_carnaval_des_animaux_(Saint-Sa%C3%ABns,_Camille)). This print already puts the cello melody an octave up, so I did not transpose anything myself.
- Cross-check: MIDI by M. Packham, IMSLP #183790. Every pitch matches; the only differences are the MIDI re-striking notes the print ties (bars 3, 5, 7, 9, 11, 13, 19, 27).
- Decisions: the ties follow the print (zoomed: separate tie arcs from the half note to the eighth). The intro bar and the final bar are rests.
- Copyright: Saint-Saëns (d. 1921), published 1887/88; PD.

## Skipped
- Elgar, Salut d'amour: a PD source was found (Schott London 1899, plate 3271, IMSLP #922157; Mainz 1890 part #773579). I transcribed about 40 bars, then stopped at the 20-minute limit. The page is dense, with harmonics and low-register passages, and the only MIDI on IMSLP is a wind-band arrangement, unusable as a cross-check. No file was written. Elgar died in 1934, so the piece is PD and can be redone.
- Monti, Csárdás: the first edition is PD (Ricordi 1904; violin part IMSLP #680699; Monti d. 1922). There is no machine-readable PD source; the about-130-bar transcription by eye did not fit the time limit.
- Brahms, Hungarian Dance No. 5 (Joachim): no Joachim violin edition was identified on IMSLP in time.
- Schubert, Ave Maria (Wilhelmj): IMSLP search found no Wilhelmj edition in time.
- Mendelssohn, Violin Concerto Op. 64, I: too long (about 530 bars) to transcribe by eye within the limit, and there is no Mutopia solo part.
- Gluck, Melody from Orfeo: the famous version is Kreisler's (copyrighted, excluded); no PD Wilhelmj arrangement was found.
