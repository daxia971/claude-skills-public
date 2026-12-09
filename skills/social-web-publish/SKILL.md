---
name: social-web-publish
description: 用 Playwright 浏览器自动化把一篇内容发到微信公众号（存草稿）和/或小红书（图文笔记），公众号稿排版默认调用 gzh-design 技能（6套主题+合规校验），本技能负责去AI味改写、配图与灌稿发布。当用户说"把这篇发公众号""排版并存公众号草稿""用gzh-design排版发公众号""发小红书""这段做成小红书笔记"时触发。走 web UI（两个平台都无可用官方发布 API：公众号是个人未认证订阅号、小红书无公开发布接口），依赖浏览器已登录。
---

# social-web-publish

把一段现成内容（标题 + 正文）通过 **Playwright MCP 浏览器自动化**发到：
- **微信公众号** → 只到「保存为草稿」，最终发表由用户点。
- **小红书** → 图文笔记（用"文字配图"生成封面卡绕过必须传图的限制）。

## 为什么走 web 而不是 API（重要背景）
- **公众号**：目标号「<公众号名>」是**个人主体、未认证订阅号**。图文发布接口 `draft/add`+`freepublish/submit` 只对**已认证服务号/订阅号**开放，个人未认证号拿到 appid/secret 也调不动。→ 只能 web。
- **小红书**：**没有公开发布 API**；私有接口带 `x-s`/`x-t` 签名 + cookie，抓下来也复现不了、易失效。→ 只能 web。
- 结论：这两个平台**别再尝试 API**，web 自动化是当前唯一稳的路。

## 铁律（对外动作）
- 发布是对外可见的不可逆动作。**公众号默认只存草稿，不点「发表」**；小红书**填完内容后，最终「发布」由用户确认**（除非用户这一轮明确说"直接发布"）。
- 不要点公众号 AppSecret 的「重置」（会让旧密钥失效，不可逆）。

## 前置
1. 确认 Playwright MCP 可用（`mcp__playwright__*`）；断了就 `ToolSearch` 关键词 `playwright browser` 拉回。
2. 浏览器需已登录目标平台。公众号 home URL 带 `token=`；小红书 creator 平台显示账号名即已登录。未登录就停下让用户先登录，不要碰账号密码。
3. UI 选择器会随平台改版漂移——**每步先 `browser_snapshot`/`browser_find` 再操作**，下面的选择器是 2026-07 实测值，作参考不作硬编码。

---

## ⭐ 2026-08-08 实测更新（批量存 5 篇跑通，优先按这个来）

- **用户已决定不发小红书（怕封号）**，本技能实际只用流程 A；流程 B 留档备查。
- **登录态几天就过期**（8-04 扫的码 8-08 失效）。判断方法：home 页含"登录超时"字样即过期 → 打开 `cgi-bin/loginpage`，`browser_take_screenshot` 把二维码发给用户扫。**Chrome 扩展（claude-in-chrome）禁止操作 mp.weixin.qq.com，用户日常 Chrome 的登录态借不到**，别再试。
- **新建文章可以直接开 URL**，不用回首页点按钮（省一个新标签页）：
  `https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_edit_v2&action=edit&isNew=1&type=77&createType=0&token=<TOKEN>&lang=zh_CN&timestamp=<Date.now()>`
