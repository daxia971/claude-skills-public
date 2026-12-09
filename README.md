# claude-skills: 多智能体编排 + 测试提效 + 一人公司流水线技能包

十四个 [Claude Code](https://claude.com/claude-code) 技能（Skills），分三组：

- **多智能体编排（6 个）**：把「多智能体协作/互相批判/互相反驳」这套流程做成可复用的骨架。前两个偏研究/循证场景，后四个是更通用的编排范式（陪审团、穷举挖掘、对抗验证、锦标赛选优）。
- **测试提效（5 个）**：需求 → 用例 → 可执行代码的一条链，加上一套 bug 回归方法论和一个多模型辩论收敛。出自一线测试工程师的日常，不含任何特定公司的流程假设。
- **一人公司内容流水线（3 个）**：把"视频→电子书→公众号草稿""技能库→系列文章""读书划线→行动清单"做成一句话触发的流水线。

灵感来自 Google DeepMind 的 *AI Co-scientist*（Generation / Reflection / Ranking / Evolution 多 agent 分工）与 Stanford Virtual Lab（Zou lab，PI + 专科 agent + **独立的** Scientific Critic）。共同结论是：**生成便宜，验证昂贵**——所以这些技能的重心都在验证与自我约束，而不在"多产出几条"。

| 技能 | 输入 | 输出 | 适用场景 |
|---|---|---|---|
| **hypothesis-arena** | 一个研究领域/话题 | 排过序的、**带证伪条件**的研究假设清单 + 被淘汰假设的死因 | 科研选题、立项、方向筛选 |
| **evidence-brief** | 一个真实的高风险决策场景 | 证据卡驱动的**循证对照整理** + 能直接带走的**问专业人士清单**（刻意不给结论式建议） | 医疗/法律/重大技术选型的循证准备 |
| **jury-scan** | 一份需求文档 / 一批工单 | 多立场独立找问题 → 交叉验证投票 → 裁决排序报告 | 需求评审、上线前扫测、bug 单质量复核 |
| **dig-until-dry** | 一个模块/功能 | 穷举挖掘的问题清单（loop-until-dry，连续两轮无新发现才停） | 想尽可能彻底、又不确定问题总数的排查 |
| **adversarial-verify** | 一批关键结论 | 每条结论「站得住/未站住」+ 反驳者意见（含少数派） | 技术选型判断、循证结论、根因分析的确信度检验 |
| **tournament-pick** | 一个问题 + 几个角度 | 多角度独立出方案 → 裁判打分 → 综合冠军+借鉴亚军的终版 | 测试策略、文案风格、方案选型这类解法空间宽的问题 |

## 测试提效

前三个是一条链：**需求 → 可评审的用例表 → 可执行代码**。用例表那一环刻意不直接出代码——评审能看懂的是表，不是 pytest 文件。

| 技能 | 输入 | 输出 | 适用场景 |
|---|---|---|---|
| **testcase-gen** | PRD / 用户故事 / 接口契约 | 10 列标准用例表（含覆盖率矩阵 + 设计技术 checklist + **未覆盖项说明**） | 需求评审前出用例、交付 TCMS/多维表 |
| **pytest-gen** | 一个 Python 模块 | `tests/test_<module>.py`，含 fixture、parametrize、异常断言、非法状态迁移 | 给已有代码补单测 |
| **ui-test-gen** | 一个 URL | pytest-playwright 用例（语义定位器 + 显式等待 + 断言） | 把手工步骤变成 E2E |
| **regression-criteria** | 一张待提的 bug 单 / 一批待回归的单 | 单子正文里的「回归判据」块 + 回归后的关/开判定 | 提单、回归验证 |
| **multi-llm-debate** | 一个有争议的问题 | 多家模型多轮互驳 → Claude 收敛 → 辩论过程 HTML | 方案定夺、想听听不同模型怎么吵 |

这组的设计取向和上面一组一致——**约束比产出重要**：

- `testcase-gen` 强制填「关联需求」列和「风险与未覆盖项」，没写追溯关系的用例表等于没法评审；未用的设计技术必须写明原因，堵掉"挑简单的做"。
- `testcase-gen` 禁止编造需求：源文档没写明的一律标 `⚠️ 需澄清`，不许自行脑补成用例。
- `pytest-gen` 明令**不许改被测源码**——让测试去迁就实现是最常见的自欺。
- `ui-test-gen` 把 codegen 的原始产物当半成品，必须重构掉 XPath 和 `time.sleep` 才算交付。
- `multi-llm-debate` 先判有没有"大分歧"，没有就直接跳过辩论——凑满 3 轮只是烧钱，不产生新信息；且每轮都检查余额，不足立刻停。

### regression-criteria 想说的那件事

提单的那一刻，你手里正好有回归时要用的全部东西——怎么复现、凭什么判定、当时实测多少。不写下来，事后回归就得重读整篇正文再翻译成检查动作。所以它强制在单子正文末尾附一块：

```
回归判据
入口：<接口 URL / DOM 选择器 / 或「截图人工看」+ 复现路径>
断言：<字段> <关系> <期望值>
实测：<日期> <实际值> → 不通过
```

三条硬要求，每条背后都有代价：

1. **「入口」按三档写**（接口 / DOM / 人工看图）——它决定回归时用什么工具。**回归和探索是反的**：探索用浏览器打头，因为不知道要找什么；回归已经知道断言，**接口打头**，一轮 fetch 判完。分不清这点，每次回归都在开浏览器点点点。
2. **「实测」必须落具体数字**，不能只写"不通过"。因为**断言本身可能是错的，原始值不会错**。曾有一张单把断言写死"X 恒为 60"，后来采到 X=75——正因为记的是数字，这个 75 直接推翻了原断言，并指向更关键的线索。
3. **脚本必须自包含**。依赖本地临时文件的复现脚本，换会话换人就跑不起来，那张单等于没有回归手段。

另外它把「什么能直接关、什么必须先问人」固化成了一张表：**只有 `bydesign 且不冲突 PRD` 和 `fixed 且回归通过` 两类可以直接关**，`external / willnotfix / notrepro / duplicate / 与 PRD 冲突的 bydesign` 一律先列清单给人拍板——既不自动关，也不自动重开。关单是不可逆动作。

本技能不绑定具体工单系统（ZenTao / Jira / TAPD 均可），需自行替换的只有"拉单查询"和"关闭/重开端点"两处。

> `multi-llm-debate` 需自备一个多模型调用小工具（任意 OpenAI 兼容模型均可），SKILL.md 的「依赖」一节写明了它需要的两个脚本接口。

## 一人公司内容流水线

| 技能 | 输入 | 输出 | 适用场景 |
|---|---|---|---|
| **solo-video-studio** | 一个视频链接（YouTube/B站/X/抖音）或本地视频 | 中文精华 md + EPUB 电子书 + 公众号草稿 | 把看到的好视频一条龙变成自己的内容资产 |
| **skills-to-content** | 你自己的技能库 + 选题队列 | 公众号叙事长文，发完自动记账成系列 | 把攒下的自动化实践变成第一手内容输出 |
| **weread-action-list** | 一本微信读书里划过线的书 | 3-5 条贴身可验证的行动项（写入本地知识库，14 天后强制回顾） | 把"读过"变成"用过" |

这组技能是**编排器**，依赖几个底层能力（视频转写、浏览器自动化发布、微信读书 API），各 SKILL.md 的「依赖」一节写明了自备/替代方案；输出路径均为 `<占位符>`，装好后改成自己的实际目录即可。对外发布铁律内置：**公众号只走到存草稿，发表键由用户点**。

## 安装

```bash
git clone https://github.com/daxia971/claude-skills-public.git
cp -r claude-skills-public/skills/<技能名> ~/.claude/skills/
```

Windows PowerShell：

```powershell
Copy-Item -Recurse claude-skills-public\skills\<技能名> "$env:USERPROFILE\.claude\skills\"
```

装好后直接用自然语言触发即可（见各技能 SKILL.md 的"使用示例"一节），也可以显式 `/<技能名>`。

四个编排类技能（jury-scan / dig-until-dry / adversarial-verify / tournament-pick）都依赖 Claude Code 的 **Workflow 工具**做多 agent 编排——调用这些技能本身就是你对"启动多智能体编排"的明确同意，不需要额外说"用 workflow 跑"。

## 这些技能真正解决的问题

它们不是"prompt 模板"，而是几条**在实跑中付出代价才总结出来的约束**：

**1. 先扫空白，再提假设。**（hypothesis-arena）不做地基直接让模型"想创新点"，产出的是漂亮但早有人做过的东西，所以强制每条假设引用一条扫到的空白 id。

**2. 证伪条件必填，且可证伪性要按"可执行性"打折。**（hypothesis-arena）没有证伪条件的不是假设，是愿望；一个漂亮的证伪条件如果依赖拿不到的样本/数据，它的可证伪性是**虚的**。

**3. 证据卡的 `caveat` 字段是防幻觉的真正机关。**（evidence-brief）强迫检索 agent 写"这条证据用在本例上的限制"，会让它自己识破大量"看起来适用其实不适用"的引用。

**4. 给「查不到」一个正当出口。**（hypothesis-arena / evidence-brief）明确允许写"未查到确切来源"，不给出口，模型就会编 PMID、编试验名、编样本量。

**5. 陪审员/反驳者必须独立、互相看不见。**（jury-scan / adversarial-verify）几个 agent 一起讨论会互相说服、收敛到一个"看似达成共识"但没人真的较真检查的答案。

**6. 反驳者默认"不确定就判反驳成功"，不是"没人反对就放行"。**（adversarial-verify）这样存活下来的结论才是真扛住了拷问。

**7. 停止条件要按"连续两轮无新发现"，不按数量。**（dig-until-dry）"挖够 10 个就停"会漏掉第 11 个，未知规模的问题排查天然需要 loop-until-dry。

**8. 锦标赛的终版不是直接抄冠军。**（tournament-pick）冠军方案不代表每个细节都最优，终版要写清"哪个点子借鉴自哪个版本、为什么"。

**9. 每个 subagent 必须有硬上限。** 不设"最多 N 次检索 / M 分钟交卷"，agent 会自己无限深挖不交卷。

**10. 长文档必须分段写，交给主循环而不是 subagent。** 见下方踩坑。

## 踩过的坑（这部分可能比技能本身更有用）

- **subagent 一次性 `Write` 长 markdown 会被 API 掐断。** 同一个 agent 连续多次死在"正要写长文件"的瞬间（`Connection closed mid-response`），而同批次写短文件的 agent 一次就过。**光在 prompt 里写"要分段"不可靠**——模型未必照做。结论：让 subagent 只产出结构化数据（schema 输出），落盘交给主循环，用 `Write` 骨架 + 留标记 + `Edit` 逐段替换。
- **后台 workflow 会随会话中断而死**，且 `resumeFromRunId` 只在同一会话有效。产出要尽早落盘。
- **结果丢了能救**：workflow 的 `journal.jsonl` 里每个 `type:result` 行存着该 agent 的完整返回值。⚠️ 在 Windows 上读它要用 `[System.IO.File]::ReadAllLines()`，`Get-Content` 会因编码问题静默解析失败。
- **workflow 脚本里不能用 `Math.random()` / `Date.now()` / 无参 `new Date()`**（会破坏 resume）。需要两两配对就用确定性的循环赛（circle method）；需要角度轮换就用轮次序号取模，不要用随机数。
- **subagent 默认拿不到联网工具**，得让它自己第一步调 `ToolSearch`，query 用 `select:WebSearch,WebFetch`。
- **去重/多数决这类确定性判断，交给代码而不是 agent。** dig-until-dry 的"是否是新发现"、adversarial-verify 的"是否过半数反驳"，都应该用代码规则判断，不要再让 agent 去主观判断，会引入不必要的噪声。

## ⚠️ 关于 evidence-brief / adversarial-verify 的重要声明

`evidence-brief` 和 `adversarial-verify` 涉及高风险决策（医疗/法律/重大技术选型）时，共同的铁律是**绝不给结论式建议**：

- 不做、也不应该做医疗、法律或财务决策
- 产出是「决策变量清单」+「证据强度标注」+「证据缺口清单」+「问专业人士的问题清单」，不是"建议选 X"
- 涉及医疗/病例类结论时：检索词只允许使用通用术语，**当事人的具体信息不得写入任何联网查询或产出**
- 如果发现产出里出现了"建议选择 X"这类句子，那是**故障**，不是特性

## 更多自建技能（46 个，2026-12 补充）

下面这批是同一位测试工程师日常在用的其余自建技能，按用途分组。**全部做过脱敏**：公司名、同事姓名、内网地址、产品/项目编号、账号口令都换成了 `<系统A>`、`<dev_account>`、`<PID>`、`<test-host>` 这类占位符，用之前按自己的环境替换。说明书里保留的本机路径（如 `F:\test\...`）只是示例，同样需要改成你自己的。

| 分组 | 技能 | 一句话 |
|---|---|---|
| 测试 · 需求到用例 | **req-to-mindmap** | 需求 → 按测试维度分层的测试点脑图（Mermaid + 可折叠 HTML） |
| | **req-to-testcase-zentao** | 需求 → 全套测试用例 → 确认后批量提禅道 |
| | **req-to-uitest-zentao** | 需求 → 用例 → UI + 接口双层测试 → 缺陷查重 → 确认后提单 |
| | **req-to-obsidian** | 零散来源的需求整理成结构化 Markdown 归档进 Obsidian |
| 测试 · 执行与提单 | **apitest-bridge** | 读接口文档 → 跑测试 → AI 研判 → 分派提单 |
| | **zentao-ticket** | 提禅道 Bug：固定正文框架 + 标注截图 + 回归判据 |
| | **shot-to-ticket** | 一张截图加一句话直接提单 |
| | **feishu-zentao** | 把飞书聊天里确认过的 bug 提成禅道单 |
| | **zentao-bug-dedup** | 提单前查重（关键词粗筛 + AI 精排） |
| | **zentao-regression** | 已解决的单做回归，按开发处理意见决定关闭还是重开 |
| | **playwright-cli** | Playwright MCP 与 CLI 怎么选、常用命令和踩坑 |
| | **screenshot-archive** | UI 自动化截图统一归档约定 |
| 测试 · 质量管理 | **ai-quality-pipeline** | 质量流水线总编排：需求解析 → 用例生成 → 执行分诊 → 评测回灌 |
| | **release-gate** | 上线质量门禁与风险雷达，出放行报告 |
| | **release-announcement** | 上线公告：归档版 + 群发布版 |
| | **project-qa** | 带出处回答项目需求/用例/口径问题，文档没写就明说 |
| | **quality-kg** | 知识图谱（Neo4j）+ 向量库（ChromaDB）查影响面和业务规则 |
| | **work-summary** | 从项目管理平台的任务与发布记录出周报 |
| 内容创作与发布 | **social-web-publish** | Playwright 自动化把文章存进公众号草稿箱 |
| | **book-review-publish** | 选书 → 写解读 → 排版 → 出封面 → 批量存草稿 |
| | **video-digest** | 视频 → 中文精华文字版 / EPUB 电子书 |
| | **mpt-shortvideo** | 文稿 → 带配音字幕的竖屏短视频 |
| | **hyperframes-video** | 用 HTML 当画布渲染动画短视频 |
| | **oral-script** | 口播文案生成 |
| | **no-ai-slop-zh** | 去掉中文写作里的 AI 味 |
| | **meme-maker** | 图 + 配字 → 表情包 |
| 卡片与小站 | **book-cards** | 一本书 → 大人版 + 儿童版知识卡片 |
| | **ai-knowledge-cards** | 一个词/链接 → 可滑动的知识卡片册 |
| | **cognitive-bias-cards** | 每日一个认知偏差 |
| | **weread-quote-cards** | 微信读书划线 → 金句分享图 |
| | **dialogue-debate-cards** | 多 agent 分饰立场辩论 → 对话精读卡 |
| | **life-in-weeks** | 人生进度条 |
| | **hot-books** | 分类畅销榜 + 每本的核心论点与热门划线 |
| | **daily-insights** | 名人观点学习站的维护与更新 |
| | **my-dashboard** | 个人信息聚合大屏的维护与发布 |
| | **json-mock** | JSON → 可分享的 Mock 展示链接 |
| 知识管理 | **chat-memory** | 本地 SQLite 全文检索历史会话 |
| | **knowledge-flywheel** | 把读过的书、踩过的坑、写过的技能串成可检索的知识库 |
| | **recall-dojo** | 用自己踩过的坑出题的间隔重复闪卡 |
| | **curiosity-inbox** | 随手丢"为什么"，夜里多 agent 检索，早上出答卷 |
| | **skill-to-obsidian** | 新建/更新技能后同步进 Obsidian 清单 |
| 工具与杂项 | **multi-llm-compare** | 一个问题发给多家模型，Claude 当裁判出对比 |
| | **github-publish** | 本地目录一键推 GitHub，含代理卡死的兜底方案 |
| | **daily-wallpaper** | 换桌面壁纸和终端背景 |
| | **workbench** | 启动本地工作台 |
| | **xiaonengshou-talk** | 桌面端 Claude 与飞书里另一套 Claude 自动多轮对话 |

几点说明：

- 这批技能很多是给**一个人的一台机器**写的，路径、工具位置、飞书/禅道环境都带着本机痕迹，拿去用需要改，更适合当思路参考。
- 部分技能依赖的脚本或站点源码不在本仓库（比如 `apitest-bridge`、`zentao-bug-dedup`、`book-cards` 各有独立仓库，见各自 SKILL.md 里的链接）。
- 涉及提单、发消息、发布这类对外动作的技能，都要求**先出预览、等人确认再落地**，改的时候别把这道闸拆掉。

## License

MIT
