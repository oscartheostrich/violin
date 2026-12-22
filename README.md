# 小提琴谱库

免费、无版权的小提琴乐谱目录与可练习的 ABC 谱库，链向 IMSLP / Mutopia 等原版。

遵循 Memex Wiki 宪法（`$MEMEX_ROOT/CONSTITUTION.md`）。
本地法律见 [LAW.md](LAW.md)。

## 目录结构

```
├── corpus/          原文语料（ABC 谱与来源笔记）
├── docs/wiki/       发布站点（由 wiki-daemon.sh / 各构建脚本生成，纳入版本控制）
├── data/            中间数据
├── local/           本地定制
└── ...
```

完整规范见 `$MEMEX_ROOT/CONSTITUTION.md` §1.2（通用目录约定）。

## 快速开始

本地端口：**1685**

```bash
# 本地预览
./wiki-daemon.sh start
# 访问 http://localhost:1685

# 发布（重建注册表 → commit）
bash wiki/scripts/skill_commit.sh -m "wiki: update"
git push
```

## 机器接口

站点的机器可读谱目位于 `docs/wiki/data/catalog.json`（详见页面说明）。

## 相关链接

- Memex 共享代码库（`$MEMEX_ROOT`）