- **编辑器实测结构**（和下文"两个 ProseMirror"的旧描述不同，以这个为准）：
  - 标题 = `#title` textarea，作者 = `#author` input。**两个都被 Playwright 判为"不可见"，`fill()` 会超时**——用 `page.evaluate` 直接赋 `value` 并 dispatch `input` 事件，实测保存后生效。
  - 正文 = 页面里**面积最大的 `.ProseMirror`**（还有转载推荐语等小的 contenteditable，按 offsetWidth*offsetHeight 排序取第一个；用 boundingBox 比面积后真实 click 拿焦点）。**直接改 innerHTML 编辑器不认账**。
  - **灌正文的唯一可靠通道 = 剪贴板粘贴**（2026-08-08 下午实测定稿）：`context.grantPermissions(['clipboard-read','clipboard-write'],{origin:'https://mp.weixin.qq.com'})` → `navigator.clipboard.write([new ClipboardItem({'text/html': new Blob([html],{type:'text/html'})})])` → 点击正文 PM → `Ctrl+A` → `Ctrl+V`。走编辑器官方 paste 处理器，状态必然同步，**带内联样式的 HTML 原样保留**（美化排版全靠它）。
  - ⚠️ `execCommand('insertHTML')` 只在**新建页首次灌稿**碰巧可靠；**重开已有草稿再用它 = "DOM 有字、状态不认"**——保存后"正文字数 0"、传图时正文整个消失（实测把一篇草稿搞空过）。别再用，统一走粘贴。
  - **插图**：光标定位（`range.setStartBefore(第一个section)`）→ 点 `#js_editor_insertimage`（菜单：本地上传/从图片库/扫码/AI配图）→ **直接 `setInputFiles('input[type="file"]', png路径)`**（不用等 filechooser）→ 轮询正文 `img[src*=qpic.cn]` 出现（自动插入光标处并转存微信 CDN）。
  - **顺序铁律：先文后图，每步校验 textLen**；传图后再验一次（防正文被吃），不达标直接中止**不保存**；都通过才点保存并验"正文字数"。
  - **MCP 单次 run_code 有超时上限，别把多篇塞一个调用**（实测 4 篇一起跑被掐断，还把当篇草稿搞坏）；一篇一调用，粘贴+传图+保存可以合在同一调用里。
  - ~~HTML 用简单 `<p>` 段落 + `<strong>`~~ → **2026-08-08 起默认用美化排版**，见下方「排版美化」一节；纯素排版只在用户明确说"随便排"时用。
- **保存**：`page.click('text=保存为草稿')`。**成功判据两条都要看**：URL 出现 `appmsgid=`（草稿已建）+ 页面"正文字数"非 0（正文真的进去了）。只看 URL 会漏掉"标题存上了正文是空的"这种半截子状态（踩过）。
- **批量多篇**：同一个标签页循环"goto 新建 URL → 填 → 存"即可，每篇一次 `browser_run_code_unsafe`。5 篇约 3 分钟。
- run_code 的代码必须是 `async (page) => {...}` **函数本体**（IIFE 或裸语句都会报错）。

## ⭐ 排版美化（2026-08-08 新增，公众号默认启用）

目标：草稿看起来像认真运营的号排出来的，不是 AI 灌的素文本。三件事：**样式排版、配图、去AI味**。

### 0. 排版首选：调用 gzh-design 技能（2026-08-10 起）

公众号稿的样式排版**默认交给 gzh-design 技能**（`F:\test\.claude\skills\gzh-design`），不再手拼下面第 1 节的模板片段：

1. **先去AI味**（本节第 3 小节规则）改出定稿，给用户过目。
2. **调 gzh-design 排版**：按其 SKILL.md 走完整流程（选主题→组件装配→`validate_gzh_html.py` 校验 0 ERROR），产出纯 `<section>` 正文 HTML 文件。用户没指定主题时按题材推荐；说"一键/直接排"就走它的全自动模式。
3. **回到本技能灌稿**：把 gzh-design 产出的 section HTML 整体经**剪贴板粘贴通道**（`ClipboardItem text/html` → Ctrl+A → Ctrl+V，见上方实测更新）灌入编辑器，内联样式原样保留。配图仍按本节第 2 小节流程插入。
4. 组合触发词："把这篇排版并发公众号""用 gzh-design 排版存草稿""排好版发公众号"——一句话即走完 排版→灌稿→存草稿 全链。

第 1 节的 mp-format 模板**降级为后备**：仅当 gzh-design 技能不可用，或用户点名"用旧模板/简单排"时使用。

