---
type: work
bootstrap: true
based_on: 语料实测（BRH56 无版权古典小提琴目录计划）+ IMSLP/Mutopia 元数据字段；建页前无实例可解构，待 GROW 首个 W9 复核
---

# work（音乐作品）图式模板

> **未经建页验证**：MTD5 冷启动产出，待 GROW 首个 W9 由 MTD3 复核。

## 标准节结构

| H2 节 | 必选 | 说明 |
|---|:---:|---|
| `## 作品概况` | 必选 | 体裁、调性、乐章、创作年代与首演 |
| `## 版本与出版` | 必选 | 重要版本、原版出版信息与编订者 |
| `## 原版链接` | 必选 | IMSLP / Mutopia 等无版权原版链接与许可证 |
| `## 机器可读谱` | 可选 | 本站 ABC / MusicXML 文件链接与格式 |

## frontmatter

| 字段 | 必填 | 取值域 | 说明 |
|---|:---:|---|---|
| `label` | 是 | 中文作品名 | 唯一 |
| `en_name` | 是 | 英文作品名 | |
| `composer` | 是 | 作曲家姓名 | 可链向 composer 页 |
| `opus` | 否 | 作品号 | 如 `Op. 24` |
| `catalog` | 否 | 目录号 | 如 `BWV 1001` |
| `year` | 否 | 创作年份 | |
| `published` | 否 | 出版年份 | 须早于 1931 或依来源判断 |
| `genre` | 否 | 体裁 | 奏鸣曲/协奏曲/练习曲等 |
| `instrument` | 否 | 乐器编制 | |
| `key` | 否 | 调性 | |
| `movements` | 否 | 乐章数或列表 | |
| `collection` | 否 | 所属曲集 | |
| `source` | 否 | 底本说明 | |
| `format` | 否 | `ABC` `MusicXML` `LilyPond` 等 | |
| `abc` | 否 | ABC 文件 URL/路径 | |
| `musicxml` | 否 | MusicXML 文件 URL/路径 | |
| `imslp` | 否 | IMSLP 链接 | |
| `mutopia` | 否 | Mutopia 链接 | |
| `license` | 是 | 许可证 | 公有领域/CC0/CC BY-SA 等 |
| `difficulty` | 否 | 难度 | |
| `work_id` | 否 | ASCII slug | 对应 JSON 谱目 id |

## 写作约束

- 版权依据写明作曲家与编曲者卒年及底本出版年；拿不准的不建页，记 `data/copyright-review.md`。
- 优先机器可读源（MusicXML/.mxl、ABC、LilyPond、**kern、MIDI、CC0 OpenScore）。

## 质量评分标准

- PN 引注下限：内容主体在语料目录之外，可记为 0（不设下限）。

## 插图引用规范

不适用。
