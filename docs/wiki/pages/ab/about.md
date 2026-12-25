---
id: about
type: meta
label: About this site
zh_name: 关于本站
aliases:
- 关于本站
description: 'Violin Score Library — a public-domain catalogue of violin music with scores you can read on the page and download'
---
# About this site

The Violin Score Library collects violin music that is in the public domain: classical favourites, études and method books. Each work has a page giving the composer, opus number and source edition, with links to the original editions on IMSLP, Mutopia and similar sites. Wherever a machine-readable score is available, the site also offers it as ABC, MusicXML or LilyPond, ready to import into a practice app. ABC scores are drawn as staff notation directly on the page, with the ABC source one click away.

## Sources

The ABC scores come from transcriptions checked for the intune practice app (103 pieces: classical favourites, études, children's songs and folk fiddle tunes), all made from public-domain editions; sources and copyright notes are in `corpus/raw/notes/` in the repository. The site also holds 156 LilyPond sources of violin music from the Mutopia Project (99 public domain, the rest CC BY or CC BY-SA; attribution is in the catalogue's source and license fields). Catalogue entries also draw on public metadata from IMSLP and Mutopia.

## Finding your way

- [[Index of Classical Violin Composers]]: the 27 composer pages, arranged by period.
- [[Violin Études and Methods]]: collections by Wohlfahrt, Kayser, Kreutzer, Fiorillo and others.
- [[Book Contents]]: all 103 score pages in four volumes.
- Each composer page lists violin works, the copyright basis and links to original editions.

## Using the scores

- Every score page shows the music, its source edition and license, with a download link.
- The machine-readable catalogue is at https://baojie.github.io/violin/wiki/data/catalog.json (259 entries): 103 in ABC, 133 in MusicXML (converted directly from Mutopia's LilyPond sources, keeping only the first part, with real double stops kept and enharmonics respelled to the key signature) and 23 in LilyPond only. Each entry gives the id, Chinese and English titles, composer, opus, score URL, original-edition link, license and format; for MusicXML entries, `verified` means the pitches and durations were checked note by note against Mutopia's own MIDI (true for 109, false for 24).
- ABC files: https://baojie.github.io/violin/wiki/data/abc/ (one `<id>.abc` per piece). MusicXML (.mxl): https://baojie.github.io/violin/wiki/data/musicxml/ (`mutopia-<n>.mxl`). LilyPond mirror: https://baojie.github.io/violin/wiki/data/lilypond/ (`mutopia-<n>.ly` or `.zip`).
- The other 23 Mutopia entries have LilyPond source only: 12 failed to compile (mostly large ensemble or opera scores, or old syntax) and 11 have no violin part (viola, piano, horn quintet and so on).
- All score URLs and metadata may be used freely for practice and teaching.

## Copyright

This site collects only works out of copyright: the composer and any arranger died at least 70 years ago (before 1956), and the source edition was published before 1931. Encodings from Mutopia follow the attribution and share-alike terms of CC BY-SA or CC BY. Scanned PDFs are not mirrored; the site links to IMSLP and other original sites instead. Doubtful works are recorded in `data/copyright-review.md` and kept out of the catalogue.