**⭐ 2026-08-12 组合链首次实测跑通**（一篇 2201 字，textLen 校验→保存→字数验证全过），两个新坑：
- **`browser_run_code_unsafe` 沙箱里没有 `require`/fs**——不能在代码里读本地 HTML 文件再写剪贴板。**实测可靠路线**：`ctx.newPage()` 开新标签页打开 gzh-design 产出的 `*_预览.html`（file:// 本地路径），点它右上角"复制"按钮（渲染后富文本进剪贴板），关掉该页回编辑器 → 点正文 PM → Ctrl+A → Ctrl+V。同一浏览器剪贴板共享，还省去把大 HTML 塞进代码参数。
- 标题超 64 字会被截断，粘贴前先数一遍。
- ⚠️⚠️ **`{{作者名}}` 占位必须在灌稿后、保存前就地替换掉，不要留到"提醒用户自己改"**——2026-10-19 真实事故：5 篇存草稿后按旧流程告知用户"发表前记得替换署名"，用户没来得及看这条提醒就自己扫码发表了全部 5 篇，`{{作者名}}`/`{{一句话简介}}` 原样挂在公开文章上，且发表后在后台找不到明显入口直接改正文。本账号（<公众号名>）固定只有一个作者，**署名固定写"<笔名>"**，一句话简介按本篇内容现写一句（不超过30字，不得用占位/示例文案）。做法：粘贴正文后，在同一次 `browser_run_code_unsafe` 里用整段选区 + `execCommand('insertText')` 替换掉含"作者名"的 `<p>`（见下方代码片段），**替换成功后再点保存**，签名区任何时候都不应该在交付时还留着 `{{}}` 占位。
- 三连击（`clickCount:3`）选中签名段落**不可靠**——签名区常被拆成多个 `<span>`（如 `{{作者名}}` 单独包在一个高亮色 `<span>` 里），三连击可能只选中其中一段，插入后出现"我是{{作者名}}我是<笔名>…"的半成品。**统一用 `range.selectNodeContents(目标<p>)` + `execCommand('insertText')`** 替换整段，不要用鼠标点击选区。

### 1. 内联样式排版（后备方案）
- 公众号编辑器会过滤 `class` / `<style>` / 外部 CSS / `position`，**只有内联 `style=""` 能活下来**（135编辑器/mdnice 都是这个原理）。
- 样式片段库在 [templates/mp-format.html](templates/mp-format.html)，含 9 种组件：引导语、竖条小标题、正文段、主色重点句、金句卡、分割线、手工编号要点、图片说明、结尾互动段。生成正文时直接套。
- 规矩：**整篇只用一个主色**（默认 `#c14f3a` 暖砖红，用户指定则换）；正文 15px / 行高 1.75 / 色 `#3f3f3f`；金句卡一篇最多 2 个；别用 `<ol>/<ul>`（编辑器渲染不稳），要点用手工编号段落。
- 灌入方式不变：拼成完整 HTML 字符串 → `execCommand('insertHTML')`。注意 HTML 里全用**双引号属性**、JS 字符串用反引号模板，避免引号打架。

### 2. 配图（零 API，本地生成）
- 路线：**HTML 卡片 → Playwright 截图 → 编辑器上传**，不依赖任何图片生成 API。
- 卡片模板在 [templates/illustration-card.html](templates/illustration-card.html)（900x500 暖色卡，改字即用）。每篇 1-3 张：题图 1 张放开头，要点卡放章节处。截图存 F 盘（如本技能目录 `out/`），**别落 C 盘**。
- 生成：复制模板→改文字→另存临时 html→`browser_navigate` 打开本地文件→`browser_take_screenshot`（element 截 `.card` 或裁 900x500）。
- 插入正文（**顺序插入法**，利用"都在光标处插入"的特性）：
  1. `insertHTML` 灌入第一段正文（到配图点为止）；
  2. 点编辑器工具栏「图片→上传图片」，用 Playwright 的 file chooser / `setInputFiles` 传本地 PNG，等上传完成（图片会插到光标处）；
  3. 再 `insertHTML` 灌后续正文；重复。
  - ✅ 2026-08-12 实测跑通（一篇 3 图一次成）：点 `#js_editor_insertimage` → 等 1s → `setInputFiles('input[type="file"]', png绝对路径)` 直传成功，轮询 `img[src*=qpic.cn]` 数量递增即到位（约 2-5s/张），传完按 Escape 关菜单。**图片定位用"分段粘贴顺序插入法"**：把正文 HTML 按配图点切成 N 段（占位块删掉），每段各自跑 `wrap_preview.py`，循环「开预览页点复制→回编辑器 Ctrl+End→Ctrl+V→传图」；段落切点处开闭标签不平衡没关系，ProseMirror 按 DOM 解析自动修正。每步粘贴/传图后验 textLen 和 img 数，不达标中止不保存。备选（未用到）：PNG 转 dataURL 走剪贴板粘贴。
