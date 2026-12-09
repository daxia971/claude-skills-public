---
name: weread-quote-cards
description: 读书金句卡片 —— 从微信读书书架里选书、挑一句热门划线金句，一键生成文艺竖版分享图（浏览器本地 Canvas 生成，可离线）。当用户说"金句卡片""读书金句卡片""更新金句卡片""生成金句分享图""把书架金句做成卡片"时触发。负责重抓书架+金句数据、重建 data.js、推 GitHub Pages、并可刷新到「我的信息大屏」。
---

# weread-quote-cards 读书金句卡片

一个单页静态站：书架网格 → 搜索/手气不错 → 选书 → 挑金句 → 6 种配色 → 一键下载 PNG。
卡片用原生 Canvas 2D 绘制（中文自动换行 + 字号自适应，导出无跨域污染），零依赖、可离线。

## 关键坐标

- **本地项目**：`F:\test\读书金句卡片\`
  - `index.html` 页面+交互+Canvas 绘图（一般不用重生成，改样式时才动）
  - `data.js` 数据（`window.BOOKS`，由 `build.js` 重建）
  - `data/` 原始抓取缓存与本地脚本（`.gitignore` 已排除，**不推 GitHub**）
- **GitHub 仓库**：`daxia971/weread-quote-cards`（公开）
- **在线地址**：https://daxia971.github.io/weread-quote-cards/
- **微信读书 API Key**：`WEREAD_API_KEY`（见全局 CLAUDE.md，`wrk-` 开头）
- **数据源**：`weread-skills` 的 `/shelf/sync`（书架）+ `/book/bestbookmarks`（热门划线金句）

## 工作流

### A. 更新数据（"更新金句卡片" / "换新一批金句"）

1. 重建 `data.js`（node 内置 fetch 抓数据，**stdout 由 bash 落盘**，绕开 node 写文件被 DLP 加密）：
   ```bash
   WEREAD_API_KEY=wrk-xxx node "F:/test/.claude/skills/weread-quote-cards/build.js" > "F:/test/读书金句卡片/data.js"
   ```
   - `build.js` 里 `DROP[]` 是公开发布要剔除的私人/敏感书名；`PER_BOOK` 是每本保留金句条数。
   - 若用户要"全量发布/加回敏感书"，把 `DROP` 清空后重跑。
2. 本地自测（可选）：起个静态服务用 Playwright 打开验证，重点确认**点书能画出卡片**且 `canvas.toDataURL()` 不报 TAINTED（说明导出正常）。file:// 会被 Playwright 拦，用本地 http 服务。

### B. 推送 GitHub（"推 github" / "更新线上"）

⚠️ 对外操作，先说明再执行；令牌用完把 remote 换回干净地址、日志脱敏。参见 memory [[github-push-setup]]。
```bash
cd "F:/test/读书金句卡片"
TOKEN=$(tr -d ' \r\n' < "F:/test/.gh_token")   # 不回显明文
git add index.html data.js README.md .gitignore
git commit -m "更新金句数据"
git remote set-url origin "https://daxia971:${TOKEN}@github.com/daxia971/weread-quote-cards.git"
git push origin main
git remote set-url origin "https://github.com/daxia971/weread-quote-cards.git"   # 换回干净地址
```
- 建仓库/开 Pages 已完成，日常只需 push。首推后 Pages 首次构建要 1-2 分钟。

### C. 刷新到大屏（"放到大屏" / "更新大屏金句卡片"）

大屏里已有模块 `quotecard`（`renderQuoteCard`，link-out 到上面在线地址）。
- 只是链接跳转，数据更新后**大屏无需改动**；除非改了在线地址或书数/金句数文案。
- 若要改大屏文案：编辑 `F:\test\个人大屏\index.html` 里 `renderQuoteCard`，再走 **my-dashboard** 技能重新发布：
  ```bash
  cd F:/test/个人大屏 && lark-cli --profile personal apps +html-publish --app-id app_xxxxxxxx --path ./index.html --as user
  ```

## 设计要点（改样式时参考）

- 卡片画布 1080×1440（3:4 竖版），CSS 缩放预览、导出全分辨率。
- **不把书籍封面画进 canvas**：微信读书 CDN 无 CORS 头，画进去会污染画布导致 `toBlob/toDataURL` 抛 SecurityError。封面只在网格 `<img>` 里展示。
- 金句字号按长度分档 + 超高时逐步缩小；中文按字符宽度换行（`measureText`）。
- `<script src="data.js">` 而非 `fetch`：script 标签不受 CORS 限制，本地 file:// 和 Pages 都能加载。

## 数据口径（来自 weread-skills）

- `/shelf/sync`：`books[]` 电子书；跳过 `bookId==="mpbook"`（文章收藏入口）。
- `/book/bestbookmarks`：全书热门划线，`items[].markText` 原文、`items[].totalCount` 划线人数；服务端固定返回前 20 条，不分页。
- 每次请求 body 必须带 `skill_version`（当前 1.0.4，取自 weread-skills/SKILL.md）；参数平铺、不要包在 `params` 里。
