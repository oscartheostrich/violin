# 2026-12-22 songs batch — notes (shelf `src/library/children/`)

All files: single voice, melody only, violin-friendly key, range within G3–E6.
Each rendered with `render.sh` (0 warnings) and passes `test/library.test.ts`
(the only failure in the last run is `builtin-wohlfahrt-45-21`, etudes shelf, another batch).

Source abbreviations (all archive.org scans unless IMSLP):
- **GB** = *The Golden Book of Favorite Songs* (Hall & McCreary, Chicago, 1923), archive.org/details/goldenbookoffavo00beat_0
- **HS** = *Heart Songs Dear to the American People* (Chapple, Boston, 1909), archive.org/details/heartsongsdeart00chapgoog
- **SECSK** = Dolores Bacon, *Songs Every Child Should Know* (1906), archive.org/details/songseverychilds0000dolo
- **WP** = the LilyPond score on the English Wikipedia article (fetched via the API) — cross-check only, nothing copied.

Copyright reasoning common to the GB/HS/SECSK items: book published before 1931; melody is
traditional or by a composer who died long before 1956; I used only the melody line, no arranger's harmony.

## Added (22)

| id | en / zh | primary source | cross-check | result |
|---|---|---|---|---|
| silent-night | Silent Night / 平安夜 | GB p.65 (C, 6/8) | WP *Silent Night* | all bars match the English form; the German WP version differs in small ornaments (e.g. bar 3 dotted figure) |
| auld-lang-syne | Auld Lang Syne / 友谊地久天长 | GB p.37 (F) | WP | exact match |
| long-long-ago | Bayly: Long, Long Ago / 贝利：很久以前 | GB p.34 (F), D.S. written out | HS p.435 | match. Bayly d.1839 |
| deck-the-halls | Deck the Halls / 装饰大厅 | GB p.64 (F) | **none found** (WP has no score; Excell 1916 text only) | **single source.** GB's last phrase repeats bars 3–4 (G A B G A3 G \| F2 E2 F4) instead of the modern descending "d d d d c3 B" line — kept as printed |
| hark-the-herald | Mendelssohn: Hark! The Herald Angels Sing / 门德尔松：听啊，天使高声唱 | GB pp.66–67 (G) | WP (in F) | match. Mendelssohn d.1847, Cummings adaptation 1856 |
| joy-to-the-world | Joy to the World / 普世欢腾 | GB p.71 (D, 2/4) | WP (Mason 1839) | match. Mason d.1872 |
| brahms-lullaby | Brahms: Lullaby (Op. 49 No. 4) / 勃拉姆斯：摇篮曲 | GB p.81, voice part, E♭→D | WP *Wiegenlied* | match except last bar: print has (G G/A/) where WP has a grace note; print kept, a small grace note in the print omitted. Brahms d.1897 |
| lightly-row | Lightly Row / 轻轻划 | GB p.86 (G) | SECSK p.169 (F) | match; WP *Hänschen klein* ending differs (German variant) |
| au-clair-de-la-lune | Au clair de la lune / 在月光下 | GB p.86 "At Pierrot's Door", B♭→G | SECSK pp.21–22 (G) | match; SECSK's split eighths are syllable splits, a quarter used |
| yankee-doodle | Yankee Doodle / 扬基歌 | GB p.8 (A) | SECSK pp.169–170 | verse matches; SECSK chorus is a chromatic variant (G A♭ G F♯…), so chorus only partly confirmed |
| jingle-bells | Jingle Bells / 铃儿响叮当 | GB p.120 (G) | HS pp.148–149 | bar 4 corrected to `ddcA (B2 G) D` after the cross-check; both endings checked against HS. Pierpont d.1893 |
| old-macdonald | Old MacDonald Had a Farm / 王老先生有块地 | GB p.126, B♭→G | **none found** | **single source.** Bar 8 "G3 B/A/" read with some uncertainty from the print's d/c/. GB's "chick-chick" bars differ from the modern US form |
| oh-susanna | Foster: Oh! Susanna / 福斯特：哦，苏珊娜 | HS pp.172–173 (G, 2/4) | **none found** (GB p.25 mentions it only in text; WP has no score) | **single source.** Foster d.1864 |
| swing-low | Swing Low, Sweet Chariot / 轻摇，可爱的马车 | HS p.251 (F, 2/4), D.C. al Fine written out | *Jubilee Songs* (Fisk, 1872) p.29, archive.org/details/jubileesongscomp00sewa | structure matches; small rhythmic differences in verse bars (1872 is less dotted) |
| amazing-grace | Amazing Grace / 奇异恩典 | E. O. Excell, *Hymns and Sacred Songs* (1918) No. 81, archive.org/details/hymnssacredson00exce (G, 3/4), Amen omitted | WP | match. Tune "New Britain" traditional; Excell d.1921 |
| o-come-little-children | Schulz: O Come, Little Children / 舒尔茨：来吧，孩子们 | *Favorite Christmas Songs* (Krolage, 1912), IMSLP #684894, voice part, E♭→D | WP *Ihr Kinderlein, kommet* | match except one bar: print "G2 EE" vs WP "G E G"; print kept. Schulz d.1800. The book's arranger (d.1970) is NOT used — melody only |
| o-tannenbaum | O Christmas Tree (O Tannenbaum) / 圣诞树（哦，枞树） | Bantock, *One Hundred Folksongs of All Nations* (Ditson, 1911) No. 34, IMSLP #881225 (G, 3/4) | WP | match. Traditional melody; Bantock's accompaniment not used |
| shenandoah | Shenandoah / 谢南多厄河 | R. R. Terry, *The Shanty Book* pt. 1 (Curwen, 1921, plate 2254), IMSLP #254921, voice part, E♭→D, mixed 4/4–3/4 | **none found** (WP has no score; *American Songbag* p.306 is text only) | **single source.** Terry d.1938, publ. 1921 |
| mo-li-hua | Mo Li Hua (Jasmine Flower) / 茉莉花 | John Barrow, *Travels in China* (London, 1804), p.316 "Moo-lee-wha", archive.org/details/travelsinchinaco00barr (2 sharps, ¢) | WP *Mo Li Hua* (modern, in C) | **all 16 bars match** the modern melody transposed C→G (Barrow notes it a fifth higher). Kept Barrow's key signature (K:D, melody pentatonic on G). Barrow d.1848; the tune was noted by J. C. Hüttner |
| sur-le-pont-davignon | Sur le pont d'Avignon / 在阿维尼翁桥上 | J.-B. Weckerlin, *Chansons et rondes enfantines* (Paris, 1870), p.20, voice part, archive.org/details/chansonsetrondes00weck (G, 2/4), D.C. written out | WP (which also cites Weckerlin 1870) | chorus and verse match. Weckerlin d.1910. Weckerlin's "correct" downbeat rhythm (not the common pickup form) |
| happy-birthday | Happy Birthday to You / 祝你生日快乐 | M. J. & P. S. Hill, *Song Stories for the Kindergarten* (Summy, 1896), p.3 "Good-Morning to All", IMSLP #46182 (G, 3/4) | WP *Happy Birthday to You* | same pitches; only change: each single pickup quarter split into D>D (dotted 8th + 16th) for the birthday words, as in WP. Mildred Hill d.1916, Patty Hill d.1946; the melody is PD (US court ruling 2015 also voided the claimed copyright). Noted in S: line |
| greensleeves | Greensleeves / 绿袖子 | W. Chappell, *Popular Music of the Olden Time* vol. 1 (1859), p.230, "Oldest copy" (Ballet Lute Book + Hawkins virginal transcripts), top line, archive.org/details/popularmusicov1185559chap (Em, 6/8) | **no independent second source found** (WP has no score). Chappell's own "later copy" (p.233, Beggar's Opera/Pills form) agrees in bar 2 and the cadences, differs in bar 1 (G2 G G>AB) | **single source.** Chappell's "oldest copy" ends each half on two dotted-quarter E's (E3 E3); an eighth-rest pickup to part 2 omitted. 16th-century tune, Chappell d.1888 |

