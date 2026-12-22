---
step: BRH51
status: done
at: '2026-12-22T03:14:48-08:00'
receipt:
  artifacts: UNCHECKED
  verify: UNCHECKED
  inputs:
    skills/lifecycle/BRH51-sentence-index.md: sha256:0d4eae9c30f81aae
  committed: UNCHECKED
  forced: false
filled:
  chapters: 103,sentences=2615
---

- build_sentence_index.py：103 章 2615 句，lang=zh；27 句因短于 MIN_LEN[zh]=3 丢弃
- data/sentence_index/ 103 个 jsonl，与已赋 PN 章节数一致
