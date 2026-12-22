---
step: BRH35
status: done
at: '2026-12-22T03:10:32-08:00'
receipt:
  artifacts: UNCHECKED
  verify: UNCHECKED
  inputs:
    skills/lifecycle/BRH35-corpus-final.md: sha256:94a3fad5bae86cd8
  committed: UNCHECKED
  forced: false
filled:
  MANIFEST: corpus/raw/MANIFEST.md
---

- B 类：build_corpus_manifest.py --write --check 生成根级 MANIFEST.md，覆盖 107 文件（103 ABC + notes 4 份）；corpus 自本步起只读
- About 语料规模回填属 A/C 分支，B 类不适用
