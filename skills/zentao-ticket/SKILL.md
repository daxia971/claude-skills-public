---
name: zentao-ticket
description: 向禅道提交 Bug 工单。当用户说"提个bug"、"提单"、"提个缺陷"、"提工单"、"报个问题"、"在禅道提"、"记录一下这个bug"时触发本技能。支持多项目选择、自动判断严重程度（高/中/低/轻微）、动态指派给不同成员、携带截图上传。即使用户没有明确说"禅道"，只要是提bug/提缺陷/报问题的场景，都优先使用本技能。
---

# 禅道提单助手

帮助用户快速向禅道提交 Bug 工单，支持多项目、自动优先级判断、截图上传。

---

## ⛔ 提单前置铁律（最高优先·用户 2026-09 反复强调"老是忘、别再让我重复"）

> **每一个单——不管缺陷还是"优化/建议"单——提交或更新前，正文最上方必须有一张「标注图」，不是裸截图。** 用户已因"优化单只配现状裸图、没标要改啥"两次返工。以下是硬性检查，提单前逐条过：

1. **标注三件套（缺一不可）**：① 左上角**蓝色入口横幅**（写清菜单路径，如 `入口：一级菜单 → 二级菜单 → 具体操作`）；② 问题点**红框**（`getBoundingClientRect` 注入，像素级准）；③ 红框旁**红底白字标签**，两行写清 **`✘ 现状/实际：…` + `✔ 建议/期望：…`**——一句话说明"**要改啥**"，不是只圈不说。
2. **缺陷单**标签写 `实际→期望`；**优化/建议单**写 `现状→建议`。**优化单绝不例外**，同样要标注图。
3. 图**放正文最上方**、`width="1100"`，其后 `<hr />` 接文字正文。
4. 纯后端/接口类（无界面可截）才可省略，且必须在回复里说明为何没图——但只要有对应的"该只读却可写/该有却没有"的界面，就截那个界面标注。
5. 复用注入脚本：`scripts/annotate_shot_snippet.md`（Playwright `browser_evaluate` 直接粘、改 target 与两行文案即可）。做法：注入标注 → `browser_take_screenshot` 存 `f:/test/bug-shots/an_<单号>.png` → 走"每条Bug三步"上传内联到正文最上方。
6. 详细手法（三栏对比图/活体红框/冻结动画/省图模式）见下方「📊 进阶」与「🖼️ 省图模式」，本铁律是它们的**强制入口**：别因为是"优化单"就跳过。

---

## ⭐ 实测固化 · 内联图快速通道（**默认走这条**，2026-07 实测跑通）

用户说"提单/提bug/提禅道"时，**默认按这条流程**，不要每次再问格式、贴图要不要之类的。

### 🔑 登录/认证（**别卡在这！这是最常见的坑**）
> 用户反馈："别的会话里一说提单禅道，每次都卡在登录上。" —— 根因是不知道凭证早已存好、脚本会自动登录。看这里：

- 禅道账号密码**早就存在本机** `C:\Users\<you>\.zentao-config.json`（之前 `--setup` 存的）。`zentao_submit.py` 每次调用都会**自己读这个文件、POST `/api.php/v1/tokens` 换 token**。
- **不需要你登录、不需要问用户要账号密码、不需要驱动网页端（Playwright）去登录禅道。** 直接调脚本即可。
- 开工先跑一次 `--check-config`：
  - 返回 `CONFIG_OK` → 凭证在，**直接进提单流程**，登录交给脚本，别再纠结、别去开浏览器登录。
  - 返回 `CONFIG_MISSING` → 这时才引导用户 `--setup --url ... --account ... --password ...` 存一次（存完永久生效）。
- token 过期 / 401 / E1004 → `zentao_submit.py` 内部会**自动重新登录换新 token**（它读配置重来），**不用手动处理登录**。（注意：另一套 `zentao-cli` 会因 token 过期报 E1004 且不自动重登 —— 遇到就**别用 zentao-cli 写，改用 `zentao_submit.py`**。）
- **严禁**：cat/读取配置文件里的明文密码；在对话里向用户收集账号密码（配置已存就不用问）。Claude 全程不接触明文，登录由脚本内部完成。

### 先搞清"三件事"（别混）
1. **网页端 UI 测试** = Playwright 驱动浏览器（点按钮/填表/`browser_take_screenshot`）→ 产出**截图 PNG**（存 F 盘）。**截图只能从这一层来。**
2. **接口测试** = 直接打 API（浏览器里 `fetch` 带 token，或脱离浏览器 curl/PS 脚本）→ 产出**数据证据**（返回码、total、字段值），**不产截图**，写进正文文字。
3. **提单（本 skill / CLI）** = 把第①步的 PNG **上传+PUT 内联**进正文 + 把第②步的数据证据写进正文。
→ 所以"CLI 提单没截图"是误解：截图是①截好的，CLI 只负责上传内联。带图的单 = ①Playwright 截图 + ③CLI 上传，不需要走网页端提单。

