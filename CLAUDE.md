# 小提琴谱库 — Claude 入口

> **首先阅读宪法：** `$MEMEX_ROOT/CONSTITUTION.md`（全局不可违背规则）
> **其次阅读本地法律：** `LAW.md`（本 wiki 补充规则）
> **然后执行 `/life`**：按 EGG → BRH 推进生命周期，BIRTH 结束（BRH78）后交棒 `/bee` 建页，见下方「/life」一节
> 如有冲突，宪法优先。本文档仅作入口说明。

告诉 Claude 本 wiki 的法律规范位于 `LAW.md`。

@LAW.md

---

## MEMEX_ROOT

共享代码源位于 `~/memex`（本机 symlink）。所有脚本、skills、CONSTITUTION 均通过此路径引用。

```bash
MEMEX_ROOT="$HOME/memex"
export MEMEX_ROOT
```

## Python 环境

Python 调用入口在 `local/config.md` 中配置（由 BIRTH Phase 0 的 `BRH5` 初始化）：

| 键 | 值（system 模式，默认） | 值（uv 模式，仅显式隔离时） |
|---|---|---|
| `PYTHON_ENV` | `system` | `uv` |
| `PYTHON_BIN` | EGG4 校验通过的解释器绝对路径 | `<wiki_root>/.venv/bin/python`（绝对路径） |

- **system 模式**（默认）：沿用 EGG5 已装好依赖的共享 Python 环境。
- **uv 模式**（仅当 curator 明确要求隔离时）：换机器后 `.venv/` 不存在，按权威依赖表重建：
  ```bash
  uv venv
  .venv/bin/python -m pip install -r requirements.txt
  ```

