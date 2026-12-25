# Changelog

本 wiki 所有重要变更记录于此。

## [Unreleased]

### Added
- 初始化小提琴谱库项目结构与生命周期记录

### Changed
- 2026-12-24 网址英文化：140 页换 ASCII id（乐谱页=work_id，作曲家=姓氏，曲集=姓氏+作品号），旧汉字 id 留作重定向页；站内链接、目录、chapter_map、catalog.json 的 page_id 同步更新（local/script/ascii_ids.py）。
- 2026-12-24 中英同页：142 页的中文版按 memex content-page-lang 并入同一文件（translations.zh + `<!-- lang: zh -->`），开 page-lang 插件，页头 English / 中文 切换，默认英文；data/i18n/zh 已删。
- 2026-12-24 整站英文化：界面默认 en、WIKI_LANG=en；155 页正文与配置值改英文，页面 id 不变；中文版暂存 data/i18n/zh/pages，待 memex page-lang 插件发布后用 local/script/merge_zh_into_pages.py 并入同页。
- 2026-12-24 乐谱页用本地插件 abc-score 直接渲染五线谱，ABC 原文折叠，下载给完整网址。

### Fixed
- 2026-12-24 violin-fix：斜杠标题改「–」并保留旧写法为别名；13 个与乐谱页重复的作品页并入乐谱页、改重定向；「英文名」栏不再链到中文标题页。

---

## 2026-12-22

### Added
- 初始化项目结构（EGG/BRH 生命周期启动）
- 从 intune 接入已核对的 103 首 ABC 谱与来源笔记
