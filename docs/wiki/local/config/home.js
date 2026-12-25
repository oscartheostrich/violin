// home.js — default home-page section template (RFC-astorywiki-0007)
// Usage: BIRTH Phase 2 copies this to docs/wiki/local/config/home.js; adjust
// label/type/limit for WIKI_LANG and the type system the wiki actually uses.
//
// Note (RFC-memex-0102): the type/types field of a HOME_SECTIONS entry may be
// any type value; it is not restricted to what TYPE_LABELS registers in
// types.js. The two files are semantically independent — one decides which
// pages the home page shows, the other only how a label reads.

// Default number of cards per home-page section, used when a HOME_SECTIONS
// entry sets no limit of its own.
export const HOME_CARD_LIMIT = 10;

// Maximum extra cards revealed when the reader expands a section. Anything
// beyond this is not rendered; a "N more →" link to the Special:AllPages
// browser takes its place.
export const HOME_MAX_EXPANDED = 20;

// Page types kept out of the home page's entity-card candidate pool.
//
// The test is "is this type a content entity", not "should it be shown".
// Excluded does not mean absent from the home page: list has its own
// dedicated area (see aggregationPages in plugins/home/index.js, which reads
// allPages directly and ignores this set) and is simply rendered as a plain
// link rather than an entity card.
//
//   chapter   a carrier of source text, not a distilled knowledge entity
//   list      a query aggregation page built by QRY2; navigational, and it has
//             its own aggregation area
//   meta      the About page (a book's source, edition, license) — not the
//             book's content
//   overview  the legacy predecessor of meta, kept for existing wikis
//             (new wikis have used meta since 2026-08-04)
//
// Adding a content type does not require touching this set; only a new
// "non-entity" type does.
export const SKIP_TYPES = new Set(['chapter', 'list', 'meta', 'overview']);

// Page ids for the home page's preface and appendix areas. Fill in as needed;
// an empty list means the area is not rendered.
export const PREFACE_IDS = ['_TOC_'];
export const APPENDIX_IDS = [];

// Pages to push to the home page (a display intent, not a quality claim).
// Formerly CORE_FEATURED; the engine still reads the old name.
export const PINNED = [];

// A HOME_SECTIONS entry needs only label / type / pinnedOnly / limit (pinnedOnly was featuredOnly).
// The `tag: null` found in early templates is a dead field — plugins/home/index.js
// never reads it. Do not write it in a new wiki.
//
// The `label` values below are the **English defaults**. A section heading is
// the wiki's own editorial choice, not a type name, so it is not taken from the
// i18n table: BRH21 sets it per wiki (`.en.md` / `.zh.md` variants).
export const HOME_SECTIONS = [
  { label: 'Composers', type: 'composer', pinnedOnly: false, limit: 12 },
  { label: 'Works', type: 'work', pinnedOnly: false, limit: 12 },
  { label: 'Collections and Methods', type: 'collection', pinnedOnly: false, limit: 8 },
];

// ⚠️ DISCLAIMER is no longer rendered by the engine (the footer already
// carries the license text). An existing wiki's home.js may still export it;
// that is kept only for compatibility and a new wiki need not write it.
