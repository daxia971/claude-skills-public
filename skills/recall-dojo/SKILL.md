---
name: recall-dojo
description: 记忆道场——用用户自己踩过的坑（memory 文件）出题的间隔重复闪卡站，Leitner 6 盒排期。当用户说"打开道场""记忆道场""今日修炼""给道场加题""更新道场题库"时触发。补齐知识飞轮缺的"内化"环节：飞轮管存和搜，道场管复习成条件反射。
---

# recall-dojo 记忆道场

站点：`F:\AI\projects\recall-dojo\index.html`（单文件自包含，题库就是文件里的 `const CARDS` 数组，进度在浏览器 localStorage）。

## 打开道场

- 首选让用户双击 `F:\AI\projects\recall-dojo\index.html`
- 需要在预览面板里看：`py -m http.server 8787 --bind 127.0.0.1 --directory F:/AI/projects/recall-dojo` 后开 `http://localhost:8787`（file:// 在预览面板只渲染静态快照，交互测不了）

## 给道场加题（核心流程）

1. 扫 `F:\test\.claude\projects\*\memory\*.md`，找 CARDS 里还没有的坑/约定（对照卡片的 `src` 字段判重）
2. **排除**：隐私类（命中隐私关键词的文件），与知识飞轮 kb.py 的 EXCLUDE_KEYWORDS 同一道关
3. 出题原则：
   - 问「会发生什么/为什么/怎么防」，别出「是什么」的名词题
   - 答案 2-4 个要点，命令用 `<code>`，关键词用 `<b>`
   - 有翻车现场的写进 `why` 字段（如"TTS 念了 85 秒乱码音频"），画面感是记忆钩子
   - `id` 唯一且永不改动（改了进度就丢）；新卡只 append，不动老卡
4. 用 Edit 往 `const CARDS = [` 数组里追加，加完告诉用户新增了几张、来自哪些记忆

## 注意

- 卡片答案字段是 innerHTML 渲染，只放自己写的可信内容
- 用户清进度：战绩页有"重置进度"按钮，别直接动 localStorage
- 别把题库拆成外部 json——单文件是刻意的（双击即用、方便妙搭/GitHub Pages 托管）
