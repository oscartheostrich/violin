---
type: chapter
bootstrap: true
based_on: 语料实测（BRH56 全部 103 个 ABC 曲目文件头部元数据与 corpus/raw/notes）；103 页已建，待 GROW 首个 W9 由 MTD3 复核
---

# chapter（章节 / 单曲乐谱页）图式模板

> **未经建页验证**：MTD5 冷启动产出，待 GROW 首个 W9 由 MTD3 复核。

每首 ABC 乐谱占一个 chapter 页，是站点正文的基本单元。

## 标准节结构

| H2 节 | 必选 | 说明 |
|---|:---:|---|
| `## 版本与来源` | 必选 | 底本、编订者、IMSLP/Mutopia 编号与核对情况 |
| `## 乐谱（ABC）` | 必选 | 带 `pn=VVV-NNN-C001` 的 ABC 代码围栏块，整块视为一个段落 |
| `## 版权说明` | 必选 | 作曲家/编曲者卒年、出版年依据与许可证 |

## frontmatter

| 字段 | 必填 | 取值域 | 说明 |
|---|:---:|---|---|
| `label` | 是 | 中文曲名 | 页面标题与 wikilink 目标 |
| `en_name` | 是 | 英文曲名 | ABC `T:` 或来源英文名 |
| `composer` | 是 | 作曲家署名 | ABC `C:` 字段原文 |
| `key` | 否 | 调性 | ABC `K:` 字段 |
| `meter` | 否 | 拍号 | ABC `M:` 字段 |
| `rhythm` | 否 | 曲式类别 | 可选 |
| `source` | 否 | 底本说明 | ABC `S:` 字段 |
| `transcriber` | 否 | 记谱整理者 | 出自来源笔记 |
| `license` | 是 | 许可证文本 | 公有领域或 CC BY-SA 等 |
| `format` | 是 | `ABC` | 当前均为 ABC |
| `abc` | 是 | `data/abc/<file>.abc` | 站点发布副本路径 |
| `work_id` | 否 | ASCII slug | 对应 JSON 谱目 id |
| `vol_title` | 否 | 卷名 | 所属分卷 |

## 写作约束

- ABC 代码块不得改写，与 `corpus/raw/<file>.abc` 一致。
- 段落 PN 由 `assign_pn.py` 按 `pn_prefix` 赋予；不要手写 PN。
- 版权说明只陈述可核验的卒年与出版年，不写推测。

## 质量评分标准

- PN 引注下限：沿用默认（1）；本 wiki 以 `pn-source` 与章节正文为检索源。
- 篇幅不写死固定字数，按 `ref/spec/page-length-target.md` 动态公式。

## 插图引用规范

不适用。
