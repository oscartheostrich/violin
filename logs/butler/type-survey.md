---
date: 2026-12-22
phase: birth-phase7
step: BRH55/BRH56
---

# 小提琴谱库 — 领域判定与实体类型勘探

## 领域判定（BRH55）

- 已读 `ref/domain/README.md` 注册表（Investment / self-help / epic-fantasy / detective-fiction / wuxia / science-fiction / xianxia / computer-science / tomb-raiding / literary-nonfiction / literary-fiction / political-theory）。
- 本 wiki 语料为 103 首无版权小提琴 ABC 乐谱（古典名曲、练习曲、儿歌、民间舞曲），**不匹配任何已注册领域**：没有叙事文本、没有投资/技术/历史主题，故不加载 domain Profile，走通用流程。
- 结论：`domain=<none>`，`CORPUS_SCOPE=general`。`PN_CITATION_MIN._DEFAULT` 用全局默认 1，不写 config.md。

## 实体类型勘探（BRH56 / SCN23）

语料正文来自 ABC 文件头部元数据（`% en:`、`% zh:`、`C:`、`S:`、`K:`、`M:`），无叙述体章节文本。可抽出的实体类型与估算数量：

| 类型 | 估算数量 | 依据 | 典型实例 |
|------|---------|------|---------|
| `chapter` | 103（已全量建页） | `data/chapter_map.json` 103 条 ABC 曲目 | 巴赫/威廉密《G弦上的咏叹调》、帕格尼尼：第24首随想曲 |
| `composer` | 约 30–37 | ABC `C:` 字段 37 个不同取值，去掉 `Trad.`/民间来源后约 30 位具名作曲家；另含计划收录的 IMSLP 名家 | 巴赫、贝多芬、莫扎特、帕格尼尼、维瓦尔第、克莱采尔、沃尔法特 |
| `collection` | 约 10–15 | 练习曲集/曲集：Kreutzer 42 Studies、Kayser Op.20、Wohlfahrt Op.45、Ševčík、Mazas、Rode、Fiorillo、Dont 等 | Kreutzer 42 Studies |
| `work` | 数百（目录页） | 无版权古典小提琴曲目（含 BWV、Op. 编号等） | 巴赫无伴奏小提琴奏鸣曲与组曲 BWV 1001–1006 |
| `list` | 约 5–10 | 分类目录/索引页（作曲家目录、练习曲目录、原版链接目录） | 古典名曲目录 |
| `meta` | 1 | 站点 About 页 | `about` |
| `overview` | 1 | 目录/综述页 | `_TOC_` |

主要类型权重：work / composer / collection 是目录型站点的核心，chapter 是现有 103 首 ABC 乐谱的载体，list/meta/overview 为结构性页面。

## 阶段计划

- 现有页面：103 chapter + 1 meta + 1 overview。
- 后续（BRH57 起）：建 composer / collection / work 页面，生成机器可读 `docs/wiki/data/catalog.json`，并补收能获取的机器可读乐谱（Mutopia LilyPond、OpenScore CC0、MusicXML/.mxl、Humdrum **kern、MIDI）。
