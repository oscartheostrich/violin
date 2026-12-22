# 小提琴谱库 — 专属执行上下文

本文件供 butler / bee 在本 wiki 实例中运行时读取，提供本 wiki 专属配置信息。
全局规则见 `$MEMEX_ROOT/skills/gene/local/_context.md`。

---

## PN 格式

- 格式：`NNN-PPP`（standard 方案）
- 章节范围：以 `data/chapter_map.json` 为准

## 语料

- `corpus/raw/*.abc`：intune 已核对的 103 首 ABC 小提琴谱
- `corpus/raw/notes/`：每首来源与版权判断
- 语言：`WIKI_LANG=zh`

## 页面类型

| type | 含义 |
|------|------|
| work | 单部音乐作品（作曲家、作品号、版本、链接、ABC） |
| composer | 作曲家 |
| collection | 曲集/练习曲集/教程 |
| list | 列表页 |
| chapter | 章节/指南页 |
| overview | 综述页 |
| meta | 系统页面（About） |

## 版权口径

- 作曲家与编曲者均去世满 70 年（1956 年以前去世）
- 底本 1931 年以前出版
- Mutopia CC BY-SA 编码需署名与同许可共享
- 不用 Kreisler 等仍在版权期的编曲

## 机器接口

- `docs/wiki/data/catalog.json`：每首 id、中文名、英文名、作曲家、作品号、ABC/MusicXML 网址、原版链接、许可证、format

## Wiki 专属约定

- 优先机器学习可读谱（ABC、MusicXML/.mxl、LilyPond、**kern、MIDI、OpenScore）
- 不整站镜像 PDF