### 铁律（每次都做）
1. **先查重再提**：用 zentao-bug-dedup 或直接读目标产品历史单（`GET /api.php/v1/products/{pid}/bugs`），命中已存在的**不重复提**，告诉用户 dup 单号。
2. **双确认**：① 出核对清单（标题/严重度/证据）给用户确认 → ② 提单前再报"即将提 N 条、指派谁"，用户点头才写。
3. **截图必附且内联正文**（不是挂附件小图标）：每条单正文末尾嵌一张真实界面截图。图存 **F 盘**（如 `f:\test\bug-shots\`），不占 C 盘；1920×1080 大图先 `Crop-Compress` 裁重点。
4. **【默认动作·用户已固化要求】每条 bug 都配「需求 vs 实际 对比图」**（红=问题、绿=期望，红线圈出具体问题点），放正文最上方——详见下方「📊 进阶：对比图 + 红线标注」。用户说"提单"即默认按这套走、**不用再特意交代**；仅当纯后端/接口类、确实没有可视对比面（无界面可截）时才可省略，且要在回复里说明为何没配图。
5. **正文按固定模板**（见下），让开发一眼定位。

### 环境 / 工具
- python 用 `C:\Users\<you>\AppData\Local\Programs\Python\Python314\python.exe`，命令前加 `PYTHONUTF8=1`（防中文乱码）。脚本在本 skill 的 `scripts/zentao_submit.py`。
- 禅道：`http://<zentao-host>`。

### 每条 Bug 三步（复制即用）
```bash
PY="C:/Users/<you>/AppData/Local/Programs/Python/Python314/python.exe"
cd "C:/Users/<you>/.claude/skills/zentao-ticket"
# ① 上传截图 → FILE_ID
FID=$(PYTHONUTF8=1 "$PY" scripts/zentao_submit.py --upload-image --image-path "f:/test/bug-shots/xx.png" 2>&1 | grep -o 'FILE_ID:[0-9]*' | cut -d: -f2)
# ② 建单（steps 先用 HTML 文件；⚠️必须同时给 --project-id 和 --product-id，缺一个静默失败）
BID=$(PYTHONUTF8=1 "$PY" scripts/zentao_submit.py --submit --project-id <PROJ> --product-id <PROD> \
  --title "标题" --steps-file "f:/test/bug-shots/steps.html" --severity <1-4> --pri <1-4> \
  --assigned-to <account> 2>&1 | grep -o 'BUG_ID:[0-9]*' | cut -d: -f2)
# ③ 把 <img> 追加进 steps 再 --update（PUT 会保留 <img> 内联渲染；回读 IMG_IN_STEPS:True 即成功）
cat "f:/test/bug-shots/steps.html" > "f:/test/bug-shots/steps_full.html"
printf '<br /><br /><b>[证据图·说明]</b><br /><img src="/index.php?m=file&amp;f=read&amp;fileID=%s" width="900" />' "$FID" >> "f:/test/bug-shots/steps_full.html"
PYTHONUTF8=1 "$PY" scripts/zentao_submit.py --update --bug-id $BID --steps-file "f:/test/bug-shots/steps_full.html" 2>&1 | tail -3
```

### 📊 进阶：需求 vs 实际「对比图 + 红线标注」（2026-08 实测固化）

**何时做**：**默认每单都做**（用户 2026-08 已明确固化："我说提单也要按这种方式"）。凡是"期望"和"实际"能并排对比的（着色错、缺控件、文案缺失、布局错位、交互异常……），都做一张对比图放正文**最上方**——不用等用户开口。唯一例外：纯后端/接口类、根本没有界面可截的，才省略并在回复说明。一张图顶一段话，开发一眼看懂错在哪。

