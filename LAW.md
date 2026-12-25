# 小提琴谱库 — 本地法律

> 宪法（`$MEMEX_ROOT/CONSTITUTION.md`）优先。本文件是宪法之下的项目特定补充规范（法源体系 L3）。
> 如有冲突，宪法优先。

---

## 一、项目基本参数

| 参数 | 值 |
|------|-----|
| Wiki 名称 | Violin Score Library（小提琴谱库） |
| WIKI_LANG | en（2026-12-24 鲍捷定：整站英文；原为 zh） |
| 本地端口 | 1685（1685 年巴赫与亨德尔出生——小提琴古典曲库的两大支柱） |
| GitHub remote | https://github.com/baojie/violin.git |
| 发布方案 | 方案 General — 普通目录，托管自选 |
| 服务器域名 | （待定） |

本地预览：`./wiki-daemon.sh start`，访问 `http://localhost:1685`。

> 不要绕开 daemon 直接跑 `serve.js`。daemon 已自动补 `--fallback` 参数。

---

## 二、语料声明

- `corpus/raw/`：从 intune 接入的已核对 ABC 谱 103 首及来源笔记 3 份，**只读，不可修改**。
- corpus 一律纳入版本控制：`corpus/raw/**` 全量 git 跟踪。
- 版权原则：仅收无版权作品——作曲家与编曲者均去世满 70 年（1956 年以前去世），且底本 1931 年以前出版。每部作品页面与 JSON 谱目写明依据与许可证。
- 不整站镜像 PDF；页面对 IMSLP / Mutopia 等原版提供链接。可练的谱转成 ABC 放仓中。

| 文件/目录 | 内容 | 文件数 | 备注 |
|-----------|------|--------|------|
| `corpus/raw/*.abc` | intune 已核对 ABC 谱（classical/etudes/children/fiddle） | 103 | 均带 `% en:` / `% zh:` 名与出处 |
| `corpus/raw/notes/` | 来源笔记与版权判断（2026-12-22-*-notes.md） | 3 | 另含 fiddle-tunes.py |

---

## 三、PN（段落编号）映射规则

> **权威分层**：PN 字符形态归 `$MEMEX_ROOT/CONSTITUTION.md` §7.1 与 `ref/spec/data-pn.md`；
> 本 wiki 有哪些章、各是什么编号归 `data/chapter_map.json`。

### 格式定义

本 wiki 的 `PN_SCHEME=volume`（4 卷 103 首，各曲目事实空间独立），使用**三段 PN（VVV-NNN-PPP）**：

```
PN = VVV-NNN-PPP
VVV                       卷段，1–4 位字母或数字（本 wiki 用 1/2/3/4）
NNN                       卷内章号，3 位数字；实际取值以 data/chapter_map.json 为准
PPP = {段号:03d}         段号，3–4 位数字
pn_prefix = VVV-NNN       每章 frontmatter 存此值
```

卷段：`1` 古典名曲、`2` 练习曲与教程、`3` 儿童歌曲与圣诞曲、`4` 民间与舞曲。
章节次序权威见 `ref/chapter-order.md`，结构表权威见 `data/chapter_map.json`。
PN 格式权威来源：`$MEMEX_ROOT/ref/spec/data-pn.md` 与 `$MEMEX_ROOT/CONSTITUTION.md` §7.1。
wiki 专属豁免：ABC 乐谱代码块整体视为一个段落，不逐音符赋 PN。

### 括号格式

**`WIKI_LANG=zh`**：

| 场景 | 格式 | 示例 |
|------|------|------|
| 章节页段首标注 | `[VVV-NNN-PPP]` | `[1-001-001]正文` |
| 实体页行内引注 | 全角 `（VVV-NNN-PPP）` | `上下文（1-001-001）` |

> **多 PN 一律拆成独立括号**：`（PN1）（PN2）`，不得合并。判据以引擎 `wiki/scripts/pn_patterns.py` 为准。

### NNN 分配表

| VVV-NNN | page_id | 类型 | 说明 |
|---------|---------|------|------|
| 1-001…1-013 | 见 `ref/chapter-order.md` | chapter | 第一卷 古典名曲（13 首） |
| 2-001…2-034 | 见 `ref/chapter-order.md` | chapter | 第二卷 练习曲与教程（34 首） |
| 3-001…3-022 | 见 `ref/chapter-order.md` | chapter | 第三卷 儿童歌曲与圣诞曲（22 首） |
| 4-001…4-034 | 见 `ref/chapter-order.md` | chapter | 第四卷 民间与舞曲（34 首） |

