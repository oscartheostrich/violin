/**
 * abc-score — render ```abc code blocks as staff notation (local plugin).
 *
 * For every `pre > code.language-abc` in the rendered article:
 *   - an engraved score (abcjs, loaded from a CDN on first use) is inserted
 *     above the block;
 *   - the ABC source itself is folded into a <details> element the reader can
 *     open;
 * The block keeps its PN anchor and line numbers, so citations such as
 * (1-001-C001) still land on it. If abcjs fails to load, the source is left
 * open and nothing else changes.
 */

const PLUGIN_NAME = 'abc-score';
const ABCJS_CDN = 'https://cdn.jsdelivr.net/npm/abcjs@6.4.4/dist/abcjs-basic-min.js';

// Compliant bilingual table (content-i18n §9 class A).
const STRINGS = {
  show_source: { en: 'ABC source (click to expand)', zh: 'ABC 原文（点击展开）' },
  render_failed: { en: 'The score could not be drawn; the ABC source is shown below.', zh: '五线谱未能绘出，下方是 ABC 原文。' },
};

let abcjsPromise = null;

function loadAbcjs() {
  if (window.ABCJS) return Promise.resolve(window.ABCJS);
  if (abcjsPromise) return abcjsPromise;
  abcjsPromise = new Promise((resolve, reject) => {
    const s = document.createElement('script');
    s.src = ABCJS_CDN;
    s.onload = () => (window.ABCJS ? resolve(window.ABCJS) : reject(new Error('abcjs missing after load')));
    s.onerror = () => { abcjsPromise = null; reject(new Error(`Failed to load: ${ABCJS_CDN}`)); };
    document.head.appendChild(s);
  });
  return abcjsPromise;
}

function ensureStyles() {
  if (document.getElementById('abc-score-style')) return;
  const st = document.createElement('style');
  st.id = 'abc-score-style';
  st.textContent = `
  .abc-score { margin: 12px 0 8px; padding: 8px 4px; background: #fff; border-radius: 6px;
               border: 1px solid var(--border, #ddd); overflow-x: auto; }
  .abc-score svg { max-width: 100%; height: auto; }
  .abc-score svg, .abc-score svg * { color: #111; }
  .abc-source { margin: 4px 0 12px; }
  .abc-source > summary { cursor: pointer; color: var(--fg-muted, #666); font-size: 0.92em; }
  .abc-source[open] > summary { margin-bottom: 6px; }
  .abc-score-error { color: var(--fg-muted, #666); font-style: italic; }
  `;
  document.head.appendChild(st);
}

/** The ABC text of a rendered code block (code-pn wraps each line in spans). */
export function blockText(code) {
  const lines = code.querySelectorAll('.code-text');
  if (lines.length) return [...lines].map(l => l.textContent).join('\n');
  return code.textContent;
}

/**
 * The tune as engraved: title (T:) and source (S:) header lines are dropped
 * because the page already shows them, and long ones overflow the score.
 * Only the header block (before the first body line) is touched.
 */
export function forDisplay(abc) {
  let inHeader = true;
  return abc.split('\n').filter(line => {
    if (!inHeader) return true;
    if (/^K:/.test(line)) { inHeader = false; return true; }
    return !/^[TS]:/.test(line);
  }).join('\n');
}

function tr(core, key) {
  const lang = String(core?.lang || 'en').startsWith('zh') ? 'zh' : 'en';
  return STRINGS[key][lang];
}

async function enhance(core, articleEl) {
  const blocks = [...articleEl.querySelectorAll('pre > code.language-abc')]
    .filter(code => !code.closest('.abc-source'));
  if (!blocks.length) return;
  ensureStyles();

  const targets = blocks.map(code => {
    const pre = code.parentElement;
    const score = document.createElement('div');
    score.className = 'abc-score';
    const details = document.createElement('details');
    details.className = 'abc-source';
    const summary = document.createElement('summary');
    summary.textContent = tr(core, 'show_source');
    pre.before(score);
    pre.before(details);
    details.append(summary, pre);
    // A PN deep link to the block opens its source.
    if (pre.id && location.hash.includes(pre.id)) details.open = true;
    return { code, score, details };
  });

  let ABCJS;
  try {
    ABCJS = await loadAbcjs();
  } catch (err) {
    console.warn(`[${PLUGIN_NAME}]`, err);
    for (const t of targets) failed(core, t);
    return;
  }
  for (const t of targets) {
    try {
      ABCJS.renderAbc(t.score, forDisplay(blockText(t.code)), {
        responsive: 'resize',
        add_classes: true,
        staffwidth: 740,
        wrap: { minSpacing: 1.8, maxSpacing: 2.7, preferredMeasuresPerLine: 4 },
      });
    } catch (err) {
      console.warn(`[${PLUGIN_NAME}] render failed`, err);
      failed(core, t);
    }
  }
}

function failed(core, { score, details }) {
  score.className = 'abc-score-error';
  score.textContent = tr(core, 'render_failed');
  details.open = true;
}

export default {
  name: PLUGIN_NAME,
  version: '1.0.0',
  description: 'Render ABC code blocks as staff notation with a collapsible source',
  description_zh: '把 ABC 代码块渲染成五线谱，原文折叠可展开',

  init(core) {
    document.addEventListener('wiki:pageRendered', e => {
      const el = e.detail?.articleEl || document.getElementById('article');
      if (el) enhance(core, el);
    });
  },
};