> ⚠️ **用户 2026-08 追加固化：对比图要「放大 + 置顶 + 醒目」**——图**放正文最前面**（在 环境/复现 之前，其余分步证据在后），内联时 **`width="1100"`（放大，别用 900）**；对照卡本身也用**大字号大尺寸版**（见手法3模板）。目的：开发点开单子第一眼就是这张醒目的对比图。
>
> ⚠️ **用户 2026-08 再固化：凡有界面的 bug，对比图必须是「三栏 + 真实界面红框标注」合成的一张图**（不是纯文字三栏、也不是只贴裸截图）。同一张图里要齐全：① 顶部三栏 📘需求/规则依据(蓝) · 🔴实际结果(红) · 🟢期望结果(绿)；② 底部一块红色虚线框，**内嵌真实界面截图，并在截图上用红框圈出问题点 + 红底白字标签**（做法：在真实页面用 `getBoundingClientRect` 注入红框/标签 div → 截真实界面图 → 把该 PNG 以 base64 内嵌进对照卡 HTML 的 evidence 区 → 起静态服务 navigate 后 `browser_take_screenshot fullPage` 出成品）。期望结果那栏**务必写清**。纯后端/接口类无界面可截时，底部可省略截图、只保留三栏（并在回复说明）。参考成品：禅道 #<单号>。
>
> ⚠️ **用户 2026-08 再固化：除了上面的三栏对比图，每个界面 bug 还要额外配一张「入口截图」**——目的是让开发**一眼看清是哪个菜单/入口路径**的问题（用户原话："一下子看不出来是哪个入口路径的问题"）。做法：在**真实界面**上注入 ①一条**蓝色"入口横幅"** div（内容写菜单路径，如 `入口：一级菜单 → 二级菜单 → 操作`，固定左上角）②问题点**红框 + 红底白字标签** → 直接 `browser_take_screenshot`，**这张真实标注图直接当证据 PNG 上传**（不必再套对照卡外壳，原图即证据、更省事更聚焦）。所以一个界面 bug 的证据 = 「三栏对比图(需求/实际/期望)」+「入口截图(蓝横幅路径 + 红框问题点)」两张，都 `width="1100"` 内联到正文最前面。参考成品：禅道 #<单号>。
> 入口横幅注入片段：`const b=document.createElement('div');b.className='qa-anno';b.textContent='入口：菜单A → 菜单B → 操作';b.style.cssText='position:fixed;left:20px;top:12px;background:#1f6fd6;color:#fff;font:700 16px system-ui;padding:8px 14px;border-radius:8px;z-index:100001';document.body.appendChild(b);`（红框用手法1的 getBoundingClientRect 注入；截完 `.qa-anno` 记得清）。

**配色约定**：🟥红=问题/实际　🟩绿=需求/期望/正确　🟦蓝=需求条款原文。

**三种标注手法（按场景选，可组合）**

