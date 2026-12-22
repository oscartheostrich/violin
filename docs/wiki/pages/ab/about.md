---
id: about
type: meta
label: 关于本站
aliases: []
description: 小提琴谱库——无版权古典小提琴谱目与可练习的 ABC 谱库
---
# 关于本站

小提琴谱库收集处于公有领域的小提琴乐谱：古典名家名曲、练习曲与教程。每部作品一页，写明作曲家、作品号与版本依据，并链向 IMSLP、Mutopia 等原版来源；凡能取得机器可读谱面者，同时提供可导入练习的 ABC 谱、MusicXML 谱或 LilyPond 源文件。

## 语料来源

本站的 ABC 谱来自 intune 已核对的转录稿（103 首，含古典名曲、练习曲、儿童歌曲与民间 fiddle 曲调），底本均为公有领域乐谱；来源与版权判断见仓内 `corpus/raw/notes/`。另收录 Mutopia Project 的小提琴曲目 LilyPond 源码 156 份（99 份 Public Domain，其余为 CC BY / CC BY-SA，署名见谱目 source 与 license 字段）。目录条目另参考 IMSLP 与 Mutopia 的公开元数据。

## 页面导航

- [[古典小提琴作曲家索引]]：按时期列出 27 位作曲家页。
- [[小提琴练习曲与教程目录]]：沃尔法特、开塞、克莱采尔、费奥里洛等曲集页。
- 各作曲家页列有小提琴作品、版权依据与原版谱源链接。

## 使用说明

- 作品页列出作曲家、作品号、版本与许可证，并提供原版与可练习谱面的链接。
- 机器可读谱目位于 `data/catalog.json`（站点路径 `docs/wiki/data/catalog.json`），共 259 条：103 首 ABC、133 首 MusicXML（由 Mutopia LilyPond 源直接转换，仅保留第一声部，真实双音和弦保留，同音异名按调号重拼写）与 23 份 LilyPond。每首含 id、中文名、英文名、作曲家、作品号、谱面网址、原版链接、许可证与格式；MusicXML 条目的 `verified` 表示已与 Mutopia 自己的 MIDI 逐音核对音高与时值通过（109 首为 true，24 首为 false）。
- ABC 位于 `data/abc/<id>.abc`；MusicXML（.mxl）位于 `data/musicxml/mutopia-<n>.mxl`；LilyPond 镜像位于 `data/lilypond/mutopia-<n>.ly` 或 `.zip`。
- 其余 23 首 Mutopia 条目暂只有 LilyPond 源：12 首编译失败（多为大型合奏/歌剧/旧语法），11 首无小提琴声部（如中提琴、钢琴、圆号五重奏等）。
- 所有谱面网址与元数据可自由用于练习与教学。

## 版权声明

本站只收无版权作品：作曲家与编曲者均去世满 70 年（1956 年以前去世），且底本 1931 年以前出版。来自 Mutopia 的编码遵循 CC BY-SA 或 CC BY 署名与相同方式共享要求。PDF 扫描件不整站镜像，仅链接至 IMSLP 等原站。拿不准的作品记入 `data/copyright-review.md`，不入谱目。
