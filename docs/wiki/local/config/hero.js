// hero.js — home hero text (statically imported by the hero/home/search plugins).
// WIKI_LANG = zh
export const EYEBROW   = '古典 · 无版权 · 可练习';
export const TITLE     = '小提琴谱库';
export const TAGLINE   = '收集无版权的小提琴名曲、练习曲与教程，链向 IMSLP / Mutopia 原版，并提供可直接导入练习的 ABC 谱';
export const DOC_TITLE = '小提琴谱库 — 古典小提琴无版权谱目';
export const SEARCH_PLACEHOLDER     = '搜索作品、作曲家或练习曲…';
export const SEARCH_PLACEHOLDER_FTS = '全文检索…';

// 'card' for a single volume, 'strip' for several (BOOK_META with 2+ entries).
export const BOOK_DISPLAY = 'strip';
export const BOOK_META = [
  { label: '第一卷 古典名曲', subtitle: '13 首 · 巴赫、贝多芬、莫扎特、帕格尼尼等', min: 1, max: 13 },
  { label: '第二卷 练习曲与教程', subtitle: '34 首 · 沃尔法特、开塞、克莱采尔、费奥里洛', min: 1, max: 34 },
  { label: '第三卷 儿童歌曲与圣诞曲', subtitle: '22 首 · 传统儿歌、颂歌与民歌', min: 1, max: 22 },
  { label: '第四卷 民间与舞曲', subtitle: '34 首 · 爱尔兰与英美传统曲调', min: 1, max: 34 },
];