1) **活体红框（像素级准，首选）**——在真实页面注入定位 div，坐标由 `getBoundingClientRect()` 算，再截图。避免在静态图上瞎估坐标。
```js
// browser_evaluate：给某单元格叠红框+标签，然后 browser_take_screenshot 视口/元素
() => {
  document.querySelectorAll('.qa-anno').forEach(e=>e.remove());   // 先清旧标注
  const el = /* 用 querySelector/文本匹配定位目标元素 */;
  const r = el.getBoundingClientRect();
  const box=document.createElement('div'); box.className='qa-anno';
  box.style.cssText=`position:fixed;left:${r.left-3}px;top:${r.top-3}px;width:${r.width+6}px;height:${r.height+6}px;border:3px solid #e11d48;border-radius:6px;z-index:99999;box-shadow:0 0 0 2px #fff;pointer-events:none`;
  document.body.appendChild(box);
  const lb=document.createElement('div'); lb.className='qa-anno'; lb.textContent='✘ 说明文字';
  lb.style.cssText=`position:fixed;left:${r.right+8}px;top:${r.top-6}px;background:#e11d48;color:#fff;font:600 12px system-ui;padding:4px 7px;border-radius:6px;z-index:100000`;
  document.body.appendChild(lb);
}
// 元素在父容器内定位时用 position:absolute（父设 position:relative），坐标减去父的 rect。
```
> ⚠️ **用户 2026-08 固化：红框标注是「对比图之上的加强」，不是替代**——有界面的 bug，除三栏对比图外，真实界面截图上**必须再用红框精确圈住出问题的那个元素/那一行 + 红底白字标签**，让开发一眼定位"就是这里"。
> ⚠️ **自动滚动/轮播列表必须先冻结再标注（2026-08 实测踩坑+验证）**：`position:fixed` 红框按截图那一刻坐标画，但某些列表在**自动上滚**（CSS animation translateY 实现，靠 `:hover` 暂停），注入框到截图之间内容已滚走 → 框**错位到别的行**。合成 `mouseenter` 事件**触发不了 CSS :hover 暂停**（实测无效）；直接 `hover` 又因元素"移动中不稳定"报错；改 `scrollTop` 的 defineProperty 会**破坏 Vue 渲染**（列表变空）。
> **✅ 正解：注入全局 CSS 强制停所有动画**（实测稳、不破坏渲染、刷新即恢复）：
> ```js
> // browser_evaluate：冻结所有 CSS 动画/过渡
> let st=document.getElementById('qa-freeze')||document.head.appendChild(Object.assign(document.createElement('style'),{id:'qa-freeze'}));
> st.textContent='*{animation:none !important;animation-play-state:paused !important;transition:none !important;}';
> // 验证：隔 700ms 两次读同一元素 getBoundingClientRect().top 相等即已冻结，再走手法1贴框
> ```
> 冻结后元素坐标稳定，再注入红框、截图。静态区域（KPI卡/筛选区/表单/顶栏）无此问题，天然像素级准——优先挑静态锚点。
> **定位技巧**：叶子节点精确 `textContent===` 匹配最稳；文本被拆成多层时用"最小包含元素"（含子串且 `textContent.length-子串.length<阈值`，按面积升序取最小）；input 的值在 `.value` 非 `textContent`（按 `querySelectorAll('input')` + value 正则定位）。

2) **紧凑元素截图**——给目标元素打标记再截，出来就是裁好的小图，便于叠红框/拼装：
```js
el.setAttribute('data-test','x'); el.scrollIntoView({block:'center'});
// 然后 browser_take_screenshot  target=[data-test="x"]  filename=shots/xx.png
```

3) **对照卡合成（需求侧面板 + 实际截图 + 红/绿标注）**——写一个自包含 HTML，左"需求"面板（图例表/条款文本/应有样式参照图）、右"实际"截图 `<img>` 叠红框，截 fullPage 出成品图。
   - ⭐ **推荐大字号三栏模板（2026-08 实测好用、醒目）**：顶部深色标题条（含 `P几严重度` + `产品版本` 标签 + 一句话标题）；下面**三栏并排**：📘需求/规则依据(蓝框#409eff) · 🔴实际结果(红框#e64340) · 🟢期望结果(绿框#2ba471)；栏内关键值用 `.k` 等宽代码块；接口/数据类问题把"实测请求+返回码"贴进红栏、把"对照做对的地方"贴进绿栏；UI 类再在下方加一条红色虚线框内嵌真实界面截图。**尺寸放大**：body `width:1400px`、标题 28px、正文 17px、代码块 16px（小字号在禅道里看不清）。底部一行灰色 `回归判据`。生成脚本用 node 写 HTML 到 `f:/test/bug-shots/`，起静态服务后 `browser_navigate` + `browser_take_screenshot fullPage scale=device`。
   - ⚠️ **playwright-mcp 禁 `file://`**：本地 HTML 要能 navigate，得起个静态服务托管 `f:/test`：
     ```js
     // scratchpad/server.js（node，run_in_background）
     const http=require('http'),fs=require('fs'),path=require('path');
     http.createServer((q,s)=>{const fp=path.join('f:/test',decodeURIComponent(q.url.split('?')[0]));
       fs.readFile(fp,(e,d)=>{if(e){s.writeHead(404);return s.end()}s.writeHead(200);s.end(d)})}).listen(8899);
     ```
     然后 `browser_navigate http://127.0.0.1:8899/proto/cmpN.html` → `browser_take_screenshot fullPage`。HTML 里图片用 `http://127.0.0.1:8899/shots/xx.png` 引用（同源，免 base64）。
   - **需求侧素材来源**：① 需求原型 HTML（拷进 f:/test 用同一服务渲染后截图/取文案）② 需求文档条款原文 ③ **同应用里做对了的模块**当"应有样式"参照（如"模块A有月份筛选"对照"模块B没有"）。

**落库**：对比图就是普通 PNG，走上面"每条 Bug 三步"的 `--upload-image` 拿 FID，**放大内联到 steps 最上方（图在最前、正文在后）**：
```bash
# width=1100 放大醒目；图置顶，环境/复现等文本正文接在 <hr /> 之后
printf '<b>【需求 vs 实际 对比图】</b><br /><img src="/index.php?m=file&amp;f=read&amp;fileID=%s" width="1100" /><br /><br /><hr /><br />' "$FID" > steps_cmp.html
cat steps_full.html >> steps_cmp.html   # 对比图在最前，其余分步证据在后
# --update --steps-file steps_cmp.html  → 回读 IMG_IN_STEPS:True
```

**坑位提醒**：截图 `filename` 必须落在允许根目录下（如 `f:\test\...`，别写 D 盘 scratchpad，会被拒）；Vue 重渲染会清掉注入的 `data-test`/`.qa-anno`，**每次操作前重新打标记**；中文标签别用非常见符号（曾打出乱码"�"），用 ✔✘✓✗ 即可。

### 🖼️ 省图模式（2026-08 实测固化 · 每单默认这么做，防"本会话图片累计到上限"）

> 背景：一次会话里"看过"的图会实打实占上下文，攒到几十张后新图会被 API 拒读（"media removed / rejected"），当场没法回读自检。根因是"读图额度=上下文占用"，**同一份资源、无法只重置额度而不动上下文**（`/compact` 能腾空间但会丢图且要手动）。所以从源头省着用，规则如下：

**分清两件事——省的是"我回读自检"，绝不省"给开发看的位置信息"：**

