---
name: jury-scan
description: 陪审团式缺陷/需求扫测——针对一份需求文档或一批工单，同时派几个立场不同的 agent（专挑边界case的、专挑体验漏洞的、专挑安全隐患的…）独立产出问题，互不参考彼此结果；再让陪审员交叉验证投票，最后一个裁决 agent 汇总排序出报告。比一个人顺一遍覆盖面大得多。当用户说"陪审团扫一下这份需求""陪审团式测这批单""多角度扫测""开庭审一下这个需求"时触发。
---

# jury-scan 陪审团式扫测

给一份需求 / 一批工单，多个"陪审员" agent 独立找问题 → 交叉验证投票 → 一个"审判长" agent 裁决汇总。

**适用**：需求评审前扫漏洞、一批 bug/需求单的质量复核、上线前最后一道扫描。
**不适用**：单纯挖 bug 挖到穷尽（那是 `dig-until-dry`）；验证已有结论站不站得住（那是 `adversarial-verify`）。

---

## 设计理由

| 设计 | 原因 |
|---|---|
| **陪审员立场不同且互相看不见** | 同一个 agent 挖三遍还是同一个盲区；立场不同才能覆盖不同种类的问题，互相看不见才不会互相"抄作业"收敛到一样的答案 |
| **发现的问题要交叉验证** | 陪审员自己说的"漏洞"可能是臆想或误读需求；必须让**别的陪审员**（不是提出者本人）核实，"我认为这是真问题"和"另一个独立视角也认了"是两回事 |
| **裁决权集中到一个 agent** | 陪审团负责发散找问题，收敛排序/去重/定级需要统一标准，否则报告东一榔头西一棒槌 |
| **不自动提单** | 高风险的写操作（提交到工单系统）应该默认 dry-run 预览，等用户确认后再落地 |

---

## 默认陪审团（可按需增减）

- **边界猎人**：专挑边界值、极端输入、异常组合、状态机漏转的 case
- **体验哨兵**：专挑交互别扭、提示不清、流程反直觉、无障碍/多端不一致的问题
- **安全鹰眼**：专挑权限越界、注入、越权访问、敏感信息暴露、鉴权漏洞

用户可以加自定义陪审员（如"性能陪审员""数据一致性陪审员""合规陪审员"），把新角色加进 JURORS 列表即可。

## 规模选择

| 规模 | 陪审员数 | 交叉验证 | 用时 |
|---|---|---|---|
| 快速版 | 2 人（边界+体验） | 每条 1 个其他陪审员核实 | ~10 分钟 |
| 标准版（推荐） | 3 人（默认三个） | 每条其余 2 个陪审员都核实 | ~20 分钟 |
| 加强版 | 4-5 人（含自定义角色） | 每条其余全部核实 + 二次复核 | ~35 分钟 |

## 流程

### 第 1 步：定标的
确认要扫的是「一份需求文档」还是「一批工单号」，取到原文/单号列表。需求太模糊时先问清模块边界，别让陪审员各扫各的。

### 第 2 步：独立产出（并行，互不可见）
每个陪审员各自读同一份材料，按自己的立场找问题，输出结构化列表：`{id, title, detail, severity, evidence}`。`evidence` 必须引用材料里的具体条目/步骤，不能空对空描述。

### 第 3 步：交叉验证投票（barrier 之后，逐条并行）
每条发现，交给**除提出者以外的其他陪审员**核实：这是真问题吗？给 `{agree: bool, reason}`。
- 标准版：3 人陪审团 → 每条有 2 票；≥1 票 agree 才算存活（人少所以门槛不能设太高，否则啥都活不下来）
- 加强版：全体核实 → 需过半数 agree

### 第 4 步：裁决汇总
一个"审判长" agent 拿到全部存活发现 + 投票明细，按 **严重度 > 共识度（几票 agree）> 影响面** 排序，产出：
1. 高优先级问题（建议立即处理）
2. 中低优先级问题
3. 被否决的发现（陪审员提了但验证不通过，附否决理由——这部分能看出提需求时哪里表达不清）

