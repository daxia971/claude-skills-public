---
name: release-gate
description: 上线质量门禁 & 风险雷达 —— 从禅道拉一个产品/项目/执行的缺陷、用例、需求数据，① 按模块算风险分排红黄绿（风险雷达），② 按可配置门禁规则逐条判 pass/fail，给出「放行/有条件放行/卡住」结论，输出一张自包含 HTML「上线放行报告」，可选飞书推送。当用户说"质量门禁""风险识别""这个版本能不能上线/放行""上线放行报告""跑一下门禁""风险雷达""提测门禁"时触发。
---

# release-gate 上线质量门禁 & 风险雷达

回答一个问题：**「这个版本现在能不能放行？风险在哪几个模块？」**——用禅道数据自动判，不拍脑袋。
大脑是 Claude，数据全走 [zentao-cli] 技能（`zentao ... --format=json`），**不读凭证、不碰密码**。

产物：**两份同名放行报告**，都存 `<知识库>\质量流水线资产\<系统>\<迭代>\`（2026-09-16 起按系统两级：<系统A> / <系统C> / <系统D> / <系统B>；没有该文件夹先 mkdir，见资产根 `_目录规范与触发规则.md`）：
1. `放行报告-<项目名>.html`（自包含 HTML：结论徽章 + 指标卡 + 门禁清单 + 风险热力）——本地/存档看。
2. `放行报告-<项目名>.md`（同内容 Markdown：结论 + 关键指标表 + 门禁表 + 风险表 + 遗留缺陷）——**发群就发这个 md 文件**。

> 🔒 **发群铁律（用户 2026-08 固化，别再问、别发别的）**：向飞书群推放行报告**一律发 `.md` 文件**，**不要发截图/PNG、也不要发 HTML**。截图不可搜索、HTML 群里打不开；md 文件与「上线公告」等历史交付一致。

## 两件事

### ① 风险雷达（按模块打分排红黄绿）
对范围内每个**模块**（bug 的 `module` 字段）算风险分，维度与默认权重见 `config.json`：
- **遗留缺陷加权**：Σ(未关闭 bug × 严重度权重 P1=8/P2=4/P3=2/P4=1)
- **缺陷密度**：模块 bug 数 ÷ 该模块用例数（用例数为 0 时标注"无用例兜底"）
- **重开率**：bug 的 `activatedCount`（被重新激活次数）之和 / bug 数——高=不稳定
- **收敛趋势**：近 N 天（默认 3）新增 vs 关闭，新增≥关闭=发散扣分
- **临期**：距计划发布日（build/release 计划日）越近且仍有 active bug 越危险
> 字段以 `zentao bug help` / `zentao testcase help` 实际返回为准；某维度字段缺失就**跳过并在报告里注明**，不要编数。

### ② 质量门禁（逐条 pass/fail → 三档结论）
读 `config.json` 里对应 preset（`smoke` 提测 / `release` 上线）的阈值，逐条判：
- 任一 **red 门禁**不达标 → **⛔ 卡住（不予放行）**
- 只有 **yellow 门禁**不达标 → **⚠️ 有条件放行**（列出需带风险上线的项）
- 全达标 → **✅ 放行**

默认门禁项（可在 config 改）：

| preset | 门禁项 | 默认 | 级别 |
|---|---|---|---|
| release 上线 | P1/P2 遗留缺陷数 | = 0 | red |
| release | 缺陷关闭率 | ≥ 95% | red |
| release | 用例执行率 | = 100% | yellow |
| release | 用例通过率 | ≥ 98% | red |
| release | 冒烟用例全过 | 是 | red |
| release | 缺陷收敛（近3天关闭≥新增） | 是 | yellow |
| smoke 提测 | 阻塞级(P1)缺陷 | = 0 | red |
| smoke | 冒烟用例全过 | 是 | red |
| smoke | 需求用例覆盖率 | ≥ 90% | yellow |
| smoke | 有可用构建(build) | 是 | yellow |

## 工作流

1. **定范围**：问清是哪个**产品/项目/执行**。不知道 ID 先列：
   `zentao product --pick=id,name` / `zentao project --filter='status:doing' --pick=id,name` /
   `zentao execution --project=<id> --pick=id,name,status`。
2. **选 preset**：提测前把关→`smoke`；上线前把关→`release`（用户没说默认 `release`）。
3. **拉数据**（都加 `--format=json --all`）：
   ```bash
   zentao bug --product=<id> --format=json --all          # 全量 bug（含 status/severity/pri/module/openedDate/resolvedDate/closedDate/activatedCount/assignedTo）
   zentao testcase --product=<id> --format=json --all     # 用例（含 status/lastRunResult/stage/story）
   zentao story --product=<id> --format=json --all        # 需求（算覆盖率）
   zentao testtask --product=<id> --format=json           # 测试单（有冒烟单/执行结果就优先用）
   zentao build --project=<id> --format=json              # 构建（提测门禁看有无可用 build）
   ```
   数据量大时用 subagent 只读拉取+初筛返回精简 JSON，避免刷屏。
   - ⚠️ **`zentao bug` 默认隐藏 closed 单**（会把关闭率算高得离谱、漏统计）→ **必须加 `--browseType=all`** 才拉到全量(active+resolved+closed)；且 `--all` 已知坏，用 `--recPerPage=500`。实测：默认列表会漏掉全部 closed 单，加 browseType=all 才是全量。
   - **项目级范围**：`zentao bug` 没有 `--project`，用 `--product=<id> --browseType=all` 拉全量后按每条的 `project` 字段过滤到目标项目；聚焦单个功能时再按 title 关键词过滤。
   - ⚠️ **用例可能不在禅道**（2026-08-27 起用户固化：用例默认存 Obsidian、不入禅道）。禅道 `testcase` 查不到或极少时，**去 `<资产根>\<系统>\<迭代>\测试用例\<迭代>-测试用例.md` 读用例**（`<资产根>`=`<知识库>\质量流水线资产\`）：用例/冒烟(标🔴)总数、覆盖点从该 md 统计；**执行/通过结果 md 里没有就如实标"无数据·跳过"**，不要编。报告里注明"用例口径来自 Obsidian 用例库、执行留痕未在禅道"。
4. **算分 + 判门禁**：按上面维度和 config 阈值算，用 Claude 自己算（无需第三方 key）。
   - 冒烟用例识别：优先按测试单里标"冒烟/smoke"的单；没有就看 Obsidian 用例库里标🔴冒烟的用例；再没有按用例 `pri<=2` 或标题/类型含"冒烟"近似，并注明口径。
   - 收敛趋势：按 openedDate 落在近 N 天的为"新增"，closedDate 落在近 N 天为"关闭"。
5. **出报告（两份·都用 Write 工具**，别用 node，会被 DLP 加密，见 [[node-file-encryption]]）：
   - HTML：把 `template.html` 复制一份、替换顶部 `var DATA = {...}`，输出 `…\<项目名>\放行报告-<项目名>.html`（没有该文件夹先 mkdir）。
   - **MD：同时写 `…\<项目名>\放行报告-<项目名>.md`**（结论 + 关键指标表 + 门禁表 + 风险表 + 遗留缺陷，同 DATA 内容）。**发群用它**。
6. **交付**：给本地路径；发飞书群时——
   - **只发 `.md` 文件，不发截图/HTML**（用户 2026-08 固化，见开头铁律）：
     `cd "…\<项目名>" && lark-cli im +messages-send --as user --chat-id <chat_id> --file "放行报告-<项目名>.md"`
   - ⚠️ **`--file`/`--image` 只收 cwd-相对路径**（绝对路径和 `..` 被拒）→ 先 `cd` 到报告目录再传相对文件名；**中文文件名作 CLI 参数 OK**（UTF-8，实测正常）。
   - **@ 相关人**：file 消息不支持 @，需先单独发一条**文字**（`--msg-type text --content "$(cat 内容.json)"`，内容 JSON 里用 `<at user_id="ou_xxx">名</at>`；@多人就并列多个 `<at>`）。open_id 用 `lark-cli im +chat-members-list --chat-id <id> --as user` 拉、按 name 精确取（**别肉眼数**，写文件用 Read 工具核，防中文乱码错配）。中文正文经 `$(cat 文件)` 传参不乱码；直接把中文写进命令行会 GBK 乱码。
   - ⚠️ **send 的 stdout 有 `uploading image:` 等前缀行会让 JSON 解析报错，但消息其实已发成功**——别因解析错重发（会重复发！要核对就用 `+chat-messages-list` 看 `deleted` 字段，多发了用 `+message-recall` 撤）。
   - 发群/@ 他人属**对外操作**，先把内容给用户过目、等"发"再落地（见 CLAUDE.md 铁律）。

## DATA 数据结构（替换 template.html 顶部）
```js
var DATA = {
  scope: "产品：XX系统 / 迭代 v1.2",
  preset: "上线门禁",
  asof: "2026-08-08",
  verdict: "red",                 // green|yellow|red
  verdictText: "⛔ 暂不放行",
  summary: "P2 遗留 3 个、缺陷收敛发散，建议修复后复评。",
  metrics: { bugsTotal:120, bugsOpen:14, openP1:0, openP2:3, closeRate:0.883,
             caseExec:0.96, casePass:0.972, smokePass:true, convNew:9, convClosed:6 },
  gates: [ {name:"P1/P2 遗留缺陷", actual:"3", threshold:"= 0", pass:false, level:"red"},
           {name:"缺陷关闭率", actual:"88.3%", threshold:"≥ 95%", pass:false, level:"red"} ],
  risks: [ {module:"支付", score:34, level:"red", open:6, p1p2:2, density:0.21, reopen:0.4,
            reasons:["P2 遗留 2 个","近3天新增>关闭","重开率偏高"]} ]
};
```

## 关键坐标
- 模板：本技能目录 `template.html`；默认阈值/权重：本技能目录 `config.json`（用户可按组里标准改）。
- 输出目录（2026-09-16 起两级）：`<知识库>\质量流水线资产\<系统>\<迭代>\`（放行报告与该迭代的复盘/测试点清单/回溯卡放一起）。历史报告已从旧 `F:\test\放行报告\` 迁入各项目文件夹；`F:\test\放行报告\_data\` 仅留作拉禅道数据的工作区(analyze.py/build_report.py/*.json)，非交付物。
- 数据来源：[zentao-cli]（只读）。建带图/指派的 bug 才走 zentao-ticket，本技能**只读不写**禅道。

## 防幻觉与边界
- 所有判定**基于禅道现有数据**；字段缺失/口径不清就在报告里注明，不臆造分数。
- 冒烟/覆盖率等口径依赖禅道用法，报告里写清"按什么口径算的"。
- 结论是**辅助放行参考**，不替代人工评审；报告底部注明。
- 只读禅道；任何写操作（提单/改状态/发给他人）需另行确认。