1. **给开发的图：位置信息必须给足，一点不省。** 裁图的标准是"**裁到能自解释为止**"，不是裁成孤立一个格子。每张证据图都要齐：① 左上角**蓝色入口横幅**（写清菜单路径，如"一级菜单 → 二级菜单 → 具体列表"）② 问题点**红框 + 红底白字说明** ③ 保留一点**周边参照物**（表头、相邻列）。三样齐了，图裁得再紧，开发也一眼知道"哪个页面、哪个位置"。
2. **我的回读自检：省着读，不省判断。** 红框坐标来自 `getBoundingClientRect` 真实坐标 + DOM 文本，图裁不裁、我读不读，红框都已画在对的位置；回读只是"看红框有没有画歪"的保险动作，不是定位手段。
   - **做法：每提一单只回读它自己那一张、读完即弃**（不要攒一堆再统一读——那样必触顶）。这样既基本不触顶、又能当场发现画歪。
   - **能不读就不读**：接口/DOM 类判定用坐标+文本，一轮 fetch 判完，压根不进图。
   - 截图**先裁重点再读**（`Crop-Compress`），别读 1920×1080 全屏大图（一张约 1500~2500 token）。
3. **残留风险 & 兜底**：万一坐标算错/Vue 重渲染冲掉标注、而我当场没读到，就会画歪却发现不了——此时**靠用户扫单子时反馈"这张歪了"，下轮针对性重截那一张**。这是省图模式已知的、可接受的代价。
4. **真触顶了**：告诉用户"本会话图片累计到上限、这几张没能亲眼回读自检"，建议**换新会话**（额度随新上下文重置）后针对性复核；别硬试重读。

### 正文（steps.html）固定框架
**目标：开发打开单子，一眼看出"啥问题" + "从哪查"。** 骨架固定，细节按 bug 类型增减。

**① 必填骨架（每条都要，缺一不可）**
```
<b>环境</b>：http://<地址>　<模块>　<版本>　<账号><br /><br />
<b>复现步骤</b><br />1. ...<br />2. ...<br /><br />           ← 让开发能重现
<b>实际结果</b><br />...（附证据：接口 GET/POST+返回、或页面现象）<br /><br />  ← "啥问题"，一眼看出
<b>期望结果</b><br />...<br /><br />                              ← 对比出错在哪
<b>定位</b><br />...<br /><br />                                   ← ★核心：给根因线索，让开发少走弯路
<b>回归判据</b><br />· 入口：<接口 GET/POST 路径 ／ DOM 选择器 ／ 或"必须UI(视觉类)"><br />· 判定：<修复后应得到什么><br />· 当时实测：<本次探到的错误值><br /><br /> ← 【必填·铁律】回归照此跑，接口/DOM 类一发请求即判、不用开浏览器
—— 提单人：<真实姓名>（<日期>）
+ 正文末尾内联一张证据截图（见上传/内联流程）
```
> ⚠️ **铁律（用户明确要求，别再遗漏）**：上面「回归判据」块**每张单必带**，不是可选。理由与写法见下方「★ 回归判据」节；探索用浏览器打头、**回归用接口打头**。
> ⚠️ **断言层登记规则（2026-09-17 用户修正）**：**只有「线上逃逸」的缺陷才追 oracle 台账**，测试环境提单**不追**（测试期抓到=没漏检，是战果不是漏检，塞进去会稀释漏检率、灌满台账）。
> - 判断：这条 bug 是**上线后线上才暴露**的吗？是→提完单顺手往 `<知识库>\质量流水线资产\_断言分层与漏检率\oracle台账.md` 追一行（当时层/该在层/换层代价）+ 同步 `data\oracle-ledger.json`；否（测试环境发现）→**不追**。
> - 拿不准"当时层"就问一句再登，**不许编**；只登真实确认的线上逃逸缺陷。
- **实际结果 = "一眼看出的问题"**：写现象 + 硬证据（接口返回值 / 具体数字 / 页面表现）。
- **定位 = "定位方式"（本框架的灵魂，绝不能省）**：指到根因线索——哪个**接口**、哪个**字段**、哪个**事件/触发时机**、**前端还是后端**、能给出推断的**代码位置/逻辑**最好。例：
  - "接口 xxx-suggest 只绑在 A 字段 change 事件，改 B 字段不触发"
  - "LIKE 未转义 % / _"
  - "清空逻辑漏了某个字段"
  - "比率 = 实际/标准（应确认分母口径）"

**② 可选补充段（有才加，别硬凑）**
`对应需求/模块`（关联需求点）、`影响`（波及范围/严重性）、`建议`（怎么改）、`备注`（待确认/非必现说明）。

### ★ 回归判据（提单时顺手写，回归时照着跑）

**为什么在提单这一刻写**：此时手里正好有回归要用的全部东西——怎么复现、判定依据、当时实测值。事后回归得重读整篇正文再翻译成检查动作，纯浪费。这几行本质就是「期望结果」的**可执行版**。

**写在正文末尾**（跟单子绑死，换会话/换人都在；开发改完能自测；不用另外维护本地文件跟单号对账）：

