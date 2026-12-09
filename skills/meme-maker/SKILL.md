---
name: meme-maker
description: 梗图 / 表情包生成器 —— 给一张图 + 一两句话，做成中文斗图表情包（PNG）。支持两种版式：经典梗图（字压在图上，白字黑描边）和表情包配字（图上/下加白条大字，熊猫头那种）。中文渲染无压力。当用户说"做个表情包""做张梗图""配字""斗图""meme""把这张图加字"时触发。
---

# meme-maker 梗图 / 表情包生成器

给**一张图**（本地路径 / 聊天里发来的图 / 用户下载的模板）配上中文文字，生成表情包 PNG。
用 HTML+CSS 排版（中文字体、白字黑描边随便渲染），再用 **Playwright 截图导出 PNG**——不依赖 Pillow/node
图像库（node 写文件还会被 DLP 加密，见 [[node-file-encryption]]）。

> 关于模板图：经典模板（doge、熊猫头等）多为受版权/肖像的网图，本技能**不内置**这些图。
> 让用户**自带图**（发图 / 给本地路径 / 给图片 URL）是主路径——任意图都能配字。这样最稳也不踩版权。

## 两种版式（`style`）

- `classic`：文字**压在图片上**，顶部 + 底部，白色粗体 + 黑色描边（Impact 那种经典梗图）。
- `caption`：图片**上方/下方加白条**放大字（中文表情包/熊猫头常用）；`top`/`bottom` 任一可空。

## 输入

- **图片**：`imageSrc`（准备阶段会把本地图 base64 内嵌进 HTML，保证自包含 + Playwright 能截）。
- **文字**：`top`（上）、`bottom`（下），按需填；`caption` 版式里就是白条里的大字。
- 可选：`fontSize`（默认自适应）、`width`（画布宽，默认 600）。

## 数据结构（替换 template.html 顶部的 `var CFG = {...}`）

```js
var CFG = {
  style: "caption",          // 或 "classic"
  imageSrc: "data:image/png;base64,....",  // 见工作流第2步
  top: "当我看到又要加班",
  bottom: "但工资没涨",
  width: 600
};
```

## 工作流

1. **拿到图**：
   - 用户在飞书发的图 → 先下载：`lark-cli im +messages-image-download ...`（或按 lark-im 技能拿到本地文件）；
   - 用户给本地路径 / URL → URL 先 `curl -sL -o` 存到本地临时文件。
   - 存到 `F:\test\表情包\_src\`。
2. **base64 内嵌**（保证 HTML 自包含、Playwright 能离线渲染）：
   ```bash
   B64=$(base64 -w0 "F:/test/表情包/_src/图.png")
   # 前缀按真实类型：data:image/png;base64,  或  data:image/jpeg;base64,
   ```
   把 `data:image/png;base64,$B64` 填进 CFG.imageSrc。
3. **用 Write 工具**把本技能目录 `template.html` 复制一份、替换 `var CFG = {...}`，
   输出到 `F:\test\表情包\<描述>-meme.html`（不要用 node 写）。
4. **导出 PNG（Playwright MCP）**：
   - `browser_navigate` 打开 `file:///F:/test/表情包/<描述>-meme.html`
   - 页面加载后 `#meme` 元素就是成品；**优先按元素截图**：先 `browser_snapshot` 拿到 `#meme` 的 ref，
     再 `browser_take_screenshot` 传该 ref，存成 `F:\test\表情包\<描述>-meme.png`。
   - 别用 `fullPage` 整页截图——会在图下方带一截空白（实测），务必截 `#meme` 元素本身。
5. **交付**：告诉用户 PNG 路径；bridge 环境可回发飞书：
   `lark-cli im +messages-send --as bot --chat-id <chat_id> --file "<png路径>"`（图片消息）。

## 关键坐标
- 模板：本技能目录 `template.html`。
- 输出目录：`F:\test\表情包\`（原图放 `_src\` 子目录）。

## 注意
- 内容把关：只做玩梗/自嘲/日常吐槽向的表情包；不做攻击、辱骂、影射真人或涉政涉黄的配字，
  用户要求越界时婉拒。
- 图片来源尊重版权：用户自带图即可，别去抓明显有版权的商用图。
- 中文字体依赖系统（PingFang/微软雅黑）；Playwright 用系统 Chromium 渲染，中文正常。
