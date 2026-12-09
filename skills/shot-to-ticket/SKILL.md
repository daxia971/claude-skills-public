---
name: shot-to-ticket
description: 截图一句话提禅道 Bug。当用户把问题截图丢进 `C:\Users\<you>\Desktop\需求库\<产品线>\user-shots\`（或说"截图发你了/拖给你了/图在user-shots"）并配一句话（如"提单""提个bug""报个问题""这个提一下""帮我报到禅道"），希望"看图直接提、不用复现"时触发。我从落盘文件夹取最新截图→看图自己描述→查重→直接提到禅道并内联截图→回报单号。不做复现（复现步骤据图+经验推断并标注）。
---

# shot-to-ticket 截图一句话提单

用户发现问题、丢张截图 + 一句话，我看图直接提禅道 Bug。**图源两条路，优先级如下（2026-10-30 更新）：**
1. **用户直接粘贴到对话里的图（首选，可一次多张）**：贴图以 base64 存在当前会话 jsonl 里，能提取成文件——跑 `F:\AI\projects\pmo-ticket\extract-pasted-images.js [outDir] [最后N张|all]`（自动取 `C:\Users\<you>\.claude\projects\F--test\` 下最新 jsonl=当前会话）。**早期"对话里的图拿不到、别试会话目录"的说法已作废（2026-10-30 实测可提取）。**
2. **落盘到 `C:\Users\<you>\Desktop\需求库\<产品线>\user-shots\` 的图**（2026-09-16 起该桌面路径是 junction，实体在 `F:\test\需求库\<产品线>\user-shots\`，等价）。用户说"图在 user-shots / 拖进文件夹了"时走这条。
> 详见 [[shot-paste-clipboard-ticket]]。注意：本技能提**禅道**；<产品线>系列（PMO）贴图提单走 [[pmo-ticket]]。

## ⛔ 本技能 vs zentao-ticket 分工（2026-09-19 用户亲口固化，最高优先）

> 判断依据就一条：**图是谁标的。**

- **用户给的、已标红的图 → 走本技能（shot-to-ticket）**：用户自己截图、已用红框/红圈/红字标出问题点，丢进 user-shots 让我提单。我**看图直接提、上传用户那张原图**，**绝不重新标注、绝不再驱动浏览器加蓝横幅/红框**——用户的红框就是标注，我再画一遍是画蛇添足、还耽误用户 token。正文照 §2 框架写"实际/期望"，图用原图。
- **我自己测出来的 bug → 走 zentao-ticket**：探索性测试/回归里我自己发现的问题，图是我截的裸图 → 必须由我用 Playwright 注入「蓝色入口横幅+红框+现状/期望标签」再提（那是 zentao-ticket 的铁律）。
- 别搞反：用户已标的图我别重标；我自己发现的别只丢裸图。拿不准"这图谁标的"就问一句。

## 铁律
- **图源两条（见开头）**：用户贴到对话的图 → 用 `extract-pasted-images.js` 从当前会话 jsonl 提取（首选）；落盘的图 → 从 `user-shots\` 取。两者都拿不到再请用户重贴/落盘。（旧版"对话里的图拿不到、别试会话目录"已作废。）
- **不复现**（用户已明确不用复现）。复现步骤据截图内容 + 系统常识推断，正文标注"据截图推断"。
- **每张单必带「回归判据」块**（见 [[zentao-bug-regression-criteria]]），并判明回归方式：界面/文案/交互类→标"需UI复现"；接口/数据/落库类→标"接口/DB即可判(CLI回归)"。
- **对外写操作**：默认直接提（用户已授权这套一句话流程）；但**查重命中疑似重复时先问用户**再决定提不提。提完必回报单号 + 一句话核对。
- **提完自动标断言层（2026-09-16 固化）**：回报单号的同时往质量流水线资产 `_断言分层与漏检率\oracle台账.md` 追一行 + 同步 json（规则同 zentao-ticket）；拿不准当时层就问，不许编。
- **脱敏**：单号/内网地址/手机号/apikey 不写进可见正文；截图按用户意愿原样上传（如用户要求打码再让其重传）。

## 默认落库参数（换成你自己的产品/项目）
- 禅道 `http://<zentao-host>`，产品 **<PID>**、项目 **<PROJ>**、指派开发 **<dev_account>**、提单人 **<your_account>**。
- 用户一句话里若点了别的模块/产品/指派人，以用户为准；拿不准就先问一句再提。

## 流程

