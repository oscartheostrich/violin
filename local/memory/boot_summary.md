---
wiki: 小提琴谱库
boot_completed: 2026-12-22
phases: 0–10
---

# Boot 复盘总结

## 基本统计

| 指标 | 数量 |
|------|------|
| 导入章节 | 103 个（4 卷 ABC 乐谱） |
| PN 赋号段落 | 431 条（328 条正文/列表段 + 103 个 ABC 代码块 VVV-NNN-C001） |
| Pilot 页面 | 1 个（1 种类型：work） |
| 提交 RFC（boot 期间） | 0 个；提交 case 1 条（memex#2539） |

## RFC 清单

| 编号 | slug | status | 目标文件 | 一句话描述 |
|------|------|--------|---------|-----------|
| — | 无 | — | — | boot 期间未提交 RFC；领域判定 case 见 https://github.com/baojie/memex/issues/2539 |

## Pilot 流程发现

### 基因层问题

| 基因 | 问题描述 | 处置 |
|------|---------|------|
| SCN27 / EVV5 / EVV6 | 本 wiki 走纯手动路径（BRH69 skipped），未执行批量循环 | 无需处理 |

### Boot 流程层问题

| Phase | 问题描述 | 处置 |
|-------|---------|------|
| Phase 7–9 | 领域目录无音乐/乐谱类 Profile，按通用类型自建 work/composer/collection 并在 BRH200 上报 case | 已提交 case（#2539） |
| Phase 9 | BRH69 批量路径对 1 篇 pilot 页过重，选择纯手动路径 | 已记 `--trigger-verdict` |

### 脚本/规范层问题

| 文件 | 问题描述 | 处置 |
|------|---------|------|
| `wiki/scripts/pn_structure_verify.py` | A5 第二遍扫描未跳过代码围栏，ABC 代码块内文本被误报「段首遗漏 PN」（1774 处全在围栏内，围栏外 0 处） | housekeeping_queue H-P2，日后提 RFC |

## EVV Pilot 类型汇总

| 类型 | 质量指标 | 模板主要改动（1–2条结构性变更） | 遗留问题 |
|------|---------|-------------------------------|---------|
| work | 4 处 PN 引注（1-010-001/002/003/C001）、1 个 wikilink、CHK7 七项 PASS；`quality` 字段由已弃用的档位判据产出、当前为 null | 无（MTD5 冷启动模板待 GROW 首个 W9 由 MTD3 复核） | 无 |

> 纯手动路径：数据来自 pilot 页、`docs/wiki/pages.json` 与 `logs/butler/type-survey.md`；BRH201 已按 trigger 记 skipped，无 EVV5 日志可引。

## Pilot 信息组织核心洞察

经过 1 种类型、1 个 Pilot 页面（纯手动路径），本次 boot 在信息组织层面形成以下核心认知：

**结构稳定性**
- 目录型 wiki 的 work / composer / collection 模板与 chapter 页互补：chapter 承载可练的 ABC 谱与版本证据，work 页承载作品号、原版链接与版权依据。
- 乐谱说明的全部事实可从章节 PN 段落与 ABC 头字段直接取证，适合「每句有据」。

**类型间共性与差异**
- work / collection / composer 共同依赖卒年与出版年版权字段，差异在 `imslp`/`mutopia`/机器可读格式字段的密集度。
- 本 wiki 的 chapter 页含 ABC 代码围栏整块作一个 PN，与纯文本语料不同，工具需跳过围栏（已在 pn_structure_verify A5 发现缺口）。

**最易忽略的内容维度**
- 机器可读格式与许可证字段容易漏写；`catalog.json` 是机器接口，须与页面前缀一致。
- 版权判断须同时核作曲家/编曲者卒年与底本出版年，模糊者记 `data/copyright-review.md`。

**对 butler 使用 NEW1 建页的启示**
- 建 work/composer/collection 页前先从 `data/pn-source/` 与 ABC 元数据取证，再按模板填 frontmatter。
- 新收录曲目优先找机器可读源（Mutopia LilyPond、OpenScore CC0、MusicXML/.mxl、ABC、**kern、MIDI），PDF 扫描排后。
- 每个新增曲目都要同步更新 `docs/wiki/data/catalog.json` 与 ABC 发布副本。

## EVV5/EVV6 遗留问题

纯手动路径无 EVV 日志，本次 Pilot 无遗留问题。

## 经验总结

语料是目录型 ABC 乐谱时，先以 BRH200 上报领域信号、按 MTD5 设计 work/composer/collection 模板，再用纯手动 pilot 页验证 CHK7；共享脚本的代码围栏误报需在本地验收报告里逐项说明，不阻断上线。
