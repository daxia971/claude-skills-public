---
name: my-dashboard
description: 维护并更新用户的「我的信息大屏」——妙搭托管的个人聚合网站（单页自包含 HTML，app_id app_xxxxxxxx，个人飞书租户）。当用户提到"大屏""我的信息大屏""更新大屏""刷新大屏新闻/微信读书/AI builder/热点""重新发布大屏"时触发。负责重跑数据采集、改写 index.html 里的 DASH 对象、用 lark-cli 重新发布。
---

# 我的信息大屏（my-dashboard）

用户手机可看的个人聚合面板。单页自包含 HTML，妙搭（Spark/Miaoda）托管。

## 路径与标识
- 本地源码主文件：`F:\test\个人大屏\index.html`
- 采集原始数据：`F:\test\个人大屏\data\`
- 本地预览：双击 `F:\test\个人大屏\打开大屏.bat`
- 妙搭 app_id：`app_xxxxxxxx`（**个人飞书租户**，lark-cli profile=`personal`，app_type=html，默认**仅创建者可见**——只认个人账号，与公司账号无关）
- 发布链接：`https://<tenant>.feishuapp.com/app/app_xxxxxxxx`
- 旧版（公司租户）已废弃：app_id `app_xxxxxxxx`，2026-12-05 迁出，用户自行在妙搭控制台删除，勿再发布到它
- 知识库笔记：`<知识库>\我的信息大屏.md`

## 重新发布命令（改完 index.html 后必跑）
```bash
cd F:/test/个人大屏 && lark-cli --profile personal apps +html-publish --app-id app_xxxxxxxx --path ./index.html --as user
```
⚠️ **必须带 `--profile personal`**：不带时 lark-cli 走默认 profile（公司租户自建应用），对这个个人 app 没有权限会失败；别回退到公司旧 app_id 发布。

## 更新的通用三步
**重跑采集 → 改写 `index.html` 里的 `DASH` 对象 → 重新发布**（上面的命令）。

## ⭐ 2026-09-22：「刷新大屏」的默认范围 = 只刷 `daily` 分类
用户明确定了规矩：**说「刷新大屏 / 更新大屏」而没有别的限定词时，只更新 `cat:"daily"` 这一类**，其余模块一律不动。
原因：68 个模块里绝大多数是跳转型小站和固定资料，多刷一次也一模一样，用户不看；每次真正会读的就是这一类。

`daily`「🔄 每日更新」共 14 个，在 `MODULES` 数组最前面，刻意按三段排：
- **① snap（我要重抓重烘焙的，就是"刷新"这个动作的全部工作量）**：`hotnews` 今日热点 / `news` 新闻联播 / `huxiu` 虎嗅 / `builder` AI Builder / `ghhot` GitHub 热门 / `weread` 微信读书 / `obsidian` Obsidian 知识点
- **② info（内容池烘焙在本页，浏览器按日期每天自动轮换，不用重发布）**：`dailybooks` 每日书单 / `bookactions` 读书行动清单 / `ideas` 每日脑洞 20 个 / `mygithub` 我的 GitHub+脑洞 —— 平时不用碰，只有往池子里加新条目时才改 HTML
- **③ live（浏览器直连公开 API，打开即最新，永远不用刷）**：`weather` 天气 / `stock` 股市汇率 / `blogger` 关注的博主

也就是说：一次默认刷新 ≈ 重抓上面 ① 那 7 个（`obsidian` 较重，要重读 vault 提炼，用户没点名时可以跳过并说明）。

**要动别的必须用户明说**，例如「更新大屏工作台」「更新大屏测试自动化」「本周工作汇总」「更新大屏读书行动」「更新大屏公众号」。
⚠️ `blogger` 里内嵌的 `DASH.xhs`（张咋啦小红书标题快照）需要登录态 Chrome 才能抓，默认刷新抓不到，会停在上一次的日期——如实说明，别假装刷过了。

## 🆕 2026-08-06 结构升级：首页改成「两级分类导航」
> 2026-09-22 调整：原 `news`「每日资讯」分类已整体并入新的 `daily`「每日更新」（见上一节），
> `ghhot` 从 dev 迁入、`ideas` / `mygithub` 从 mine 迁入、`weread` / `obsidian` / `dailybooks` / `bookactions` 从 read 迁入。
> 分类数仍是 7 个：`daily / read / dev / ai / create / life / mine`，**`news` 这个分类 id 已不存在**（但模块 id `news`＝新闻联播还在，别搞混）。
- 首页 `buildHome()` 现在渲染的是 **7 个分类文件夹**（`const CATS`），不再是平铺全部磁贴。
- 每个模块对象新增 **`cat` 字段**，取值为 CATS 的 id：`news 每日资讯 / read 读书学习 / dev 测试研发 / ai AI助手 / create 卡片创作 / life 健康生活 / mine 我的作品灵感`。
- 导航：`openCat(cid)` 进分类看该类磁贴 → `openMod(id)` 进具体模块；hash 用 `#c/<cat>` 和 `#m/<id>`（`route()` 兼容旧 `#id` 直链）。
- **加新工具的正确姿势**：往 `MODULES` 加一条并**务必带 `cat`**；link-out 类工具用 helper `ext(box, emoji,title,url,desc,foot,disc)`（内部调 `linkTool`），例：`render:function(b){ext(b,"🔍","JSON Diff","https://…","一句话",...);}`。分类计数自动算，无需改别处。
- 站点类工具已并入对应分类（dev：json-diff/bug-severity/compat/qa-interview/zentao周报/json-mock/algo/qa-ai-check…；ai：aicard/mllm/keypanel；create：金句/心情/认知/朋友圈/小红书；read：书摘等；life：体检/康复/穿衣…；mine：hub/mygithub/ideas）。下面按类型（实时/快照/资料/个人专项）的更新方式说明仍然适用。