### 1. 取图
```bash
ls -t "C:/Users/<you>/Desktop/需求库/<产品线>/user-shots"/*.png "C:/Users/<you>/Desktop/需求库/<产品线>/user-shots"/*.jpg 2>/dev/null | head -5
```
- 默认取**最新 1 张**；用户说"最近两张/三张"就取最新 N 张；用户报了文件名就用指定的。
- 用 Read 工具**看图**（真看，不臆造）。文件夹空 → 停下告诉用户"user-shots 里没图，先拖一张进去"，别去对话里找。

### 2. 看图 + 一句话 → 补全规范正文
基于截图所见 + 用户那句话，Claude 自己描述问题，套 [[zentao-bug-framework]] 固定框架：
```
<b>环境</b>：http://<地址>　<模块>　<版本>　<账号>
<b>复现步骤</b>：据截图推断 1./2./3.（标注"据截图推断"）
<b>实际结果</b>：截图里看到的现象 + 可读到的报错文案/数字（原样引用，别脑补）
<b>期望结果</b>：对照需求/常识应有的表现
<b>定位</b>：根因线索（哪个接口/字段/触发时机/前端后端），给不出就写"待开发确认"
<b>【回归判据】</b>：入口(接口GET/POST 或 DOM 或 必须UI) · 判定(修好应得到什么) · 当时实测(截图里的错误现象) · 通过→POST /bugs/{id}/close；不通过→POST /active(openedBuild=["trunk"])+追加实测
—— 提单人：<你的姓名>（<日期>）
```
- **严重度自判**：功能不可用/数据错/安全=高或中；文案/样式/边角=低或轻微。拿不准偏低。
- 只写图和常识支持的内容；截图看不清的字段不硬编。

### 3. 查重（提前查，别重复提）
```bash
cd "F:/test" && npx zentao-cli bug list --product <PID> --limit 200 2>&1 | grep -iE "<问题关键词1>|<关键词2>"
```
- 命中疑似重复 → **停下报 dup 单号问用户**"这个像是 #xxx，还提吗？"，用户点头再提或改成追评。
- 无重复 → 继续提。

### 4. 提单（复用 zentao-ticket 的脚本，别用 zentao-cli 建单）
```bash
PY="C:/Users/<you>/AppData/Local/Programs/Python/Python314/python.exe"
SK="C:/Users/<you>/.claude/skills/zentao-ticket"; cd "$SK"
# ① 上传截图（就是 user-shots 里那张）
FID=$(PYTHONUTF8=1 "$PY" scripts/zentao_submit.py --upload-image --image-path "C:/Users/<you>/Desktop/需求库/<产品线>/user-shots/<那张>.png" 2>&1 | grep -o 'FILE_ID:[0-9]*' | cut -d: -f2)
# ② 建单（必须同时给 --project-id 和 --product-id，指派 --assigned-to）
BID=$(PYTHONUTF8=1 "$PY" scripts/zentao_submit.py --submit --project-id <PROJ> --product-id <PID> \
  --title "【<系统A>】<标题>" --steps-file "<正文.html>" --severity <1-4> --pri <1-4> --assigned-to <dev_account> 2>&1 | grep -o 'BUG_ID:[0-9]*' | cut -d: -f2)
# ③ 把 <img> 追加进正文再 --update（PUT 保留内联；回读 IMG_IN_STEPS:True 即成功）
```
- 正文 HTML 写到临时文件（如 `F:/test/bug-shots/shot_<time>.html`）。图片 URL 只能 `/index.php?m=file&f=read&fileID={ID}`（HTML 里 `&amp;`）。
- 登录别卡：凭证已存、脚本自动登录，别问密码、别开浏览器登录。

### 5. 回报
"已提 #<单号>：<标题>（产品<PID>/指派<开发>，附你那张截图）。回归判据：<一句话入口+判定>。" 命中重复的报 dup 单号。

## 常见坑（实测固化）
- **图不在 user-shots** → 一切免谈，先让用户把图拖进这个文件夹（拖到资源管理器里，不是对话窗口）。
- zentao-cli **只用来读/查重**，建单/指派/贴图一律用 `zentao_submit.py`。
- 状态流转 close/active/resolve 都是 **POST**；activate 要带 `openedBuild=["trunk"]`（用 zentao-cli `bug activate <id> --params '{"openedBuild":["trunk"],...}'`）。
- 一次多张图（一个问题多个角度）：全上传、正文里分别内联标"证据图1/2"。
