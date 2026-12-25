# 完工记录

- 时间：2026-12-25T01:39:29Z
- 会话：laojun:violin-claude-baojie

## 本班完成
- 整站英文化（鲍捷经 puti:intune-claude 转达确认）：e97020c 界面/首页/配置值 en；a562d7e 103 首乐谱页英文；a2bb555 作曲家、曲集、列表、About、目录页英文。页面 id 不变，catalog.json 未动。
- 乐谱页：本地插件 docs/wiki/local/plugins/abc-score（abcjs 渲染五线谱，ABC 原文折叠），下载链接为完整网址；103/103 无界面浏览器验过。
- violin-fix 三项（a562d7e）：斜杠标题改「–」、旧写法留别名；13 个重复作品页并入乐谱页并改重定向；「英文名」栏误链中文页已消除。
- 每次推送后已跑 ssh puti ~/bin/violin-mirror（最后一次 2695963）。

## 未完且未交接
- 中英同页：中文版在 data/i18n/zh/pages（142 页）。等 memex（puti:memex-claude）的 page-lang 插件与注册表改动发布后：跑 local/script/merge_zh_into_pages.py OUTDIR，逐页 edit_page.py 写回，LocalSettings.js 的 wgEnabledPlugins 加 'page-lang'，删 data/i18n/zh，推送并跑 violin-mirror。规范：memex ref/spec/content-page-lang.md。
- 引擎 bug（id 含「.」时历史文件路径被截断，edit_page.py:106 / record_revision.py:190）已报 memex-claude 并被接下；本仓 29 个含「Op.」的乐谱页本次修订未进各自历史文件（错位文件未提交）。

## 已交接
- 无
