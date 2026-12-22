---
step: BRH36
status: done
at: '2026-12-22T03:11:23-08:00'
receipt:
  artifacts: UNCHECKED
  verify: PASS
  script:
  - cmd: wiki/scripts/lint_images.py
    exit_code: 0
    at: '2026-12-22T03:11:23-08:00'
  - cmd: wiki/scripts/chapter_integrity.py
    exit_code: 0
    at: '2026-12-22T03:11:23-08:00'
  inputs:
    skills/lifecycle/BRH36-chapter-import-script.md: sha256:e1365daa897d10b7
    wiki/scripts/lint_images.py: sha256:e7096a40133b129c
    wiki/scripts/chapter_integrity.py: sha256:5b78dae5cb5e5ec1
  committed: UNCHECKED
  forced: false
---

- 自写 wiki/scripts/build_chapter_pages.py：按 data/chapter_map.json 建 103 个 type: chapter 页（汉字 slug、4 卷 vol_seq/vol_id/vol_title），page_id 已回填结构表；ABC 复制到 docs/wiki/data/abc/
- 校验：lint_images 0 错误、chapter_integrity C03/C09 PASS（C08 4 条疑点待终审）
