---
name: tournament-pick
description: 锦标赛选方案——同一个问题（测试策略、口播稿风格、知识卡片版式等）让几个 agent 从不同角度各出一版，再用裁判 agent 打分，最后综合冠军方案+借鉴亚军的点子出终版。比"生成一版就用"质量高很多。当用户说"锦标赛选一个方案""让几个agent各出一版比一比""帮我选个最优方案""几个思路battle一下"时触发。
---

# tournament-pick 锦标赛选方案

同一个问题，让几个 agent 从**不同角度**各出一版方案（互不参考）→ 裁判 agent 打分 → 综合冠军方案 + 借鉴亚军的点子，产出终版。

**适用**：解法空间较宽、"哪个思路更好"没有标准答案的场景——测试策略设计、文案/口播稿风格、方案架构选型、卡片版式设计。
**不适用**：想对比不同大模型的回答质量（比的是厂商而不是思路，那是另一类"多模型对比"工具）；只是想验证一个已有结论对不对（那是 `adversarial-verify`）。

---

## 设计理由

| 设计 | 原因 |
|---|---|
| **每个参赛者拿到不同角度，且互相看不见** | 同一个 agent 问两遍容易给出相似答案；角度不同（MVP优先/风险优先/用户优先/成本优先……）才能真正探索不同的解法空间，而不是同一个答案的措辞变体 |
| **裁判打分要有明确评分维度** | "哪个更好"太主观，必须先定评分维度（如：可行性/完整性/成本/贴合用户需求），裁判照维度打分并写理由，而不是凭感觉排名 |
| **终版不是直接抄冠军** | 冠军方案不代表它每个细节都最优，亚军里可能有单点更好的想法；终版要写清"哪个点子借鉴自哪个版本、为什么" |
| **高风险决策可以上裁判团而不是一个裁判** | 单个裁判也可能有偏好性，重要决策可以多个裁判各打分再平均，降低单一裁判的偏差 |

---

## 流程

### 第 1 步：定问题 + 定角度
把问题讲清楚，确定评分维度（例如：可行性、完整性、成本、对用户的贴合度、可维护性——按场景增减）。
角度默认给一组通用切法：**MVP优先 / 风险优先（先解决最大风险点）/ 用户体验优先 / 成本效率优先**，也可以让用户指定角度（比如测试策略场景可以是"覆盖率优先 / 提效优先 / 风险优先"）。

### 第 2 步：并行出方案（互不参考）
每个参赛 agent 只知道自己的角度，独立产出一版完整方案（不是大纲，要能直接用）。

### 第 3 步：裁判打分
- 默认：1 个裁判 agent，按评分维度逐项打分 + 给排名理由
- 高风险决策：3 个裁判各自独立打分，取平均排名，且要求裁判在判定前先说出每个方案的具体弱点（不能空喊"感觉不好"）

### 第 4 步：综合终版
一个"主编" agent：以冠军方案为骨架，明确指出从其他版本借鉴了哪些点子、为什么借鉴、为什么没采纳其余建议。终版要能直接拿去用，不是一份对比报告。

### 第 5 步：落盘
终版 + 对比过程（各版本、裁判打分、借鉴理由）写到本地文件。

---

## workflow 脚本骨架

```js
export const meta = {
  name: 'tournament-pick',
  description: '多角度各出一版方案，裁判打分，综合冠军+借鉴亚军出终版',
  phases: [{ title: '出方案' }, { title: '裁判打分' }, { title: '综合终版' }],
}

const PROBLEM = args?.problem ?? '<问题描述>'
const CRITERIA = args?.criteria ?? ['可行性', '完整性', '成本', '对用户的贴合度']
const ANGLES = args?.angles ?? ['MVP优先', '风险优先（先解决最大风险点）', '用户体验优先', '成本效率优先']
const HIGH_STAKES = args?.highStakes ?? false // true 时裁判团 3 人各打分取平均

phase('出方案')
const entries = await parallel(ANGLES.map(angle => () =>
  agent(`问题：${PROBLEM}\n\n请从「${angle}」这个角度，独立产出一版完整、可直接执行的方案（不是大纲）。你看不到也不需要参考其他角度的方案。`,
    { label: `entry:${angle}`, phase: '出方案' })
    .then(text => ({ angle, text }))))

const SCORE_SCHEMA = { type:'object', additionalProperties:false, required:['scores','ranking','weaknesses'],
  properties:{
    scores:{ type:'object' }, // { [angle]: { [criterion]: number 1-10 } }
    ranking:{ type:'array', items:{ type:'string' } }, // angle 从高到低
    weaknesses:{ type:'object' }, // { [angle]: string } 每版的具体弱点
  } }

phase('裁判打分')
const judgePrompt = `问题：${PROBLEM}\n\n评分维度：${CRITERIA.join('、')}（每项 1-10 分）\n\n以下是各角度独立产出的方案，逐项打分，给出排名，并且**必须先指出每个方案的具体弱点**再排名：\n\n${entries.map(e => `【${e.angle}】\n${e.text}`).join('\n\n---\n\n')}`

const judgeCount = HIGH_STAKES ? 3 : 1
const verdicts = await parallel(Array.from({ length: judgeCount }, (_, i) => () =>
  agent(judgePrompt, { label: `judge${i}`, phase: '裁判打分', schema: SCORE_SCHEMA })))

phase('综合终版')
const champion = verdicts.filter(Boolean)[0]?.ranking?.[0] ?? entries[0].angle
const finalDoc = await agent(
  `问题：${PROBLEM}\n\n冠军方案角度：${champion}\n\n全部方案：\n${entries.map(e => `【${e.angle}】\n${e.text}`).join('\n\n---\n\n')}\n\n裁判意见：${JSON.stringify(verdicts.filter(Boolean))}\n\n请以冠军方案为骨架写终版，明确写出从哪个角度借鉴了什么点子、为什么，以及为什么没采纳其余建议。终版要能直接拿去用。`,
  { phase: '综合终版' })

return { entries, verdicts: verdicts.filter(Boolean), champion, finalDoc }
```

---

## 使用示例

- 「这个测试策略锦标赛选一版，角度用覆盖率优先/提效优先/风险优先」→ 自定义 `angles`
- 「口播稿风格几个agent battle一下，选个最好的」→ 默认四角度，`criteria` 换成"口语化程度/信息密度/吸引力/时长匹配"
- 「这个技术选型很重要，上裁判团」→ `highStakes: true`

## 铁律
- 参赛 agent **互不参考**彼此的方案，角度分配要在 prompt 里说清楚"你看不到其他版本"
- 裁判必须先说弱点再排名，不能只给一个名次不给理由
- 终版必须写清"借鉴自哪个版本、为什么"，不能直接原样照抄冠军方案当终版