## 模块清单与更新方式（分实时 / 快照 / 资料 / 个人专项四类）

### ⭐ 核心原则：无 VPN 也能看
用户手机没有 VPN，打不开 X / YouTube / github 等墙外原文。**所有快照类模块凡是原文在墙外，必须把内容提炼后打印到大屏上**（不能只给点不开的链接）。刷新任何模块都要遵守。

### 实时类（浏览器直连公开 API，无需刷新，打开即最新）
不需要我更新，改代码才动。
- 🌤 天气 = Open-Meteo（默认<你的城市>，可搜城市，含紫外线/穿衣）
- 📈 股市+汇率 = 东财 push2（红涨绿跌）+ open.er-api
- 🐙 GitHub 测试工具 = api.github.com search
- 🔥 GitHub 热门工具（ghhot，快照）= 我从 GitHub trending 拉近期热门技能/工具，逐条写中文"有啥用"打印进 DASH.ghhot。触发词"更新大屏 GitHub 热门"。数据结构：`ghhot:{asof,repos:[{repo,lang,stars,use}]}`，渲染函数 renderGhHot。
- ⭐ 关注的博主（blogger）= zarazhangrui 的 GitHub 工具（api.github.com 实时）+ 张咋啦小红书标题快照（DASH.xhs），渲染函数 renderBlogger。

### 快照类（我预抓、烘焙进 HTML，需手动刷新+重新发布）
用户说"更新大屏XX"时，重跑对应采集 → 更新 DASH → 重新发布：
- 📺 新闻联播近 3 天 = cn.govopendata.com 抓取 + AI 总结
- 📚 微信读书 5 本 = weread `/book/recommend`（职场/健康/认知；key 见全局 CLAUDE.md）
- 🤖 AI builder = follow-builders feed（`node prepare-digest.js` 取播客+推文）。**播客要把精华打印进 DASH.builders.podcasts[].points 数组**（无需 VPN）；推文若 feed 返回 HTTP 402 则当日无数据，恢复后把推文正文也打印进去，不要只列人名。
- 📰 今日新闻热点 = 60s API（每日简报 `/v2/60s` + 微博热搜 `/v2/weibo`）。**2026-09-15 实测：主域 `60s.viki.moe` 和 `60s-api.viki.moe` 都被 Cloudflare WAF 挡成「Attention Required!」4544 字节页面，换 UA 没用，走 HTTPS_PROXY(127.0.0.1:7897) 也没用——本机代理和直连是同一个出口 IP。可用镜像：`https://60s.b23.run/v2/60s`（当天验证 200 + 正常 JSON）。** 其他镜像 `60s-cf.viki.moe` / `api.60s-api.pp.ua` 返回空。故做快照。
- 🐯 虎嗅文章提炼 = 抓 huxiu.com 文章 meta description 再 AI 提炼（从 /article/ 链接取 ID 逐篇抓）

### 资料类（静态，改代码才变）
- 🎗 抗癌/慢病科普（**只做通用科普，不涉及任何个人病情**）
- 🍱 一日三餐随机
- 🚄 火车票 = link-out 到 12306（只给入口，不做真查询）

