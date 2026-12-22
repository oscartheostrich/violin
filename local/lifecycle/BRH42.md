---
step: BRH42
status: done
at: '2026-12-22T03:13:09-08:00'
receipt:
  artifacts: UNCHECKED
  verify: UNCHECKED
  inputs:
    skills/lifecycle/BRH42-toc-page.md: sha256:44fbc4513ffab22b
  committed: UNCHECKED
  forced: false
---

- generate_toc.py --wiki-root . 生成 docs/wiki/pages/to/_TOC_.md（id=_TOC_ type=overview，107 行含 4 卷分组）；home.js PREFACE_IDS 已含 _TOC_
- CHK13 verify_deploy：D01-D05/D07-D09 PASS，D06 可选 SKIP；daemon 端口 1685 正常
