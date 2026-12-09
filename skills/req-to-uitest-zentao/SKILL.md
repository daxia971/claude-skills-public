---
name: req-to-uitest-zentao
description: 需求→测试用例→双层测试(先UI用Playwright MCP实时驱动浏览器并抓包,再反推接口清单跑apitest-bridge,无需接口文档无需额外key)→接口自动化落库成可复用资产→缺陷汇合查重→用户确认后批量提禅道→飞书推送。触发词：把需求做成接口+UI测试并提单、需求转双层测试提禅道、跑UI测试并提单、跑一下XX的接口回归。
---

# req-to-uitest-zentao —— 需求→双层测试(接口+UI)→提禅道

代码在 `F:\AI\projects\req-to-uitest-zentao\`（`render_defects.py`、`README.md`、`sample_defects.json`）。
UI 层由 **Claude 通过 Playwright MCP 实时驱动浏览器**执行，**不需要额外 LLM key、不需要录制**。

## 前置检查
- Playwright MCP 是否可用：工具列表里应有 `mcp__playwright__*`（浏览器导航/点击/输入/快照/截图等）。
  - 若没有：说明 bridge 未重启。已在 `.claude.json` 注册（`claude mcp add -s user playwright -- npx @playwright/mcp@latest`），**请用户重启 bridge 后再跑 UI 层**；此时可先只跑接口层，或先生成用例。
- 浏览器内核：复用 `C:\Users\<you>\AppData\Local\ms-playwright\` 已有 Chromium，不重复下载。

## 执行流程（严格按序）

### ① 收需求 + 确定输入
读需求（PRD/md/文本）。问清/确认输入：**前端URL**（必需）、**接口文档**（可选）。
- 有 URL → 跑 UI 层；**没有接口文档也照跑接口层**，走 ④b「UI抓包反推」拿接口清单。
- 确定本次需求的**落库标识**（如 `story<id>`），后面所有接口自动化资产都存在
  `F:\AI\projects\req-to-uitest-zentao\projects\<标识>\`。

**⚠️ 固定执行顺序：UI 层在前、接口层在后。** 因为接口清单要靠 UI 跑的时候抓包反推出来，
顺序反了就没有接口可测。（用户 2026-09-17 确认的流程）

### ② 生成用例（复用 req-to-testcase-zentao）
需求 → 全套用例（正常/边界/异常/场景），**每条 UI 用例要带 Given-When-Then**（驱动浏览器要用）。生成核对 HTML 给用户看；确认后可提禅道用例库（可选）。

### ③ UI 层（Claude + Playwright MCP，逐条执行）
**UI 层只负责「这次把功能跑通验一遍」+「抓包」，不产出 UI 自动化代码。**
（用户 2026-09-17 明确决定：不做 UI 自动化脚本沉淀，页面易变、维护成本高，
回归统一靠接口自动化 + 禅道回归判据。）

对每条 UI 用例：
1. `mcp__playwright__browser_navigate` 打开前端 URL；
2. 按用例的 Given-When-Then，用 `browser_snapshot` 读页面可访问性结构（**优先用结构定位，不靠视觉猜坐标**），用 `browser_click` / `browser_type` / `browser_select` 等执行步骤；
3. 到 Then 断言点：再取一次 snapshot，判断预期是否达成 → 记 `pass` / `fail` / `blocked`；
4. **失败或异常时** `browser_take_screenshot` 存证，**输出目录指定到 F 盘**（如 `F:\AI\projects\req-to-uitest-zentao\out\shots\`），不落 C 盘；
5. 记录到 `ui_results.json`（结构见 README）。
- 稳定性提醒：LLM 驱动偶有找不到元素/误判 —— 找不到元素先重取 snapshot 再试；连续失败标 `blocked` 并记原因，不硬猜。
- token 提醒：UI 用例多时按步耗 token，**跑前告诉用户预计条数**；用例很多时建议先挑主流程/冒烟集。

### ④ 反推接口清单（没有接口文档时必走）
UI 跑完**别急着关浏览器**，趁会话还在把真实请求抓下来：

1. `mcp__playwright__browser_network_requests` 取本次 UI 操作触发的全部请求，存成
   `projects/<标识>/captured.json`（原始数组即可）；
2. 反推成 Postman 集合当接口文档用：
```bash
cd /f/AI/projects/req-to-uitest-zentao && PYTHONUTF8=1 py capture_to_postman.py projects/<标识>/captured.json projects/<标识>/api.postman.json --base-url=<后端base>
```
   脚本会：过滤静态资源、按 method+path 去重、把 `/api/order/123` 这类数字/uuid 段
   变成 `{id}` 路径参数、保留 query 与 JSON 请求体当 example。

**必须对用户讲清的两条损耗**（别让人以为这等于完整接口文档）：
- **只覆盖 UI 操作路径上真实触发的接口**，没点到的功能分支、后台任务接口一律抓不到；
  想覆盖更全，就在 UI 层多走几条业务路径再抓。
- 反推的参数**没有 JSON Schema**，所以 apitest-bridge 生成不出「路径参数类型错」这类异常用例，
  异常覆盖比真 Swagger 弱一档。

### ④b 鉴权
抓包时的登录态不会自动带进 apitest-bridge。按被测系统的鉴权方式配 `auth`
（`bearer` / `cookie` / `login`）——四套系统鉴权约定各不相同，不确定就先抓一条请求头看 token 放在哪，
别猜。

### ⑤ 接口层（apitest-bridge，跑测试 + 落库成可复用资产）
在 `projects/<标识>/` 下建 `config.yaml`（`doc.type: postman`、`doc.path` 指向上一步的
`api.postman.json`、填好 `base_url` 与 `auth`、`run.case_kinds: ["normal","boundary","invalid"]`）：
```bash
cd /f/AI/projects/apitest-bridge && PYTHONUTF8=1 py -m apitest_bridge run F:\AI\projects\req-to-uitest-zentao\projects\<标识>\config.yaml
```
**这一步的产物就是固化下来的接口自动化资产**，`projects/<标识>/` 里应留下：
`captured.json`（原始抓包）、`api.postman.json`（接口清单）、`config.yaml`（可重复执行的入口）、
`reports/`（本次报告）。以后回归**只要重跑上面这条命令**，不需要再开浏览器、不耗 Claude token。

收集失败项 → 转成统一缺陷条目（`layer: "api"`）。

### ⑤b 回归模式（后续迭代复用）
用户说「跑一下 <标识> 的接口回归」时：直接用已存的 config.yaml 重跑上面那条命令，
**跳过 ①②③④**。定位是「改了A模块有没有碰坏B模块」的横向兜底，
与禅道那套按单验证的回归判据（走 `zentao-regression` 技能）互不替代、各跑各的。
接口有增减时，重跑一次 UI + ④ 刷新 `api.postman.json` 即可。

### ⑤c 汇合成统一缺陷表
接口失败项 + UI 失败项(status=fail/blocked) → 合并成 `defects.json`（`layer` 标 api/ui；填 module/title/severity/steps/expected/actual/screenshot/from_case）。

### ⑤+⑥ 并行研判（接口层加速版，可选）
接口失败项多时，**不要串行一条条判**。用户说"用 workflow 并行跑"时，用 Workflow 工具跑
`F:\AI\projects\req-to-uitest-zentao\workflows\parallel_triage.js`：
- 输入 `args` = 失败 case 列表 + 可选 `zentao_product_id`（结构见 `sample_failed_cases.json`）；
- 它先**共享拉一次禅道历史(只读)**，再**每个失败 case 一个 subagent 并行**判定
  {真伪 + 前端/后端 + 严重度 + 查重 dup_of + 建议指派}，汇合直接产出 `defects.json`；
- **纯研判、只读、不提单**；非 bug/用例错/环境问题会被自动剔除并计数。
- 启动多 agent 编排会开数十 agent、耗较多 token（走订阅无现金成本，但有并发上限约 10–16、自动分批），**须用户明确同意"并行跑"才启动**。
- UI 层暂不并行（Playwright MCP 单会话，保持串行）。
若用户没要求并行，就按 ⑥ 用 zentao-bug-dedup 常规查重、串行研判即可。

### ⑥ 查重（复用 zentao-bug-dedup）
对每条缺陷在目标禅道产品里查重，命中的把 `dup_of` 填成历史单号（默认不提重复单）。
（走并行研判时，查重已在 ⑤+⑥ 阶段内共享历史完成，不必重复。）

### ⑦ 生成核对页 + 用户确认
```bash
py F:\AI\projects\req-to-uitest-zentao\render_defects.py <defects.json> <out目录>
```
生成 `缺陷核对.html` + `禅道缺陷导入.csv`。发用户核对（p2p 可用 `lark-cli im +messages-send --as bot --chat-id <chat_id> --file`）。**等用户明确说"确认/提单"再进入 ⑧。**

### ⑧ 批量提单（写操作！）
- 先确认目标产品/模块（用 zentao-cli 列出让用户选，不猜）。
- **创建前再报数量**："即将向【产品X/模块Y】提交 N 条新 Bug（疑似重复的 M 条不提），确认执行？" 等用户再次同意。
- 用 zentao-ticket / zentao-cli 逐条创建，Bug 标题带层级（[接口]/[UI]），UI 缺陷附截图。
- 回报成功/失败数量与单号。

### ⑨ 推送汇总（lark-im）
把结果推到当前对话：接口测 X 条失 a / UI 测 Y 条失 b / 去重后提 c 个 + 禅道链接。

## 关键约束
- ① 到 ⑦ 只读/本地生成/测试执行，可放心跑；**⑧ 是写操作，必须双确认**（核对确认 + 提单前数量确认）。
- **顺序不能反：UI 层(③) 必须在接口层(⑤) 之前**，接口清单靠 ④ 从 UI 抓包反推。
- UI 截图/trace 输出**一律指向 F 盘**，不落 C 盘。
- **不产出 UI 自动化脚本**；需要沉淀的只有接口自动化（`projects/<标识>/`）。
- 反推的接口集不是完整接口文档，**每次都要向用户声明覆盖范围**（只含 UI 走到的接口 + 无 schema 导致异常用例弱一档）。
- 不确定产品/模块时先用 zentao-cli 列出让用户选。
- 没给前端 URL 就只能出用例，两层都跑不了。