```
<b>回归判据</b><br />
入口：GET /api/<模块>/<接口>?deviceSn=<SN><br />
断言：runTime &lt;= planTime<br />
实测：2026-08-04 runTime=300 planTime=240 → 125% 不通过<br />
```

**「入口」按三档写**（决定回归时用什么工具，别一股脑开浏览器）：

| 类型 | 入口写法 | 典型例子 |
|---|---|---|
| 接口/口径类（**多数**） | 接口 URL + 断言字段 | 利用率超100%、planTime 恒0、异常参数返回码/内部路径泄露 |
| 前端集成类 | DOM 选择器 / 页面文案断言 | 后端有数据但前端无展示位、字段显示"–"、正常信息被标红 |
| 渲染类 | 只能写「截图人工看」+ 复现路径 | 弹框遮挡、标签越界、切换后画面不同步 |

⚠️ **Unity/WebGL canvas 里的文字 DOM 读不到**（`querySelectorAll` 返回 0 条），这类**不要写成自动断言**，老实写"需人工看图"。

**铁律：记原始值，不要只记「通过/不通过」**

`实测` 那行必须落具体数字。教训：某单原判据写死"告警项 X 恒为 60"，后续采到 X=75 直接把原断言推翻，而这个 75 恰恰指向"公式符号可能写反"这条更关键的线索——**如果只存"不通过"，这条线索就永远发现不了。断言可能是错的，原始值不会错。**

每次回归把新实测值**追加**（不是覆盖）进正文，就攒出可 diff 的时间序列。实战中最硬的证据往往是序列而非单点（如连续 7 天 runTime/planTime 全部越界，比某一次超标有说服力得多）。

**回归动作**：读判据 → 照着跑 → 通过则关单、不通过则激活并追加新实测值。
- 接口/DOM 类**一轮 fetch 就能判完**，不用开浏览器（回归与探索测试相反：探索 MCP 打头，回归接口打头）。
- 截图只作为禅道证据上传，**不要 Read 进上下文**（1920×1080 全图约 1500–2500 token，大头就在这）。真需要判读时只读那一张。
- 端点（实测踩过，2026-08 复核）：**三个状态流转动作全是 POST**，直接打 REST 时方法别搞错——
  - 关单：`POST /api.php/v1/bugs/{id}/close`（body 可带 `comment`）。
  - 激活：`POST /api.php/v1/bugs/{id}/active`（**不是** `/activate`、**不是** `/reopen`，这俩 404），需带 `openedBuild=["trunk"]`。
  - 解决：`POST /api.php/v1/bugs/{id}/resolve`，需带 `resolution`（如 `fixed`/`bydesign`/`willnotfix`）+ `resolvedBuild=["trunk"]`。
  - ⚠️ **鉴权头是 `Token: <token>`，不是 `Authorization: Bearer <token>`**（2026-08-21 实测：写 Bearer 直接 401）。自己 `requests.post` 时 `headers={'Token':tok,'Content-Type':'application/json'}`；复用 `zentao_submit.py` 的 `api_post()` 最省事（它已用对 Token 头且 401 自动重登）。注：`api_post` 对空响应体会抛 `Expecting value` JSON 解析错，但**操作其实已生效**——别被这个报错骗了，回读 `status/resolution` 确认即可。
  - **resolution 怎么选（用户固化的关单口径）**：回归确认开发已修好 → `fixed`；产品确认可接受/不改、或需求变更 → `bydesign`；明确不修 → `willnotfix`。关单留言里写清依据（"回归通过"/"产品确认可接受"/"需求变更"）。
  - ⚠️ **resolve 是 POST 不是 PUT**：`zentao bug resolve help` 的输出写的是 `HTTP: PUT /bugs/{id}/resolve`，**是错的**；直接 `PUT` 会返回 200 但抛 `Fatal error: class bugResolveEntry does not have a method "put"`，resolution 写不进去（表现为关了但"解决方案"字段空白）。
  - **关成某 resolution（如 bydesign）的完整顺序**：先 `POST /active`（若当前是 closed，必须先激活成 active 才能 resolve）→ `POST /resolve`（带 resolution）→ `POST /close`。少了 resolve 那步，close 也能把状态置 closed，但 resolution 字段是空的。
  - 实现方式：`zentao-cli` 的 `bug resolve/close/activate` 命令本身可用，但 **token 易过期（E1004 且不自动重登）**；稳妥做法是复用 `zentao_submit.py` 的 `load_config()/get_token()` 自己 `requests.post`（脚本内部读配置登录、不接触明文密码，Token 401 自动重登）。`zentao_submit.py` 本身没内置这三个动作，需临时写小脚本调用（用完即删）。