## Skipped

| piece | reason |
|---|---|
| We Wish You a Merry Christmas | familiar tune first printed in Arthur Warrell's 1935 arrangement; post-1931 → copyright doubt |
| Scarborough Fair | familiar tune from the 1947 MacColl / Anderson source; older printed tunes are different melodies → copyright doubt |
| 新年好 | origin unverifiable; no pre-1931 printed source found |
| Away in a Manger (Kirkpatrick "Cradle Song") | GB prints the Mueller tune; IMSLP #404646 turned out to be a different Kirkpatrick tune; no PD print of "Cradle Song" found in time |
| Red River Valley | *American Songbag* (1927) p.160 scan clipped at the gutter; bar 2 rhythm unreadable; arr. "H. F. P." not identified |
| 送别 / Dreaming of Home and Mother (Ordway 1851) | no 1851 print found (IMSLP "Mergen 1921" is a different song); Levy / LoC not reached in time |
| London Bridge, Go Tell Aunt Rhody, Clementine, Home on the Range, Song of the Wind, Sakura, Londonderry Air | out of time. Notes: IMSLP #856104 "Go Tell Aunt Rhody" is actually *Rousseau's Dream* (Riley, NY) — the ancestor tune, not the children's form; Londonderry Air candidate Petrie 1855 (archive.org petriecollection01petr) |

## Doubts for review

1. **Single-source pieces** (no independent cross-check found): deck-the-halls, old-macdonald, oh-susanna, shenandoah, greensleeves. Remove them if a second source is mandatory.
2. deck-the-halls final phrase follows GB 1923, not the modern ending.
3. yankee-doodle chorus confirmed only in part.
4. happy-birthday: pickup rhythm adapted (D>D) from the 1896 single quarter; pitches unchanged.
5. mo-li-hua: K:D as in Barrow, though the melody is G-pentatonic; could be relabelled K:G with no note change.
