---
name: adversarial-verify
description: 对抗式验证重要结论——对每条关键结论派几个独立 agent 专门"找茬"反驳，只有多数反驳不倒才算站得住，用于降低幻觉、提高确信度（技术选型结论、循证类结论、需求评审结论等）。当用户说"对抗式验证一下这些结论""帮我拷问一下这个结论站不站得住""几个agent来反驳我这个结论""这个结论靠谱吗，找几个人来推翻它"时触发。
---

# adversarial-verify 对抗式验证

对每条关键结论，派几个**独立、互不商量**的 agent 专门去反驳它；只有大多数反驳不倒，这条结论才算站得住。烧 token 换的是"降低幻觉、提高确信度"。

**适用**：任何"错了代价很高"的结论——技术选型判断、循证类结论（如循证医学项目的关键结论）、需求评审的最终判断、重要 bug 根因分析。
**不适用**：还没有明确结论、只是想发散找问题（那是 `dig-until-dry` 或 `jury-scan`）。

---

## 设计理由

| 设计 | 原因 |
|---|---|
| **反驳者必须独立，互相看不见** | 几个 agent 一起讨论会互相说服、收敛到一个"看似达成共识"但没人真的较真检查的答案 |
| **默认"推不翻就算站得住"，而不是"没人反对就算站得住"** | 反驳者的默认立场是不确定就判"反驳成功"（宁可错杀），这样存活下来的结论才是真扛住了拷问，不是没人认真挑 |
| **可以给不同反驳者不同"透镜"** | 同一个结论可能在证据强度、逻辑链条、可行性、适用边界等不同维度上出错，一个反驳者只擅长一种角度；多透镜比多个同质反驳者覆盖面广 |
| **多数决，不是一票否决/一票通过** | 一个反驳者偏执挑刺不该直接判死刑，但多数人都推不倒也不能只信一个人说"没问题" |

---

## 流程

### 第 1 步：拆出待验证的结论清单
把材料里"值得单独验证"的结论列出来，每条要能独立成立/独立被推翻（不要笼统一大段）。

### 第 2 步：定反驳者数量与透镜
- 默认每条结论配 **3 个独立反驳者**，用户要求"再狠一点/多找几个人"可以升到 5 个
- 有明确的多维度风险时（如医疗/法律类结论），给反驳者分配不同透镜，例如：**证据强度**（引用的证据是否真的支持这个结论）、**逻辑链条**（推理过程有没有跳步）、**适用边界**（结论是否被过度泛化到不适用的场景）
- 涉及医疗/病例类结论：**不联网检索病例本身、不外发病例信息**，反驳者只对"逻辑/证据强度"较真，**不给个体化治疗建议**

### 第 3 步：并行反驳（每条结论独立）
每个反驳者拿到「结论 + 支撑材料」，被要求**尝试推翻它**，默认「不确定就判反驳成功」。输出 `{refuted: bool, reason}`。

### 第 4 步：多数决
反驳者中过半数 `refuted: true` → 结论判"未站住"；否则"站得住"。全部结果（含少数派意见）都要留痕，不能只留最终判定。

### 第 5 步：汇总报告
逐条列出：结论原文 → 站住/未站住 → 每个反驳者的意见（尤其是少数派意见，即使结论站住了，"差点被推翻"的理由也要写出来，这是后续补证据的方向）。

---

## workflow 脚本骨架

```js
export const meta = {
  name: 'adversarial-verify',
  description: '对每条结论派独立反驳者，多数推不倒才算站得住',
  phases: [{ title: '反驳' }, { title: '汇总' }],
}

const CLAIMS = args?.claims ?? [/* { id, text, support } */]
const N_REFUTERS = args?.n ?? 3
const LENSES = args?.lenses ?? ['证据强度', '逻辑链条', '适用边界']
const MEDICAL_MODE = args?.medicalMode ?? false // 涉及病例类结论时置 true：不联网、不外发病例信息、不给治疗建议

const VERDICT_SCHEMA = { type:'object', additionalProperties:false, required:['refuted','reason'],
  properties:{ refuted:{type:'boolean'}, reason:{type:'string'} } }

function refuterPrompt(claim, lens) {
  const guard = MEDICAL_MODE
    ? '\n\n⚠️ 这是医疗/病例类结论：不联网检索病例本身、不外发任何病例信息、只对逻辑与证据强度较真，不给个体化治疗建议。'
    : ''
  return `你的任务是尝试推翻以下结论，默认立场是「不确定就判反驳成功（refuted=true）」，不要为了给个面子而轻易放行。\n\n结论：${claim.text}\n支撑材料：${claim.support ?? '（无）'}\n\n请专门从「${lens}」角度较真。${guard}`
}

phase('反驳')
const results = await pipeline(
  CLAIMS,
  claim => parallel(Array.from({ length: N_REFUTERS }, (_, i) => () =>
    agent(refuterPrompt(claim, LENSES[i % LENSES.length]),
      { label: `refute:${claim.id}:${i}`, phase: '反驳', schema: VERDICT_SCHEMA }))),
  (votes, claim) => {
    const clean = votes.filter(Boolean)
    const refutedCount = clean.filter(v => v.refuted).length
    return { claim, votes: clean, survives: refutedCount < clean.length / 2 }
  }
)

phase('汇总')
log(`${results.filter(r => r.survives).length}/${results.length} 条结论站得住`)
return results
```

---

## 使用示例

- 「对抗式验证一下这几条循证结论，医疗模式」→ `claims` 传结论清单，`medicalMode: true`
- 「这个技术选型结论找 5 个人来拷问」→ `n: 5`
- 「需求评审的最终判断帮我对抗验证一遍」→ 从 `jury-scan` 裁决报告里拆出结论清单，接本技能

## 铁律
- 反驳者之间**互不可见**，不能先讨论再各自表态
- 反驳者默认立场是「不确定就判反驳成功」，不是「没证据反对就放行」
- 医疗/病例类结论：不联网查病例本身、不外发病例信息、不给个体化治疗建议——只做逻辑与证据强度的较真
- 少数派意见（即使结论最终站住）也要留在报告里，不能只留多数结论
