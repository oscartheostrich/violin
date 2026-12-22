---
date: 2026-12-22
phase: birth-phase5
step: BRH49
result: pass
---

# Phase 5 全量 PN 验收报告（BRH49）

## 验收结果

| 步骤 | 工具 | 结果 |
|------|------|------|
| Step 0 Pandoc 残留门禁 | rg | PASS（0 命中） |
| Step 1 语料预检查复核 | `clean_corpus.py corpus/raw/MANIFEST.md` | PASS（未发现问题） |
| Step 2 PN 定义格式 | `pn_structure_verify.py --dir .` | A/B/C/D 类：B/C/D 无问题；A5 共 1774 处，**全部位于 ABC 代码围栏内部**（脚本第二遍 A5 扫描未跳过围栏行，属工具限制，见下） |
| Step 2.5 PN 引用格式 | `butler/pn_format_lint.py` | PASS（所有页面无 PN 格式问题） |
| Step 3 PN 索引 | `assign_pn.py --all --verify-only` + FIX26 C 类 | PASS（103 页 328 PN，0 错误；pn_prefix 与 chapter-order 一致且唯一） |
| Step 4 Wikilink | `lint_empty_wikilinks.py` / `lint_partial_wikilinks.py` | PASS（105 页 0 违规） |
| Step 5 Frontmatter | `pages.json` 人工抽查 | PASS（105 页 id/type/label/description 齐全） |
| Step 6 Markdown 渲染 | 浏览器抽检 | PASS（章节页 + ABC 代码块渲染正常） |

## 关于 FIX24 A5 的 1774 处命中

本 wiki 的 103 个章节页各含一个 ABC 乐谱代码围栏块（开围栏行带 `pn=VVV-NNN-C001`）。
按 `LAW.md` §3，ABC 乐谱代码块整体视为一个段落，不逐音符/逐行赋 PN。
`pn_structure_verify.py` 第一遍扫描正确跳过了 fenced block（B/C/D 无问题），
但 A5「段首遗漏 PN」第二遍扫描（脚本约 477–500 行）没有维护 fenced 状态，
把围栏内的 ABC 文本行（如 `X:1`、`T:...`）误判为正文段落。
逐行核对：1774 处命中全部落在 ABC 围栏内，围栏外 0 处遗漏。
这是共享脚本的已知限制，不阻塞本 wiki，后续可在 memex 提 RFC 修复。
