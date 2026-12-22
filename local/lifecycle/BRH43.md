---
step: BRH43
status: done
at: '2026-12-22T03:13:15-08:00'
receipt:
  artifacts: UNCHECKED
  verify: UNCHECKED
  inputs:
    skills/lifecycle/BRH43-pn-wiki-specific-rules.md: sha256:569bbf18bde42002
  committed: UNCHECKED
  forced: false
filled:
  pn_format: '{pn_prefix}-{ppp:03d}'
---

- 采用三段 PN（volume）：pn_format = {pn_prefix}-{ppp:03d}，pn_prefix 取 frontmatter 的 VVV-NNN
- 额外跳过元素：ABC 代码围栏块整体按代码块处理（围栏行带 pn 锚点）；无脚注/图片/表格/诗文
- 赋号脚本：共享 wiki/scripts/assign_pn.py（自动识别 pn_prefix）
