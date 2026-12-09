---
name: zentao-regression
description: 对禅道里已解决的 Bug 做回归验证并按开发处理意见决定关闭/重开。当用户说"回归""回归一下""回归bug""跑回归""验证已解决的单""这些单回归下"时触发。核心规则（用户已固化）：读开发的解决方案+评论——是「设计如此/产品需求如此」且不与PRD冲突就直接关闭；是「外部原因/无法重现/不予解决」或「设计如此但与PRD冲突」就不自动动，列给用户确认，用户点头才重新打开(激活)。fixed 类先跑该单正文里的「回归判据」再定关/开。
---

# 禅道回归助手

用户说「回归」时，**不用再解释流程**，直接按下面这套跑。目标：把开发已处理（resolved）的单，按开发意见 + PRD 一致性，判定为「关闭」或「拿给用户确认后重开」。

## ⛔ 每次回归两条硬规矩（2026-09-19 用户再三强调·最高优先）

1. **每单必看「历史记录」里开发的文字评论，不能只看 `resolution` 字段。** 开发常在解决备注里写关键信息（如"已部署，可以回归"／"外部原因，已由他人处理"），而且一个单可能来回多次（我重开过→开发再解决），**只有看历史评论才知道最新那次到底修没修、修的是什么**。REST 拿不到评论，必须走 §② 的网页会话 fetch。看不到就让用户贴过来，别凭 resolution 猜。
2. **关闭（或重开）时必须写评论说明依据。** close/active 的 body 一律带 `comment`，写清「回归依据」——通过了写实测到什么（对上了哪条回归判据）、bydesign 关写"产品口径接受/设计如此且不与PRD冲突"、重开写"回归不通过：实测X vs 期望Y"。**禁止无评论关单**（开发/产品看不到你凭什么关）。

## 一句话规则（用户 2026-08-26 固化）

> **读开发的解决方案 →**
> - **「设计如此 / 产品需求如此」且不与 PRD 冲突 → 直接关闭**（用户已授权，不用再问）
> - **「fixed 已修复」→ 先跑该单正文的「回归判据」**：通过→关闭(resolution 保持 fixed)；不通过→列给用户确认，确认后重开
> - **「外部原因 / 无法重现 / 不予解决(willnotfix) / 重复」→ 不是"需求如此" → 列给用户确认**，用户点头才重新打开(激活)
> - **「设计如此」但与该单提单时引用的 PRD 条款冲突 → 视同"不是真需求如此" → 列给用户确认**（别被 bydesign 标签骗了，要对着 PRD 核）
>
> ⚠️ 关闭是对外/较难逆的动作：**bydesign-合理** 与 **fixed-回归通过** 这两类是用户预授权、可直接关；**其余一律先列清单给用户拍板**，别自动重开也别自动关。用户确认重开后再激活。

## 回归全流程（复制即用）

### ① 拉「已解决」的单
```bash
# 目标产品的 resolved 单（默认<系统A> product <PID>；其它产品换 id）
zentao bug --product=<PID> --filter='status:resolved' --pick=id,title,resolution,resolvedBy,assignedTo --format=json
```
- 只回归 **status=resolved** 的（active=开发还没动，不在回归范围；closed=已了结）。
- 若用户指明"回归某几个单/某功能"，就只取那几个 id：`for id in ...; do zentao bug $id --pick=id,title,status,resolution,resolvedBy --format=json; done`

### ② 读开发的「解决方案 + 评论」（关键！）
- `resolution` 字段：`fixed / bydesign / external / willnotfix / duplicate / notrepro / postponed / tostory`。
- ✅ **首选（2026-09-19 实测，本实例 <zentao-host>）：REST `GET /api.php/v1/bugs/{id}` 直接返回 `actions` 数组，里面就有全部历史评论！** 每个元素 `{action, date, actor/by, comment, extra}`——`action` 取 `resolved/activated/closed/commented`、`comment` 就是开发/我写的文字（`extra` 是 resolution 或指派人）。一个 Python 循环就能把所有单的开发评论拉齐、按时间看清"来回几次、最新那次修没修"，**不用登录网页、不用抓 HTML iframe**。复用 `zentao_submit.api_get(cfg, f"/bugs/{id}")["actions"]` 即可。这是最省 token 的读评论方式。
- ⛔ 旧写法（网页 fetch）留档备用，仅当 REST actions 为空/被裁时才用：禅道 22.x bug 详情在**空 src 的 iframe 里异步加载**，`browser_evaluate` 读顶层 DOM 只有导航条。**登录后在页面里 `fetch` 服务端原始 HTML 再去标签正则**：

