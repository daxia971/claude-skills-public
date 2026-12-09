---
name: cognitive-bias-cards
description: 每日一个认知偏差 —— 卡片式科普小站，收录常见认知偏差，每天首屏按日期轮换一个，可分类筛选、看详解+例子+应对、一键生成分享图。当用户说"认知偏差""更新认知偏差""加认知偏差词条""认知偏差卡片"时触发。负责维护词条库、重建/推送 GitHub Pages 站、并可刷新大屏入口。
---

# cognitive-bias-cards 每日一个认知偏差

单页静态科普站：45 个认知偏差卡片，按分类（决策/概率/社交/记忆/自我认知/信息）筛选、搜索，
「今日一个」按日期确定性轮换，点开看 详解+例子+怎么破，可用原生 Canvas 生成分享图。

## 关键坐标

- **本地项目**：`F:\test\认知偏差卡片\`
  - `index.html` 页面+交互+Canvas 绘图
  - `data.js` 词条库（`window.BIAS`，一个数组）
- **GitHub 仓库**：`daxia971/cognitive-bias-cards`（公开）
- **在线地址**：https://daxia971.github.io/cognitive-bias-cards/
- **大屏入口**：[[personal-dashboard]] 模块 `bias`（renderBias，link-out 到上面地址）

## 词条数据结构（data.js）

每个词条是一个对象，**值统一用反引号 ` 定界**（内文可安全含中英文引号，避免直引号打断字符串——这是踩过的坑）：
```js
{n:`确认偏差`, en:`Confirmation Bias`, c:`信息`,
 s:`一句话定义`, d:`详解`, ex:`生活例子`, fix:`怎么应对`}
```
- `c` 分类目前 6 类：决策 / 概率 / 社交 / 记忆 / 自我认知 / 信息（页面按 data 里出现的分类自动生成筛选 chip）。
- 「今日一个」= `BIAS[daySeed % BIAS.length]`（daySeed=年*10000+月*100+日），加词条会自然改变轮换序列，无妨。

## 工作流

### A. 加 / 改词条（"更新认知偏差" / "加几个认知偏差"）
1. 编辑 `F:\test\认知偏差卡片\data.js`，往数组里加对象；**务必用反引号定界**。
2. 校验语法（很重要，反引号/逗号错了整站白屏）：
   ```bash
   node -e 'global.window={};require("F:/test/认知偏差卡片/data.js");console.log("OK",window.BIAS.length)'
   ```
3. 可选本地自测：起静态服务用 Playwright 打开，确认网格渲染、`canvas.toDataURL()` 不 TAINTED。

### B. 推送 GitHub（对外操作，先说明再执行；令牌用完换回干净地址、日志脱敏）
```bash
cd "F:/test/认知偏差卡片"
TOKEN=$(tr -d ' \r\n' < "F:/test/.gh_token")
git add index.html data.js README.md .gitignore
git commit -m "更新认知偏差词条"
git remote set-url origin "https://daxia971:${TOKEN}@github.com/daxia971/cognitive-bias-cards.git"
git push origin main
git remote set-url origin "https://github.com/daxia971/cognitive-bias-cards.git"
```
参见 memory [[github-push-setup]]。仓库/Pages 已建好，日常只需 push。

### C. 大屏入口
大屏已有 `bias` 模块（纯 link-out），词条更新后**大屏无需改动**；除非改在线地址或"45 个"这类文案，才编辑 renderBias 后走 **my-dashboard** 技能重新发布。

## 设计要点
- 分享卡画布 1080×1350，纯 Canvas 绘制（分类标签+名称+英文+一句话+怎么破+水印），不画外部图 → 导出无跨域污染。
- `<script src="data.js">` 而非 fetch，本地 file:// 也能直接双击运行。
- 内容为**通用心理学科普**，措辞保持中立、可参考，不夸大、不做诊断。