### 第 5 步：落盘 + 下一步
报告写到本地文件。若用户要提工单，转你自己的工单提交流程（如禅道/Jira 等），**仍按默认预览 + 用户确认**再落地，本技能本身不直接提单。

---

## workflow 脚本骨架（标准版，三人陪审团）

```js
export const meta = {
  name: 'jury-scan',
  description: '陪审团式扫测：独立发现 → 交叉验证 → 裁决汇总',
  phases: [{ title: '独立产出' }, { title: '交叉验证' }, { title: '裁决' }],
}

const MATERIAL = args?.material ?? '<需求原文或工单号列表>'

const JURORS = [
  { key: 'boundary', label: '边界猎人', angle: '专挑边界值、极端输入、异常组合、状态机漏转的问题' },
  { key: 'ux',       label: '体验哨兵', angle: '专挑交互别扭、提示不清、流程反直觉、多端/无障碍不一致的问题' },
  { key: 'security', label: '安全鹰眼', angle: '专挑权限越界、注入、越权访问、敏感信息暴露、鉴权漏洞' },
]

const FINDINGS_SCHEMA = { type:'object', additionalProperties:false, required:['findings'], properties:{
  findings:{ type:'array', items:{ type:'object', additionalProperties:false,
    required:['id','title','detail','severity','evidence'],
    properties:{ id:{type:'string'}, title:{type:'string'}, detail:{type:'string'},
      severity:{type:'string', enum:['高','中','低']}, evidence:{type:'string'} } } } } }

const VOTE_SCHEMA = { type:'object', additionalProperties:false, required:['agree','reason'],
  properties:{ agree:{type:'boolean'}, reason:{type:'string'} } }

phase('独立产出')
const raw = await parallel(JURORS.map(j => () =>
  agent(`你是「${j.label}」，只从这个立场审查以下材料，${j.angle}。\n\n材料：\n${MATERIAL}\n\n每条发现的 evidence 必须引用材料里的具体条目，不能空泛描述。`,
    { label: j.label, phase: '独立产出', schema: FINDINGS_SCHEMA })
    .then(r => (r?.findings || []).map(f => ({ ...f, juror: j.key })))))
const all = raw.filter(Boolean).flat()
log(`陪审团共提出 ${all.length} 条发现`)

phase('交叉验证')
const verified = await parallel(all.map(f => () =>
  parallel(JURORS.filter(j => j.key !== f.juror).map(j => () =>
    agent(`你是「${j.label}」。核实以下发现是否成立（不是你自己提的，独立判断）：\n${JSON.stringify(f)}\n\n材料：\n${MATERIAL}`,
      { label: `verify:${f.id}`, phase: '交叉验证', schema: VOTE_SCHEMA })))
    .then(votes => ({ ...f, votes: votes.filter(Boolean) }))))

const survived = verified.filter(f => f.votes.filter(v => v.agree).length >= 1)
const rejected = verified.filter(f => f.votes.filter(v => v.agree).length === 0)

phase('裁决')
const verdict = await agent(
  `你是审判长。以下是陪审团交叉验证后存活的发现，按 严重度>共识度>影响面 排序，分"高优先级/中低优先级"两组，给出一份可执行的报告。\n\n存活：${JSON.stringify(survived)}\n\n被否决（附否决理由）：${JSON.stringify(rejected)}`,
  { phase: '裁决' })

return { survived, rejected, verdict }
```

**跑完从 journal 取结构化结果，报告由主循环分段落盘**（长文档别让 subagent 一次性 Write）。

---

## 使用示例

- 「陪审团扫一下 XX 需求文档，看看有没有漏洞」→ 贴需求原文，走标准三人陪审团
- 「这批工单 #501-#510 陪审团式复核一下，加个数据一致性陪审员」→ 传单号列表 + 自定义角色
- 「陪审团加强版，扫完直接生成待提工单清单（先别提）」→ 加强版规模，走完裁决后转你的工单提交流程走预览

## 铁律
- 交叉验证的核实者**不能是提出者本人**，人少时门槛（≥1 票）不能再降
- 本技能**只出报告**，不直接提工单；要提单必须用户明确说"确认/提单"后走你自己的提单流程