- 外链 `<img src>` 直接塞 insertHTML **不可靠**（发表时非 mmbiz 域名的图会被干掉），别走这条路。
- 封面图：可顺手用题图卡生成一张 900x383（公众号封面比例 2.35:1）存本地，告诉用户路径，由用户在发表时自己设置（封面设置界面复杂，不自动化）。

### 3. 去 AI 味（写稿/改稿时强制过一遍）
参照 no-ai-slop-zh 技能的思路，公众号稿硬性规则：
- 删：「在这个…的时代」「不难发现」「值得注意的是」「总而言之」类套话开头/收尾；排比三连；每段都总分总。
- 删：无信息量的升华段（"让我们拥抱变化"）。结尾用**具体的问题或行动**收，不用口号收。
- 换：空泛形容词 → 具体名词和数字（"效率提升很大"→"原来 40 分钟的活现在 3 分钟"）。
- 保留第一人称的真实细节：踩过的坑、报错原文、当时的判断，这些是人味的来源。
- 小标题别用「一、二、三」编号腔，用短句钩子（"先说结论""这里有个坑"）。
- 标点：少用破折号和分号，中文引号用「」或""。

## ⭐ 封面自动设置（2026-08-11 实测跑通，存草稿时顺手做掉）

正文+题图存草稿后，**同一页面**直接把封面也设了，用户发表时不再需要任何手工上传。用 900x383 的封面 PNG（正好 2.35:1，免手动裁剪）。

### 封面 PNG 从哪来：gzh-cover 自动出图（2026-08-13 接入）
封面图用 [[gzh-cover]] 工具（`F:\test\gzh-cover\index.html`，公网 https://daxia971.github.io/gzh-cover/ ）自动生成，统一风格、换色成系列，**不用手绘也不用 AI 画图**：
1. 起本地静态服务（或直接用公网 Pages URL），用 Playwright 开带 **URL 参数**的链接把标题灌进去：
   `?title=<主标题>&sub=<副标题可空>&tag=<栏目可空>&pal=<0-6配色>&r=head`（`r=head` 出 900×383 头图；`pal` 换色让系列文章封面成套）。