### 已知项目默认值（够就直接用，不用再问）
| 产品/项目 | product-id | project-id | 常用指派 account | 标题前缀 |
|---|---|---|---|---|
| <系统A> | <PID> | <PROJ> | <dev_account> | 【<系统A>】... |
| <系统B> | <PID> | <PROJ> | 开发 <dev_account>／产品 <pm_account> | 【<系统B>】... |

**指派分流原则**（用户明确要求）：**代码/实现问题一律给开发，需求/口径未定义的才给产品。** 别把实现 bug 挂产品名下等口径——判断依据是"这条改代码就能解决吗"，能就给开发。

（其它产品：`zentao_submit.py --list-projects` 拿 project-id，`--list-members --project-id X` 拿 account；product-id 看禅道 bug 列表 URL 的 productID。）

### 严重度/优先级速判
致命1/严重2/一般3/轻微4；pri 一般跟 severity（紧急1/高2/中3/低4）。崩溃白屏500数据错=1；主功能不可用=2；部分异常=3；文案/样式/待确认=4。

### 绝对不要
- ❌ 不要用**裸 REST** `POST /api.php/v1/products/{id}/bugs` 建单：openedBuild 处理不对会 200 错误页/201 空 body **静默不落库**，HTML steps 还报 `stdClass could not be converted to string`。
- ❌ 不要用 **zentao-cli**（npm 的 `zentao bug create/update`）**建单/指派/写 steps**：① `bug create/update` **不暴露 assignedTo 字段**，`--data` 直传 JSON 会 500 → **指派不了人**（别的会话在这卡住、退回让用户网页登录，就是这个坑）；② 它把 HTML/`<img>` 转 Markdown 整个丢掉。**zentao-cli 只用来读数据/查重。建单+指派+贴图一律用 `zentao_submit.py`（`--assigned-to <账号>` 一次带上，实测可用）。**
- ℹ️ 指派后若某单显示指派给了"提单人自己"且状态 resolved/closed，是**开发已解决、禅道自动弹回 reporter 验收**的正常流程，不是没指派。
- ❌ 图片 URL 只能用 `/index.php?m=file&f=read&fileID={ID}`（HTML 里写 `&amp;`）；`/file-read-{id}.png` 会变登录页破图；base64 内嵌会被过滤。

> 详见记忆 zentao-submit-need-project-and-product / zentao-image-upload-field / ticket-attach-ui-screenshots / zentao-bug-title-convention。以下是原始通用流程（快速通道覆盖不到时参考）。

---

## 首次使用 / 配置检查

**先用对 python**：本机 PATH 里的 `python`（workbuddy 3.13.12）没装 requests，会误报"缺依赖"。用这个：

```
C:\Users\<you>\AppData\Local\Programs\Python\Python314\python.exe
```

（该环境的 site-packages 曾被 DLP 透明加密导致 `import requests` 报 null bytes，用户已解密，现可用。若又报 null bytes，说明被重新加密，改用 `scripts/zentao_inline_image.ps1` 的 PowerShell 版。）

运行以下命令检查配置是否存在：

```bash
python scripts/zentao_submit.py --check-config
```

- 如果返回 `CONFIG_OK`，直接进入提单流程。
- 如果返回 `CONFIG_MISSING`，引导用户完成配置：

```
需要配置禅道连接信息，请提供：
1. 禅道地址（如 http://zentao.company.com）
2. 账号
3. 密码

配置将保存到 ~/.zentao-config.json，之后无需重复输入。
```

然后运行：
```bash
python scripts/zentao_submit.py --setup \
  --url "用户提供的地址" \
  --account "账号" \
  --password "密码"
```

---

## 提单流程

### 第一步：收集信息

从用户描述中提取以下信息（缺失的逐一询问）：

| 字段 | 说明 | 是否必填 |
|------|------|----------|
| 标题 | Bug 的简短描述，20 字以内 | 必填 |
| 详细描述/步骤 | 复现步骤或现象 | 建议填写 |
| 项目 | 见"选择项目"步骤 | 必填 |
| 指派给 | 见"选择指派人"步骤 | 必填 |
| 严重程度 | 见"自动判断严重程度"步骤 | 自动判断 |
| 截图 | 用户上传的图片 | 可选 |

---

### 第二步：选择项目

列出所有可用项目：

```bash
python scripts/zentao_submit.py --list-projects
```

输出格式：`ID:名称`，展示给用户选择。若用户已在描述中提到项目名，自动匹配。

---

### 第三步：选择指派人

根据所选项目列出成员：

```bash
python scripts/zentao_submit.py --list-members --project-id <PROJECT_ID>
```

输出格式：`account:真实姓名`，展示给用户选择。

---

### 第四步：自动判断严重程度

根据用户描述，判断严重程度（severity）和优先级（pri），**无需询问用户，直接判断后告知**：

#### 严重程度（severity）判断规则