> ⛔ **不要跑 `uv sync`**（[#1153](https://github.com/baojie/memex/issues/1153)）：
> 新 wiki 的 `pyproject.toml` 依赖表为空，它会把 EGG5 按 `requirements.txt` 装好的包
> （包括 PyYAML）卸掉。安装依赖一律用 `"$PYTHON_BIN" -m pip install ...`，不写裸
> `pip` / `pip3` / `uv pip`。

> 首次调用 Python/Node/pandoc 相关步骤前，可复用只读复核（RFC-memex-0083）确认当前机器状态，
> 缺依赖时在业务脚本实际运行前先失败，而不是运行到一半才报错：
> ```bash
> bash "$MEMEX_ROOT/wiki/scripts/sync_environment.sh" check
> ```
> 该命令只报告布尔/公开版本号，不打印解释器绝对路径或 Git identity 实际值。

## /life

定义在 `.claude/skills/life/`（全局共享，`init_skills.sh` 已链接到 `~/.claude/skills/`，无需 per-wiki symlink）。驱动 `wiki/scripts/lifecycle_state.py`，按 EGG → BRH 顺序推进下一个未完成的 step，BRH78 结束后交棒 `/bee`（不进 GROW）。不复制 `templates/EGG.spec.md`/`templates/BIRTH.spec.md`/`templates/GROW.spec.md` 正文到本地——每个 step 的执行记录是 `local/lifecycle/<STEP_ID>.md`（填空式实例化数据），不是 spec 全文副本。

## 启动

新建 wiki 从 EGG1 开始（见 `$MEMEX_ROOT/skills/lifecycle/EGG1-precheck.md`），执行 `/life` 逐步推进；`lifecycle_state.py next` 打印「下一步 /bee」即 BIRTH 完成，改用 `/bee` 建页。

## 初始化

### 首次搭建

```bash
# 1. 创建基础文件（从 memex 模板复制）
cp "$MEMEX_ROOT/templates/README.spec.md"       README.md
cp "$MEMEX_ROOT/templates/CHANGELOG.spec.md"    CHANGELOG.md
cp "$MEMEX_ROOT/templates/CLAUDE.spec.md"       CLAUDE.md
cp "$MEMEX_ROOT/templates/LAW.spec.md"          LAW.md
cp "$MEMEX_ROOT/templates/.gitignore.example"   .gitignore

# 2. 编辑 README.md 填入 wiki 名称和描述
# 3. 编辑 CHANGELOG.md 初始化首条记录

# 4. 创建目录结构
mkdir -p corpus docs logs/butler logs/build \
         data private tmp \
         local/gene local/config local/script local/skills local/memory local/lifecycle

# 5. 链接共享 skills（若本机尚未执行过 init_skills.sh 全局链接）
bash "$MEMEX_ROOT/wiki/scripts/init_skills.sh"
```

本 wiki 扩展的 skills 放在 `local/skills/`，由本文件对应节显式加载。

## 项目配置

### PN 映射

| 范围 | 内容 |
|------|------|
| — | — |

### 页面类型与 Frontmatter

本文件**不复制**类型表与字段清单（RFC-shengjing-0016：副本必然漂移）。权威来源：

| 内容 | 权威来源 |
|------|---------|
| type → 显示标签 | `docs/wiki/local/config/types.js` |
| 类型分布与勘探证据 | `logs/butler/type-survey.md` |
| 各类型的结构与 frontmatter 字段 | `local/template/<type>-schema.md` |
| 字段在信息框中的显示标签 | `docs/wiki/local/config/infobox.js` |

通用字段（所有类型共有）：`id` / `type` / `label` / `aliases` / `tags` / `description`。
类型专属字段一律查对应的 `local/template/<type>-schema.md`。

## 语言：值随 WIKI_LANG，注释一律英文

本 wiki 的 `docs/wiki/local/config/*.js` 等配置文件，两件事分开看：

| | 用什么语言 | 谁决定 |
|---|---|---|
| **值**（`TYPE_LABELS`、`HOME_SECTIONS` 的 `label`、hero 文案…） | **随 `WIKI_LANG`** | 本 wiki 的 `local/config.md` |
| **注释** | **一律英文**，与 `WIKI_LANG` 无关 | `$MEMEX_ROOT/ref/spec/content-i18n.md` §9.2 |

**最容易搞反的就是这里**：zh wiki 的 `types.js` 里 `person: '人物'` 是对的（那是值），
但它上面那行 `// 类型显示标签默认模板` 要写成英文（那是注释）。

引擎侧资源（`$MEMEX_ROOT/wiki/public/`、`wiki/themes/`）**一律英文，不随 WIKI_LANG**
——它们是所有 wiki 共用的一份。发现引擎里有中文，走 `/rfc` 回流，不要在本仓改。

## 站点形态：全文站 / 派生站

默认是**全文站**（`publish_mode=full`）：有章节正文页，全文 n-gram 索引发到浏览器。

版权书站点走**派生站**（`publish_mode=derived`）：不发全文，只发书目、结构、
自撰摘要与条目，问答只给概括与位置号。开关两处，必须一致：

| 层 | 文件 | 写法 |
|---|---|---|
| 服务端 / 构建（母本） | `local/config.md` | `PUBLISH_MODE=derived` |
| 浏览器 | `docs/wiki/local/LocalSettings.js` | `export const wgPublishMode = 'derived';` |

派生站的 `docs/` 是公开产物，**不得放入**：原文、含原文的证据包
（`data/evidence/`）、原文片段、含原文的全文 n-gram 索引。`positions.json`
只有位置号与章段结构，可以放。完整边界见
`$MEMEX_ROOT/ref/spec/content-wiki-copyright.md` §7。

## 工作流

```bash
# 新建页面
"$MEMEX_PYTHON" "$MEMEX_ROOT/wiki/scripts/add_page.py" SLUG - \
  --summary "新增：SLUG" --author butler << 'EOF'
[frontmatter + content]
EOF

# 本地预览（端口读 local/config.md 的 PORT）
./wiki-daemon.sh start

# 发布
# publish.sh 已 obsolete——重建注册表/索引用 ./wiki-daemon.sh start，
# 提交走 ADM4-commit（委托 skill_commit.sh）
bash "$MEMEX_ROOT/wiki/scripts/skill_commit.sh" -m "wiki: update"
git push
```

## Compact Instructions（续跑契约）

上下文压缩后必须保住的本 wiki 锚点见
`$MEMEX_ROOT/ref/spec/agent-context-continuity.md`（#796/#1511）：
wiki 名与语料、当前 lifecycle Phase 与队列、进行中的 issue/RFC 号、未提交改动
与基线、oracle 裁定记录。压缩发生时按清单逐项核对。