2. 页面加载后 canvas 已按参数渲染，**取图存 PNG**（在 `browser_run_code_unsafe`/evaluate 里）：
   `const d=document.querySelector('#cv').toDataURL('image/png');` → 把 dataURL 的 base64 段解码写到本地 `F:\test\表情包\_src\` 或临时目录的 `cover.png`（用 Write 之外的落盘方式；node 沙箱无 fs 时改用 Playwright 的 download 或把 dataURL 传回宿主用 py 解码落盘）。
   - 落盘最稳的做法：在宿主用 py 起脚本打开该 URL 截 canvas——或直接用本技能已有的 Playwright，在 evaluate 里 `toDataURL` 后回传字符串，再由宿主 `py -3 -c "import base64;open('cover.png','wb').write(base64.b64decode(...))"` 写文件。
3. 拿到 `cover.png` 路径后，喂给下面第 3 步的 `setInputFiles`。
> 标题用文章主标题、`tag` 用固定栏目名（如「测试笔记」）→ 整个号的封面风格统一。配色 `pal` 固定一个值就是"同一系列"，偶尔换值区分专题。

流程（同一次 `browser_run_code_unsafe`）：
1. `page.locator('#js_cover_area').scrollIntoViewIfNeeded()` → hover `.select-cover__btn.js_cover_btn_area`（**strict 模式下有 3 个同类元素，必须用这个组合类选择器 + `.first()`**）。
2. 悬停菜单出现「从正文选择 / 从图片库选择 / 微信扫码上传 / AI 配图」。**菜单是悬停态，Playwright 的稳定性重试会让它收起来导致 click 超时**——必须在 evaluate 里 JS 点可见的那个：`Array.from(document.querySelectorAll('a.js_imagedialog')).find(e=>e.offsetWidth>0).click()`。
3. 图片库对话框出现后 `page.setInputFiles('.js_upload_btn_container input[type="file"]', 封面png路径)`，轮询「下一步」按钮解禁（className 不含 disabled，最多 20 秒），JS 点它。
4. 出裁剪确认页 → JS 点「确认」按钮。
5. **轮询校验封面已挂上**（别只等 3 秒，实测有时确认要 5-8 秒才生效，等不够会误判失败）：`.js_cover_preview_new` 可见且其 `background-image`（或内部 img src）匹配 `qpic.cn|mmbiz`，最多轮 15 秒。
6. 再点一次「保存为草稿」，并校验"正文字数"没变（封面操作不该动正文）。

坑：
- 打开**已有草稿**设封面：用 `appmsg_edit`（非 _v2）URL + appmsgid + timestamp。若页面显示「系统错误(320003)」，先想到**这篇草稿可能已被发表**（发表会把草稿从草稿箱移走）——去「发表记录」（`/cgi-bin/appmsgpublish?sub=list`）核实，别当成选择器坏了瞎重试。
- 多篇批量时**一篇一次 run_code 调用**，多篇塞一个调用会超 MCP 超时上限，超时后代码还在后台跑，会跟下一个调用抢页面（实测翻过车）。

## 关于「发表」的边界（2026-08-11 与用户确认）

- 发表时微信强制**管理员扫码安全验证**，跟浏览器登录态无关，无法也不应绕过。自动化的极限 = 自动点「发表」→ 弹二维码 → 截图发给用户扫。扫码本身就是用户的最终确认，未扫码内容不会公开。
- 因此本技能的默认交付形态保持「草稿 + 封面全就绪」，用户发表时只剩：打开草稿 → 点发表 → 扫码，约 10 秒/篇。
- 订阅号「发表」不推送粉丝；「群发」每天限一次，两者别混。

## 流程 A：微信公众号（存草稿）

1. `browser_navigate` 到 `https://mp.weixin.qq.com/`（会自动带 token 跳到 home）。若跳到登录页 → 停下让用户扫码。
2. `browser_snapshot`，点「新的创作」区的**「文章」**（class `.new-creation__menu-item` 第一个）。编辑器在**新标签页**打开（URL 含 `appmsg_edit_v2`）→ `browser_tabs` 切过去。
3. 编辑器里有**两个 `.ProseMirror`** 可编辑区：
   - `nth(0)` = 标题：`.click()` → `Control+a` → `Delete` → `page.keyboard.insertText('标题文字')`（标题限 64 字）。**不要用 `.fill()`**——实测对这个 ProseMirror 标题区不稳定，偶发"DOM 有字但保存后标题是空的"；也不要用 `#title` 隐藏 textarea 的原生 setter（同样的坑，见 book-review-publish 技能 SKILL.md 第 5 步的详细说明）。
   - `nth(1)` = 正文：先 `.click()`，再逐段 `page.keyboard.insertText(line)`，段间 `page.keyboard.press('Enter')`。
   - 用 `browser_run_code_unsafe` 传入 `lines[]` 循环最省事（见"代码片段"）。
4. 小标题就是单独成段的普通文字（编辑器不会自动加粗，可接受；用户后期可排版）。
5. 点 **「保存为草稿」** 按钮（`getByRole('button',{name:'保存为草稿'})`）。成功标志：URL 变成含 `appmsgid=` 的 `appmsg_edit`。
6. **不要点「发表」。** 告诉用户：草稿在「<公众号名>」草稿箱，配封面图后自行发表。

## 流程 B：小红书（图文笔记）

小红书图文**必须有图**才出现正文框。用平台自带「文字配图」把文字转成封面卡绕过它。

1. `browser_navigate` 到 `https://creator.xiaohongshu.com/publish/publish`。`browser_resize` 到 1440x900（默认视口小，按钮会在视口外点不到）。
2. 点 **「上传图文」** tab → 出现「上传图片 / 文字配图」→ 点 **「文字配图」**（`getByRole('button',{name:'文字配图'})`）。
3. 进「写文字」面板，textbox 里输入**封面卡文字**（短、几行、做钩子），点 **「生成图片」**（`.edit-text-button-container`）。
4. 预览卡出现，有配色/风格可选，用默认 → 点 **「下一步」**。
5. 进笔记编辑页：
   - **标题** textbox「填写标题会有更多赞哦」→ `fill`，**限 20 字**，超了发不了。
   - **正文** 是 `[contenteditable=true]`，已被封面卡文字预填 → 需**先清空再写**：`click` → `Control+A` → `Delete` → 逐段 `insertText`+`Enter`。**限 1000 字**，超了要精简。
   - `#话题` 直接打是纯文本（不可点）；要可点话题用「话题」按钮挂。
