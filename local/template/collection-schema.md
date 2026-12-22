---
type: collection
bootstrap: true
based_on: 语料实测（BRH56 练习曲集：Kreutzer/Kayser/Wohlfahrt/Fiorillo 等）；建页前无实例可解构，待 GROW 首个 W9 复核
---

# collection（曲集 / 练习曲集 / 教程）图式模板

> **未经建页验证**：MTD5 冷启动产出，待 GROW 首个 W9 由 MTD3 复核。

## 标准节结构

| H2 节 | 必选 | 说明 |
|---|:---:|---|
| `## 曲集概况` | 必选 | 编者、作品号、难度与教学用途 |
| `## 曲目与收录` | 必选 | 已收录到本 wiki 的曲目 wikilink 列表 |
| `## 版本与版权依据` | 必选 | 编者卒年、底本出版年与许可证 |
| `## 原版与机器可读谱源` | 可选 | IMSLP / Mutopia / OpenScore 链接 |

## frontmatter

| 字段 | 必填 | 取值域 | 说明 |
|---|:---:|---|---|
| `label` | 是 | 中文曲集名 | 唯一 |
| `en_name` | 是 | 英文名 | |
| `teacher` | 否 | 作者/编者 | 对应 ABC 来源笔记中的编者 |
| `opus` | 否 | 作品号 | |
| `instrument` | 否 | `小提琴` | |
| `year` | 否 | 年份 | |
| `published` | 否 | 出版年份 | |
| `genre` | 否 | `练习曲` `教程` | |
| `difficulty` | 否 | 难度 | |
| `format` | 否 | 可用格式 | |
| `imslp` | 否 | IMSLP 链接 | |
| `mutopia` | 否 | Mutopia 链接 | |
| `license` | 是 | 许可证 | |

## 写作约束

- 教程/练习曲的编者须核清卒年（Ševčík 1934、Kreutzer 1831 等）与底本出版年。
- 拿不准版权的单曲不入库，记入 `data/copyright-review.md`。

## 质量评分标准

- PN 引注下限：内容主体在语料目录之外，可记为 0（不设下限）。

## 插图引用规范

不适用。
