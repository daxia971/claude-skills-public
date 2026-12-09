---
name: ai-knowledge-cards
description: 把一个词 / 一个链接 / 一段内容，生成一套可滑动的 AI 知识卡片（自包含 HTML 卡片册）。由 Claude 现场生成内容、套用模板输出。当用户说"生成AI知识卡片""把XX做成知识卡片""<词/链接/内容> 生成卡片""知识卡片册"时触发。
---

# ai-knowledge-cards 生成一套 AI 知识卡片

输入一个**词/主题、一个链接、或一段内容**，产出一套结构化知识卡片，套用 `template.html` 输出成
可左右滑动的自包含 HTML 卡片册（暗色、手机友好、键盘/箭头/圆点导航）。

**关键前提**：生成靠的是"我（Claude）"，不是网页里的 API。因为用户只有国产 LLM key、且不能塞进公开网页
（泄露 + 浏览器 CORS），所以这是一个**由我生成内容**的技能，不是自助 Web 应用。

## 输入类型 → 取材方式

- **词 / 主题**（如 "RAG""Transformer""期权"）→ 用我的知识生成；拿不准的事实标注"不确定"，不编数据。
- **链接 URL** → 先抓正文再提炼：优先 `WebFetch`；被墙/失败则 `curl -sL` 抓 HTML 提取正文/meta；
  实在抓不到就如实说明，降级为基于标题+已知信息生成，并在卡片 source 里注明。
- **一段内容**（用户直接粘贴）→ 直接基于该内容提炼，不外扩编造。

## 生成规则

- 6–8 张卡，按主题灵活取舍这些**卡型**（`type` 字段）：
  🎯 一句话是什么 / 🧩 核心概念 / ⚙️ 它怎么运作 / 🌰 生活类比 / ✅ 为什么重要·用在哪 /
  ⚠️ 常见误区 / 💡 记忆钩子 / 🔗 延伸一步
- 每张卡只讲**一个点**；语言口语化、准确、有洞见；关键词用 `<b>` 加粗。
- 列表用 `<ul><li>`；纯段落用 `<p>`。

## 卡片数据结构（替换 template.html 里的 DECK 对象）

```js
var DECK = {
  topic: "主题名",
  subtitle: "英文/副标题（可空）",
  source: "来源说明，如 基于 https://... 提炼 / 由 AI 知识卡片生成",
  cards: [
    {icon:"🎯", type:"一句话是什么", title:"卡片标题", body:"<p>...<b>关键词</b>...</p>"},
    {icon:"🧩", type:"核心概念",   title:"...", body:"<ul><li>...</li></ul>"}
    // 6-8 张
  ]
};
```

## 工作流

1. 判断输入类型，按上面取材（URL 要真抓，别脑补正文）。
2. 生成 6–8 张卡的 DECK 对象。
3. **用 Write 工具**（不要用 node 写，会被 DLP 加密）把 `template.html` 复制一份、替换其中的
   `var DECK = {...}` 整段，输出到 `F:\test\AI知识卡片\<主题>-卡片.html`。
4. 交付：
   - 告诉用户本地文件路径；
   - bridge 环境可发飞书（HTML 用 `--as bot`，图片预览可先起本地服务 + Playwright 截图再发）：
     `lark-cli im +messages-send --as bot --chat-id <chat_id> --file "<主题>-卡片.html"`
   - 用户想公开分享，可推到 GitHub Pages（参见 [[github-push-setup]]），一个 deck 一个页面或做成合集。

## 关键坐标
- 模板：本技能目录 `template.html`（也复制在 `F:\test\AI知识卡片\template.html`）。
- 输出目录：`F:\test\AI知识卡片\`（同时是 GitHub 仓库工作区）。
- **GitHub 仓库**：`daxia971/ai-knowledge-cards`（公开），在线示例 https://daxia971.github.io/ai-knowledge-cards/ 。新生成的成套卡片可放 `examples/` 后 push（参见 [[github-push-setup]]）。
- 分享卡"保存图片"按钮目前是占位（提示长按截图）；如需真导出可后续加 Canvas 绘制。

## 质量与防幻觉
- 事实性内容以准确为先；不确定就说不确定，不编造数字、出处、引用。
- URL 抓取失败要如实说明并降级，不假装读过原文。