> ⚠️ **这一步要在「终端 Claude Code」里做，桌面端做不了**（2026-09-11 实测）。
> 桌面端的 `claude-in-chrome` 有安全层：脚本里出现带查询串的 URL、或返回内容含查询串/Cookie，
> 一律返回 `[BLOCKED: Cookie/query string data]`。禅道所有地址都是 `?m=xx&f=xx`，**必然触发**；
> 三种写法全被拦（`credentials:'include'` / 字面 URL / `location.href`）。
> `get_page_text` 也不行——只拿到顶层导航条，正文在那个 src 为空的 iframe 里（实测顶层 innerText 仅 47 字）。
> **不要在桌面端想办法绕过这个拦截**。换终端跑，或直接让用户把评论贴过来。
>
> 另：下面涉及网页登录，但 **Claude 不替用户往登录框里敲密码**。
> 要读就用用户已经登录好的浏览器会话，或让用户自己登录后再接手。

```js
// browser_navigate 到 http://<zentao-host> 并登录后（网页账号见下），browser_evaluate：
async () => {
  const out={};
  for(const id of [/*bug ids*/]){
    const html=await (await fetch('/index.php?m=bug&f=view&bugID='+id)).text();
    const plain=html.replace(/<script[\s\S]*?<\/script>/g,' ').replace(/<[^>]+>/g,' ')
       .replace(/&nbsp;/g,' ').replace(/&gt;/g,'>').replace(/&lt;/g,'<').replace(/\s+/g,' ');
    const grab=[]; for(const kw of ['解决方案','外部原因','设计如此','无法重现','重复','不予解决','由谁解决']){
      let i=plain.indexOf(kw); while(i>=0){ grab.push(plain.slice(Math.max(0,i-30),i+120)); i=plain.indexOf(kw,i+1); if(grab.length>25)break; } }
    out[id]=[...new Set(grab)].join('  ||  ').slice(0,1000);
  }
  return out;
}
```
- 网页登录（读评论用；提单/关单用不到）：`<账号> / <密码>`（自己存本机配置，勿写进技能）。登录：navigate 到 `.../m=user&f=login` → evaluate 填 `#account`/`#password` → **点提交按钮**（`f.submit()` 会被同名 input 遮蔽报错，改 `querySelector('#submit').click()`）。
- **多数情况开发只选了解决方案下拉、没写文字**——那 `resolution` 就是"开发的意见"，按一句话规则判。有文字评论时以文字为准。

### ③ 对着 PRD 核 bydesign（防"假设计如此"）
- 打开该单正文，看提单时「定位/期望」里有没有**引用 PRD 条款**（如"违反 PRD x.x 某条规则"）。
- 若开发标 bydesign 但正文明确引了 PRD 且相冲突 → **归入"给用户确认"**，别直接关。
- 若无 PRD 冲突、就是个合理的产品取舍（如"看板只镜像 ERP 原始数据、不做校验") → 可直接关。

### ④ fixed 类跑「回归判据」（接口/DOM 打头，不开浏览器）
- 每个单正文末尾都有「回归判据」块（入口 + 断言 + 当时实测值）。**照它跑**：
  - 入口是接口/DOM → 一轮 `fetch`/query 判完，**不用开浏览器**（回归与探索相反：探索用 MCP，回归用接口）。
  - 入口标"需人工看图" → 才截图看（走 [[zentao-ticket]] 的**省图模式**：带入口横幅+红框、每单只回读自己那张、读完即弃）。
- **把新实测值追加进正文**（不是覆盖），攒可 diff 的时间序列。通过→关；不通过→列给用户。