> ⚠️ 本表是人读摘要，不权威；权威是 `data/chapter_map.json` 与 `ref/chapter-order.md`。

---

## 四、页面类型

本 wiki 使用以下页面类型：

| 类型 | 说明 | 示例 |
|------|------|------|
| `chapter` | 原文章节页（从语料切分）| 巴赫《无伴奏小提琴奏鸣曲》指南 |
| `work` | 单部音乐作品页（作曲家、作品号、版本、原版链接、ABC） | 帕格尼尼《第24首随想曲》 |
| `composer` | 作曲家页 | 巴赫、维瓦尔第 |
| `collection` | 曲集/练习曲集/教程 | Kreutzer 42 Studies |
| `list` | 列表页（分类目录、索引） | 练习曲目录 |
| `meta` | 结构性/系统页面（About 页等） | About 页 |
| `overview` | 编辑者手工写的综述页 | 古典小提琴曲目入门指南 |

> ⚠️ 所有从语料切分的页面均使用 `type: chapter`；禁止使用 `document` 等不兼容类型。
> About 页的 type 必须是 `meta`。

### 类型命名约定

`type` 值是 ASCII slug，全小写，多词用连字符。显示名称在 `types.js` 的 `TYPE_LABELS` 中定义。

---

## 五、页面 slug 命名规范

> **2026-12-24 鲍捷定：网址用英文。** 本站 WIKI_LANG=en，页面 id 一律用 ASCII（小写、连字符），中文版按 memex `content-page-lang` 写在同一文件（`translations.zh` + `<!-- lang: zh -->`）。

| 页面 | id 规则 | 示例 |
|------|---------|------|
| 乐谱页（chapter） | 与谱目 `work_id` / ABC 文件名相同 | `bach-air-g-string` |
| 作曲家页 | 姓氏（去变音符） | `bach`、`saint-saens`、`dvorak` |
| 曲集页 | 姓氏 + 作品号 | `kreutzer-42-etudes`、`wohlfahrt-op45` |
| 列表页 | 英文短语 | `composer-index` |

- 旧的汉字 id 保留为重定向页（`type: redirect`，标题带 `(old URL)`），旧链接仍能打开；新链接一律写新 id。改名脚本：`local/script/ascii_ids.py`。
- 机器可读谱目 `docs/wiki/data/catalog.json` 的 `page_id` 已随之改为新 id。
- 实体页行内 PN 引注用半角 `(VVV-NNN-PPP)`。

---

## 六、Corpus 只读声明

任何 skill、脚本、Claude 操作，均**禁止修改** `corpus/` 目录下的任何文件。
如需标注，写入 `data/` 目录，不得回写 corpus。

**例外**：BIRTH Phase 3（`BRH29` 起，语料准备与校对）期间允许向 `corpus/` 写入。
Phase 3 最后一次提交后恢复只读，后续阶段（Phase 4 起）不再写入。

---

## 七、提交门控

- 直接 `git commit` 被 deny 拦截
- 授权/Skill 提交统一走：`bash wiki/scripts/skill_commit.sh`

---

## 八、Frontmatter 书写规范

**YAML 值含冒号或引号时必须加单引号**，否则 `build_registry.py` 的 YAML 解析失败。

```yaml
# ✅ 正确
description: 'A knowledge base from "AI: A Modern Approach" by Russell.'
```

---

## 九、Wikilink 书写规范

Wikilink 优先使用 **label 形式**：

```markdown
✅ [[巴赫]]
❌ [[bach]]
```

---

## 十、Label 唯一性约束

每个词条的 `label` 在本 wiki 内必须唯一。`aliases` 不得与其他词条的 label 或 alias 冲突。

---

## 十一、日志格式规范

### 文件命名

`{YYYY-MM-DD}-R{轮次}-{gene}-{type}-{摘要}.md`

### 标准结构

frontmatter 必填字段：`round`、`date`、`phase`、`gene`、`pages`、`result`（`pass` / `blocked` / `partial`）。

内容章节：`## 执行摘要`、`## 页面处理记录`、`## EXIT-GATE 检查`、`## 遗留问题`。

---

*本文档适用于 小提琴谱库 项目，受 `$MEMEX_ROOT/CONSTITUTION.md` 约束。*
