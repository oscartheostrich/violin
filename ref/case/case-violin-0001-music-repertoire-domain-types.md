# CASE-VIOLIN-0001: 古典小提琴谱库：domain=none，BRH58 出现 work / composer / collection 等目录型专属类型

- **Date**: 2026-12-22
- **Issue**: https://github.com/baojie/memex/issues/2539
- **Source wiki**: violin
- **相关 RFC**: 无
- **Labels**: A 新领域信号

---

## TLDR

**例子**：violin wiki（小提琴谱库）在执行 BRH55 时逐个对照 `ref/domain/README.md` 的 12 个已注册领域（投资、致用、奇幻、侦探、武侠、科幻、仙侠、计算机、盗墓、纪实散文、现实小说、政治理论），语料是 103 首无版权古典小提琴 ABC 乐谱（巴赫、帕格尼尼、克莱采尔、儿歌、民间舞曲），**一个都不匹配**（domain=none）。BRH58 为它设计了 `work`（音乐作品）、`composer`（作曲家）、`collection`（曲集/练习曲集）三个通用五类无法覆盖的类型。

**说人话**：memex 的领域目录目前全是"书"类领域，遇到乐器谱库（以及大概率其他艺术/乐谱/手工艺目录型 wiki）时没有可加载的 Profile，类型体系只能本地自建。

## 发生了什么

- BRH55 判定：`domain=none`，`CORPUS_SCOPE=general`，理由记录在 `logs/butler/type-survey.md`。
- BRH56 勘探：语料为 103 个 ABC 文件头的元数据（`% en:`、`% zh:`、`C:`、`S:`、`K:`、`M:`），无叙述体章节。
- BRH58 设计的专属类型（MTD5 冷启动，`local/template/<type>-schema.md`）：
  - `work`：music work, frontmatter `label` `en_name` `composer` `opus` `catalog` `year` `published` `genre` `instrument` `key` `movements` `collection` `source` `format` `abc` `musicxml` `imslp` `mutopia` `license` `difficulty` `work_id`；标准节 `作品概况` / `版本与出版` / `原版链接` / `机器可读谱`。
  - `composer`：frontmatter `label` `en_name` `nationality` `born` `died` `era` `license`；标准节 `生平` / `小提琴作品` / `版本与版权依据` / `机器可读谱源`。
  - `collection`：frontmatter `label` `en_name` `teacher` `opus` `instrument` `year` `published` `genre` `difficulty` `format` `imslp` `mutopia` `license`；标准节 `曲集概况` / `曲目与收录` / `版本与版权依据` / `原版与机器可读谱源`。
- 其余类型 `chapter`（章节/单曲页，103 页）、`list`、`meta`、`overview` 已在 `docs/wiki/local/config/types.js` 注册。
- 特殊约束：版权门槛是「作曲家和编曲者去世满 70 年且底本 1931 年前出版」；语料含 ABC 乐谱代码围栏块（整体作为一个段落，带 `pn=VVV-NNN-C001`），与纯文本语料不同。

## 为什么值得记一笔

A 支新领域信号：若后续有音乐/乐谱/曲谱类 wiki，`work` / `composer` / `collection` 很可能反复出现，值得考虑注册 Music / Repertoire Profile 或把目录型艺术类类型纳入公共参考。当前只有 violin 一例，先记下来累积信号。