| 级别 | 值 | 判断依据（出现以下关键词/情形） |
|------|----|-----------------------------|
| 致命 | 1 | 系统崩溃、白屏、500错误、数据丢失、数据错误、无法登录、核心功能完全不可用、支付失败、安全漏洞 |
| 严重 | 2 | 主要功能异常（无法保存/提交/查询）、功能完全不可用但有绕过方案、严重影响使用 |
| 一般 | 3 | 功能部分异常、界面错误但不影响使用、某些场景下才出现 |
| 轻微 | 4 | 文字错误/错别字、UI 对齐/样式问题、建议优化、偶发且影响小 |

#### 优先级（pri）判断规则

| 优先级 | 值 | 判断依据 |
|--------|----|----|
| 紧急 | 1 | severity=1，或用户明确说"紧急"、"立刻处理" |
| 高 | 2 | severity=2，或用户说"尽快"、"重要" |
| 中 | 3 | severity=3，默认 |
| 低 | 4 | severity=4 |

判断完后，用一句话告诉用户："根据描述，自动判断为**{级别名}**问题（severity={值}，优先级={值}）"，并允许用户修改。

---

### 第五步：上传截图（如有）

**默认要求：截图直接显示在正文里（打开单子就能看到大图），不是挂成附件小图标。** 这是本项目的固定约定，不用每次问。

推荐用 PowerShell 版工具（`scripts/zentao_inline_image.ps1`），它同时解决上传、内嵌、指派：

```powershell
. scripts/zentao_inline_image.ps1
ZT-Init
# 大屏类 1920x1080 全图先裁关键区域，图小且重点突出
Crop-Compress -Src 'F:\shots\full.png' -Out 'F:\shots\crop.jpg' -X 350 -Y 760 -W 1560 -H 320
$fid = ZT-Upload 'F:\shots\crop.jpg'
ZT-AppendImage -Id <BUG_ID> -FileId $fid -Caption '证据图·xxx' -Assignee '<dev_account>'
```

#### 必须遵守的事实（实测禅道开源版 22.2，踩过的坑）

| 事项 | 结论 |
|------|------|
| 正文图片 URL | 只能用 `/index.php?m=file&f=read&fileID={ID}`（HTML 属性里写 `&amp;`）。`/file-read-{id}.png` 返回登录页 HTML → 破图 |
| 写 steps 的通道 | **必须走 REST API `PUT /api.php/v1/bugs/{id}`**，HTML `<img>` 会被完整保留并渲染 |
| zentao-cli | **绝不能用它写 steps**：会把 HTML 转成 Markdown，`<img>` 被整个丢弃。只用来读数据 |
| base64 内嵌 | `data:image/...;base64` 会被服务端过滤，无效，别浪费时间 |
| 是否要挂附件 | 不需要。文件上传后即可在正文引用，附件区保持干净 |
| python requests | 本机被 DLP 透明加密，`import requests` 报 null bytes。用 PowerShell 版，别再逐个找 python |
| 命令行长度 | 走 CLI 传超长 steps 会报 `filename or extension is too long`（约 30KB 上限）；REST API 无此限制 |

若坚持用 python 脚本（环境正常时）：

```bash
python scripts/zentao_submit.py --upload-image --image-path "/path/to/shot.png"
```

返回 `FILE_ID:xxxxx`。**注意：`--file-ids` 只会挂成附件，不会在正文显示**，要正文显示仍需按上表用 REST API 写带 `<img>` 的 steps。

---

### 第六步：提交工单

收集完所有信息后，提交工单：

```bash
python scripts/zentao_submit.py --submit \
  --project-id <PROJECT_ID> \
  --title "标题" \
  --steps "详细描述/步骤" \
  --severity <1-4> \
  --pri <1-4> \
  --assigned-to "account名" \
  [--file-ids "id1,id2"]
```

成功后返回：`BUG_URL:http://...`，将链接展示给用户。

---

## 完整示例对话

**用户**："<系统A>里扫码之后页面白屏了，提个单给<开发>"

**Claude 操作流程：**
1. 列出项目 → 匹配"<系统A>"
2. 匹配指派人 → 找到 <dev_account>
3. 判断严重程度 → "白屏" → severity=1（致命），pri=1（紧急）
4. 告知用户："已自动判断为**致命**问题（severity=1，优先级=紧急），如需修改请告知"
5. 提交工单 → 返回链接

---

## 错误处理

| 错误信息 | 处理方式 |
|---------|---------|
| `TOKEN_EXPIRED` | 自动重新登录后重试 |
| `PROJECT_NOT_FOUND` | 展示项目列表让用户重新选择 |
| `USER_NOT_FOUND` | 展示成员列表让用户重新选择 |
| `UPLOAD_FAILED` | 提示截图上传失败，询问是否不带截图继续提单 |
| 网络错误 | 提示检查禅道地址和网络连接 |
