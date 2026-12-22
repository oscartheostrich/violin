// types.js — default display-label table for page types (RFC-astorywiki-0007)
// Usage: BIRTH Phase 2 copies this to docs/wiki/local/config/types.js; add or
// remove entries to match the type system the wiki actually uses per LAW.md.
//
// ⚠️ A type key must be an ASCII slug (lowercase Latin, one word or
// hyphen-joined). Chinese keys and camelCase/snake_case (CourtCase /
// court_case) are forbidden — the display name belongs in the value on the
// right and must not leak into the key. See LAW.md §4 "type naming".
//
// Note (RFC-memex-0102): this file governs only the display text of a type.
// It is NOT a whitelist of which types may appear on the home page or
// anywhere else. An unregistered type still renders normally — typeLabel()
// and typeLabels() in util.js fall back to the raw type value
// (`TYPE_LABELS[x] || x`), so nothing is hidden or blocked for being absent
// here. What appears on the home page is decided by HOME_SECTIONS in
// home.js, independently of this file.
//
// A value takes either form; the front end always reads it through
// typeMeta() / typeLabel() / typeColor() in util.js:
//   person: 'Person'                             ← label only
//   place:  { label: 'Place', color: '#44aa99' } ← with color (the graph tints
//                                                  by type) / prio (search weight)
// The two forms may be mixed. A type with no color gets a stable hue derived
// from its slug by typeColor(), so unregistered types do not collapse into one
// gray (see ref/spec/data-page-type.md §3.2).
//
// ── What earns a place here: a new wiki needs it, not "the engine can emit it"
// This table ships to **newly created wikis**. That some gene or step can emit
// a type is not a reason to list it — putting poem/year here would teach every
// new wiki to build year pages.
// See ./_README.md#types-js-inclusion for the ruling behind this line.
//
// Types the engine emits but deliberately does NOT register, each with its
// reason. This block is machine-readable: the regression corpus
// wiki/tests/test_page_taxonomy_corpus.py reads the `NOT-REGISTERED:` lines to
// tell "deliberately unregistered" apart from "forgotten" — an absence with no
// reason counts as forgotten. Domain-specific types will be distributed through
// the domain flow (a Profile per field, sent only to the wikis that need them)
// rather than added here; see ref/idea/2026-08-22-domain-specific-page-types.md.
//
//   NOT-REGISTERED: overview   — an ENTRY type for editor-written survey
//                                pages, produced only by content genes
//                                (NEW11/RCH7/NEW35), so it is a domain
//                                increment. It is NOT a legacy alias of meta:
//                                meta is for wiki meta-info pages.
//                                Background: ./_README.md#types-js-overview
//   NOT-REGISTERED: reference  — reference pages (BLK8/AFF4/NEW24/NEW26); only
//                                wikis that build a citation apparatus need
//                                them, so they are a domain increment.
//   NOT-REGISTERED: era        — period pages (NEW9/NEW35); meaningful only for
//                                historical corpora that divide into periods.
//   NOT-REGISTERED: year       — year pages (NEW26); specific to chronological
//                                corpora. A fiction wiki that builds them gets
//                                empty pages.
//   NOT-REGISTERED: timeline   — timeline pages (NEW27); same as above, and
//                                they overlap heavily with list.
//   NOT-REGISTERED: poem       — poem pages (NEW5); specific to verse corpora.
//   NOT-REGISTERED: quote      — quotation pages (NEW8); specific to corpora of
//                                maxims or recorded sayings.
//
// A wiki that wants one of these adds a line to its own
// local/config/types.js. This table is not a whitelist: an unregistered type
// displays as usual (see the RFC-memex-0102 note above).
//
// The `label` values below are English. They are values governed by WIKI_LANG,
// not UI copy: BRH18 copies this file and then sets the labels for the wiki's
// language (`.en.md` / `.zh.md` variants). A zh wiki usually needs no edit here
// — `type_<slug>` in the i18n table answers first, and the label is only the
// fallback. See ref/spec/content-i18n.md §9.2.
export const TYPE_LABELS = {
  concept: { label: 'Concept', color: '#4a90d9' },
  person: { label: 'Person', color: '#e8823a' },
  event: { label: 'Event', color: '#e04d5a' },
  place: { label: 'Place', color: '#27a97b' },
  organization: { label: 'Organization', color: '#c9a227' },
  meta: { label: 'System', color: '#27ae60' },   // meta pages (About/TOC)
  chapter: { label: 'Chapter', color: '#6c7a89' },
  list: { label: 'List', color: '#7f8c8d' },
  // How deity / identity / life / ethnic-group / insight / skill came to be
  // registered: ./_README.md#types-js-new-types
  deity: { label: 'Deity', color: '#5b4b8a' },
  identity: { label: 'Identity', color: '#a0522d' },  // roles: `父/宾客/罪人/质子/霸王`
  life: { label: 'Life', color: '#6b8e23' },      // flora and fauna: `松/鹿/犀兕/白鹿/桂`
  'ethnic-group': { label: 'Ethnic group', color: '#b5651d' },  // peoples: `匈奴/雅利安人/腓尼基人`
  // insight and skill are emitted by the engine's own steps/genes, so the
  // engine must know them (data-page-taxonomy §R2 "the producer registers").
  insight: { label: 'Insight', color: '#8e6fd8' },  // GRW70/GRW99/GRW103/GRW75/ANA2
  skill: { label: 'Method', color: '#d9709a' },    // SKL1/MTD1/SCN4/GRW100
  work: { label: '作品', color: '#8c5a3c' },
  composer: { label: '作曲家', color: '#b03a2e' },
  collection: { label: '曲集', color: '#6c3483' },
  overview: { label: '综述', color: '#5d6d7e' },
};