### 个人专项类（2026-07-29 新增 · 数据内嵌进 HTML，浏览器端按日期确定性轮换）
共用两个 helper：`daySeededPick(arr,n)`（按当天日期 y*10000+m*100+d 做种子洗牌取前 n 个，同一天固定、隔天自动换）、`todayYMD()`。这类模块**内容池烘焙在 HTML 里**：每日轮换是浏览器端算的、无需重发布；但**往池子里加新条目**（新书/新知识点/新仓库/新发文）必须改 index.html 再重新发布。
- 📖 每日书单（dailybooks，badge info）= `const DAILY_LIB`（39 本 `{ic,t,a,c,s,p}`，同步自 GitHub 仓库 daily-books 的 LIB），renderDailyBooks，每日轮换 8 本。
- 📚 专题书单（themebooks，badge info）= `const THEME_LIB`（20 本：前沿AI 7 / 各行各业 7 / 抗癌 6，均真实书目），renderThemeBooks，轮 6 本。**抗癌类须带责任声明（科普/亲历，不构成医疗建议）**。
- 💡 每日脑洞 20 个（ideas，badge info）= `const IDEA_BIG`（~60 个可落地小项目点子字符串，"标题：说明"格式，覆盖 测试/禅道·效率·读书·健康通用·内容·AI·飞书·生活），renderIdeas，`daySeededPick(IDEA_BIG,20)` 每天轮 20 个、隔天自动换、无需重发布。**往池子加新点子**要改 index.html 再重新发布。与 mygithub 里内嵌的"5 个点子"（IDEA_POOL）是两个独立池，别搞混。固定常驻，勿删。
- 🌈 心情日记（mood，badge info）= link-out 模块，renderMood，跳转到 GitHub Pages 站 `https://daxia971.github.io/mood-diary/`（每天一个表情+一句话，纯前端 localStorage，数据在用户浏览器本地）。大屏侧无数据、纯跳转；改在线地址/文案才编辑 renderMood 后重新发布。固定常驻，勿删。
- 🃏 AI 知识卡片（aicard，badge info）= link-out 模块，renderAiCard，跳转到 GitHub Pages 在线示例 `https://daxia971.github.io/ai-knowledge-cards/`（词/链接/内容→可滑动知识卡片册；生成靠飞书里的 Claude，走 `ai-knowledge-cards` 技能）。大屏侧无数据、纯跳转。固定常驻，勿删。
- 🩺 体检指标解读（labs）/🐞 缺陷等级判定（bugsev）/🧩 多模型对比板（mllm）/🌂 天气穿衣卡（dress）= 一组 link-out 磁贴，共用 `linkTool()` helper，分别跳转 GitHub Pages：health-checkup-explainer / bug-severity / multi-llm-board / weather-wear。均大屏侧无数据、纯跳转，固定常驻勿删。对应独立仓库见各站；生成/更新走各自本地项目（`F:\test\体检解读`、`bug-severity`、`multi-llm-board`、`weather-wear`）。
- 🧠 认知偏差科普（bias，badge info）= link-out 模块，renderBias，跳转到 GitHub Pages 站 `https://daxia971.github.io/cognitive-bias-cards/`（45 个认知偏差卡片，每天首屏轮换一个）。大屏侧无数据、纯跳转；词条更新走 `cognitive-bias-cards` 技能（说"更新认知偏差"），大屏一般不用动。固定常驻，勿删。
- 🐙 我的 GitHub + 脑洞（mygithub，badge info）= `MY_SITES`（开了 GitHub Pages 的公网站点，含多页 `{n,pages:[{t,u}]}`，链 github.io 不链 github.com）+ `MY_OTHER`（无公网页的技能/私有仓库，纯说明）+ `IDEA_POOL`（15 个点子，轮 5），renderMyGithub。**新增仓库或某仓库新增 .html 页时要手动补进 MY_SITES**；查 Pages 状态：`GET api.github.com/repos/daxia971/<repo>/pages`（有 html_url+status:built 才是公网可开）；列页面：git/trees?recursive=1 取 *.html。GitHub 用 PAT：`F:\test\.gh_token`，用户 daxia971。
- 🧠 Obsidian 知识点（obsidian，badge snap）= `let OBS_KP`（25 条 `{ic,cat,t,d,src}`，提炼自 `<工作目录>\` 下 个人知识库/AI行业文章/视频精华/微信读书/测试技能找bug），renderObsidian，轮 7。刷新=重读 vault 重新提炼（内容多，建议派 subagent 只读提炼返回 JSON）。
- 📱 公众号 & 小红书（mycontent，badge snap）= `MY_POSTS{gzh:[],xhs:[]}`（已发/在建标题）+ `TREND_TIPS`（7 条爆款建议，轮 5），renderMyContent。爆款建议是 AI 生成、须标注"仅供参考"。刷新=更新已发列表。
- ✍️ 读书金句卡片（quotecard，badge info）= link-out 模块，renderQuoteCard，跳转到 GitHub Pages 站 `https://daxia971.github.io/weread-quote-cards/`（从微信读书书架选书→挑金句→一键生成分享图）。**大屏侧无数据、纯跳转**，站点数据更新走 `weread-quote-cards` 技能（说"更新金句卡片"），大屏一般不用动；只有改在线地址或书数/金句数文案时才编辑 renderQuoteCard 后重新发布。此模块为固定常驻，勿删。
- ✅ 读书行动清单（bookactions，badge info，cat read，2026-08-07 新增）= `const ACTION_LIB`（`{ic,bk,t,q}`：图标/书名/行动/出处划线，来自 5 本书 16 条），renderBookActions，`daySeededPick(ACTION_LIB,5)` 每天轮 5 条、隔天自动换、无需重发布。**数据源是 `<知识库>\读书行动清单\` 下的 md 文件（weread-action-list 技能产出）**；用户新增/回顾行动清单后说"更新大屏读书行动"→ 重读该目录所有 md 的行动项 → 重写 ACTION_LIB → 重新发布。行动项多为热门划线提炼，展示时带出处金句。

## 注意
- 已砍/未做：得到听书（无开放 API）；火车票只做跳转。
- 快照类不会自动更新；用户想"每天新"需配定时任务重抓+重发布。
- 发布用 `--as user`（用户身份），失败别回退普通 profile，按 lark-shared 处理授权。