### ⑤ 落库：关闭 / 重新打开
复用 zentao-ticket 的 `zentao_submit.py` 的 `load_config/get_token`（读配置自动登录、Token 401 自动重登、不接触明文密码）。**状态流转都是 POST，鉴权头是 `Token:` 不是 Bearer**：
- 关闭：`POST /api.php/v1/bugs/{id}/close`，body `{"comment": "回归确认：<依据>。—— <你的姓名> <日期>"}`
- 重开(激活)：`POST /api.php/v1/bugs/{id}/active`，body `{"openedBuild":["trunk"], "comment":"回归不通过/口径与PRD冲突，重开：<依据>"}`
- ⚠️ `api_post` 对空响应体会抛 `Expecting value` JSON 错，但**操作已生效**——别被骗，**回读 status 确认**即可。
- 小脚本模板（用完即删，放 scratchpad）：见本技能 `close.py` 思路——`GET /bugs/{id}` 回读 status/resolution 校验前后。

关单留言写清 resolution 依据（用户固化口径）：
- 回归通过、开发确实修好 → 关闭，留言"回归通过"
- 产品确认可接受 / bydesign 合理 → 关闭，留言"产品口径接受/设计如此合理"
- 外部原因（非本系统）→ 关闭，留言"外部原因(某系统)，本模块侧关闭、另行推动X团队"

### ⑥ 汇报 + 记账
- 给用户一张表：每单 → 开发解决方案 → 本轮动作(关闭/重开/待确认) → 依据。
- 更新对应**项目记忆**（如 [[<项目记忆名>]]）：记本轮谁关了、谁重开了、外部原因单转谁跟进。
- **Oracle 台账清洗（2026-09-16 固化）**：提单时会自动往 `质量流水线资产\_断言分层与漏检率\oracle台账.md` 追行；本轮回归里凡是最终判定为「**设计如此(合理)/产品确认不做/需求变更取消/重复**」关闭的单——它们不是真缺陷，**把台账对应行删掉 + 同步 `data\oracle-ledger.json`**，否则漏检率的分母被污染。fixed 关闭的行保留不动。删了哪几行在汇报表里带一句。

## 判定速查表

| 开发解决方案 | 是否与PRD冲突 | 动作 | 要问用户吗 |
|---|---|---|---|
| 设计如此 bydesign | 否（合理取舍） | **关闭** | 否（预授权） |
| 设计如此 bydesign | 是（正文引了PRD且相反） | 列出→确认→重开 | **是** |
| 已修复 fixed | — | 跑回归判据：过→关闭 / 不过→确认→重开 | 不过才问 |
| 外部原因 external | — | 列出→确认（多为关闭或转他团队） | **是** |
| 无法重现 notrepro | — | 列出→确认（复现给证据/或关） | **是** |
| 不予解决 willnotfix | — | 列出→确认 | **是** |
| 重复 duplicate | — | 列出→确认（核对重复单号） | **是** |

## 已知默认（够就直接用）
- 禅道 `http://<zentao-host>`；<系统A> product <PID> / project <PROJ>，开发<开发>(<dev_account>)、产品<产品经理>(<pm_account>)。
- python：`C:\Users\<you>\AppData\Local\Programs\Python\Python314\python.exe`，命令前 `PYTHONUTF8=1`。
- 关单/激活的具体端点、resolve 顺序坑位（resolve 是 POST 不是 PUT、close 前需先 active 才能改 resolution 等）详见 [[zentao-ticket]] 的「★ 回归判据」节，本技能不重复。

## 绝对不要
- ❌ 不要**自动重开或自动关闭"外部原因/willnotfix/notrepro/duplicate/与PRD冲突的bydesign"**——这些一律先列给用户。
- ❌ 不要凭 `resolution` 标签就信 bydesign——**对着 PRD 核**，正文引了相反条款的要拎出来。
- ❌ fixed 类不要跳过回归判据直接关——至少跑一次接口/DOM 断言。
- ❌ 读评论不要只读顶层 DOM（iframe 异步，读不到）——用页面内 `fetch` 原始 HTML。
