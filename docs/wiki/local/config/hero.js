// hero.js — home hero text (statically imported by the hero/home/search plugins).
// WIKI_LANG = en
export const EYEBROW   = 'Classical · Public domain · Ready to practise';
export const TITLE     = 'Violin Score Library';
export const TAGLINE   = 'Public-domain violin repertoire, études and method books, linked to the original editions on IMSLP / Mutopia, with scores you can read on the page and download as ABC or MusicXML';
export const DOC_TITLE = 'Violin Score Library — a public-domain catalogue of violin music';
export const SEARCH_PLACEHOLDER     = 'Search works, composers or études…';
export const SEARCH_PLACEHOLDER_FTS = 'Full-text search…';

// 'card' for a single volume, 'strip' for several (BOOK_META with 2+ entries).
export const BOOK_DISPLAY = 'strip';
export const BOOK_META = [
  { label: 'Vol. 1 Classical Favourites', subtitle: '13 pieces · Bach, Beethoven, Mozart, Paganini and more', min: 1, max: 13 },
  { label: 'Vol. 2 Études and Methods', subtitle: '34 pieces · Wohlfahrt, Kayser, Kreutzer, Fiorillo', min: 1, max: 34 },
  { label: 'Vol. 3 Children\'s Songs and Carols', subtitle: '22 pieces · nursery tunes, carols and folk songs', min: 1, max: 22 },
  { label: 'Vol. 4 Folk Tunes and Dances', subtitle: '34 pieces · Irish, British and American fiddle tunes', min: 1, max: 34 },
];
