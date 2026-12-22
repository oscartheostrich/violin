// infobox.js — field labels and groups for the page infobox.
// WIKI_LANG = zh
export const FIELD_LABELS = {
  label: '名称',
  description: '简述',
  en_name: '英文名',
  composer: '作曲家',
  composer_en: '作曲家（英文）',
  opus: '作品号',
  catalog: '目录号',
  year: '创作年份',
  published: '出版年份',
  era: '时期',
  nationality: '国籍',
  born: '出生',
  died: '逝世',
  genre: '体裁',
  instrument: '乐器',
  collection: '所属曲集',
  key: '调性',
  movements: '乐章',
  license: '许可证',
  source: '来源版本',
  imslp: 'IMSLP 原版',
  mutopia: 'Mutopia',
  abc: 'ABC 谱',
  musicxml: 'MusicXML',
  format: '格式',
  difficulty: '难度',
  teacher: '作者/编者',
};
export const INFOBOX_SKIP = new Set(['id', 'type', 'quality', 'tags', 'coords', 'aliases']);
export const FIELD_GROUPS = [
  { label: '基本信息', fields: ['label', 'description', 'en_name', 'composer', 'opus', 'catalog', 'year', 'genre'] },
  { label: '作曲家', fields: ['composer_en', 'born', 'died', 'nationality', 'era'] },
  { label: '谱面与版本', fields: ['instrument', 'collection', 'key', 'movements', 'published', 'source', 'format', 'difficulty'] },
  { label: '资源与许可', fields: ['imslp', 'mutopia', 'abc', 'musicxml', 'license'] },
];
