# PRE27 (ABC 适配) 质检报告

- 文件数：103（全部 .abc；PRE27 脚本只扫 .md，无 .md 可扫，本报告为 ABC 格式等价质检）
- 检查项：UTF-8 无 BOM、无 4+ 连续换行、X/T/M/L/K 头齐全、% en/% zh 齐全
- 首轮发现 5 个文件缺 L: 头（bonapartes-retreat、fishers-hornpipe、haste-to-the-wedding、out-on-the-ocean、tobins-favorite），按 ABC 标准默认补 `L:1/8`（C| 与 6/8 的默认单位音符长度）后复检
- 复检问题数：0
- 结论：PASS
