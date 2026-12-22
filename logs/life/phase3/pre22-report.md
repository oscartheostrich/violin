# PRE22 语料预验证报告（BRH210）

- 语料类型：B 多文件（103 个 ABC + notes 4 份，MANIFEST.md 清单）
- clean_corpus.py corpus/raw/MANIFEST.md：✅ 未发现问题。
- ABC 人工检查：UTF-8 无 BOM、X/T/M/L/K 头齐全（5 个缺 L 已按默认 1/8 补齐）、% en/% zh 齐全、无 ::: 代码围栏与公式边界，103/103 通过
- 结论：PASS
