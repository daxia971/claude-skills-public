# claude-skills: 多智能体编排 + 测试提效 + 一人公司流水线技能包

十三个 [Claude Code](https://claude.com/claude-code) 技能（Skills），分三组：

- **多智能体编排（6 个）**：把「多智能体协作/互相批判/互相反驳」这套流程做成可复用的骨架。前两个偏研究/循证场景，后四个是更通用的编排范式（陪审团、穷举挖掘、对抗验证、锦标赛选优）。
- **测试提效（4 个）**：需求 → 用例 → 可执行代码的一条链，外加一个多模型辩论收敛。出自一线测试工程师的日常，不含任何特定公司的流程假设。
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
| **multi-llm-debate** | 一个有争议的问题 | 多家模型多轮互驳 → Claude 收敛 → 辩论过程 HTML | 方案定夺、想听听不同模型怎么吵 |

这组的设计取向和上面一组一致——**约束比产出重要**：

- `testcase-gen` 强制填「关联需求」列和「风险与未覆盖项」，没写追溯关系的用例表等于没法评审；未用的设计技术必须写明原因，堵掉"挑简单的做"。
- `testcase-gen` 禁止编造需求：源文档没写明的一律标 `⚠️ 需澄清`，不许自行脑补成用例。
- `pytest-gen` 明令**不许改被测源码**——让测试去迁就实现是最常见的自欺。
- `ui-test-gen` 把 codegen 的原始产物当半成品，必须重构掉 XPath 和 `time.sleep` 才算交付。
- `multi-llm-debate` 先判有没有"大分歧"，没有就直接跳过辩论——凑满 3 轮只是烧钱，不产生新信息；且每轮都检查余额，不足立刻停。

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

## License

MIT