6. `browser_take_screenshot` 给用户看效果。
7. **发布交给用户**（除非明确要求直接发）。小红书会自动存草稿箱，关掉也不丢。
   - 注意：实测编辑过程中有时会误触发发布跳到 `publish/success`——操作时留意，别乱点「发布」类按钮。

---

## 代码片段（正文批量输入，两平台通用思路）

公众号正文（`browser_run_code_unsafe`）：
```js
async (page) => {
  const body = page.locator('.ProseMirror').nth(1);
  await body.click();
  const lines = [ /* 每段一个字符串 */ ];
  for (let i = 0; i < lines.length; i++) {
    if (lines[i]) await page.keyboard.insertText(lines[i]);
    if (i < lines.length - 1) await page.keyboard.press('Enter');
  }
  return "done " + lines.length;
}
```

签名区占位替换（gzh-design 灌稿后固定要跑一次，粘贴正文之后、点保存之前）：
```js
async (page) => {
  const sig = '我是<笔名>，<按本篇内容现写一句简介，不超过30字>。';
  const result = await page.evaluate((sigText) => {
    const pms = Array.from(document.querySelectorAll('.ProseMirror'));
    let best=null, bestArea=-1;
    pms.forEach(p=>{const r=p.getBoundingClientRect(); const a=r.width*r.height; if(a>bestArea){bestArea=a;best=p;}});
    const ps = Array.from(best.querySelectorAll('p'));
    const target = ps.find(el => el.textContent.includes('作者名'));
    if (!target) return { ok:false, reason:'placeholder_not_found' }; // 找不到说明这篇本来就没占位，不用管
    const range = document.createRange();
    range.selectNodeContents(target);
    const sel = window.getSelection();
    sel.removeAllRanges();
    sel.addRange(range);
    return { ok: document.execCommand('insertText', false, sigText) };
  }, sig);
  return JSON.stringify(result);
}
```
`ok:true` 才算替换成功；`placeholder_not_found` 不是失败，只是这篇没有占位可换。替换完必须再读一次正文字数确认没被清空，再点保存。

小红书正文（先清空预填卡文字）：
```js
async (page) => {
  const ed = page.locator('[contenteditable="true"]').filter({ hasText: '别再用' }).first(); // 换成实际预填首词
  await ed.click();
  await page.keyboard.press('Control+A');
  await page.keyboard.press('Delete');
  const lines = [ /* 每段一个字符串，空串代表空行 */ ];
  for (let i = 0; i < lines.length; i++) {
    if (lines[i]) await page.keyboard.insertText(lines[i]);
    if (i < lines.length - 1) await page.keyboard.press('Enter');
  }
  return "body done";
}
```

## 内容改写约定
- 用户给公众号长文时，默认走「排版美化」一节的流程（去AI味改写 → gzh-design 排版 → 配图）；改写后**先给用户看一眼成稿再灌编辑器**（尤其是删改幅度大的时候）。
- 小红书版要单独改写成**短钩子 + emoji + 分点 + 结尾话题标签**的笔记体，控制在 1000 字内，标题 ≤ 20 字。
- 两个平台正文里出现的引号用中文全角「」或""，避免和代码字符串冲突。

## 收尾话术
明确回报：公众号=**已存草稿未发**（在草稿箱，签名区已填好"<笔名>+本篇简介"、不留占位，配好封面可直接发表）；小红书=**已填好内容，等你确认发布**（或已按要求发布）。发布键始终由用户掌握。

**⚠️ 报告"已存草稿"前，先去草稿箱列表核实一遍**（`https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_list&action=list&type=77&token=<token>&lang=zh_CN`）。2026-10-19 真实发生过：批量存稿后口头汇报"已存草稿"，但用户在收到汇报后很快自行发表，下次核对时草稿箱已经是"暂无素材"。如果核实时发现数量对不上或列表是空的，先去发表记录页核实是否已被发表（见 book-review-publish 技能 SKILL.md 第 7 步的核实代码），如实告知用户当前真实状态是"已发表"还是"仍是草稿"，不要凭上次汇报的记忆直接复述。
