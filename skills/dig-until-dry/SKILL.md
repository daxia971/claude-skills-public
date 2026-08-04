---
name: dig-until-dry
description: 穷举式挖bug（loop-until-dry）——对一个模块反复派新一批 agent 去挖潜在问题，每轮换角度、避开已挖到的清单，直到连续两轮"挖不出新东西"才收工，而不是挖够 N 个就停。拿 token 换"挖穷"的确定性。当用户说"把这个模块挖穷""穷举式挖bug""挖到挖不出新的为止""loop-until-dry"时触发。
---

# dig-until-dry 穷举式挖bug

对一个模块反复派**新一批**独立 agent 去挖问题，直到连续两轮什么新东西都挖不出来才停——不是挖够 N 个就收工，而是挖到"穷"为止。

**适用**：想对一个模块/功能做尽可能彻底的问题排查，且不确定问题总数、怕设固定数量会漏。
**不适用**：已有一批候选问题、只是想验证哪些站得住（那是 `adversarial-verify`）；要多立场同时开庭裁决（那是 `jury-scan`）。

---

## 设计理由

| 设计 | 原因 |
|---|---|
| **按"连续两轮挖不出新东西"停，不按数量停** | "挖够 10 个就停"会漏掉第 11 个；未知规模的问题排查天然需要 loop-until-dry，而不是固定循环次数 |
| **每轮必须换角度，且明确避开已挖清单** | 同一个 prompt 重复问只会挖到同样几条；每轮把"已知列表"喂给下一批 agent，逼它们找列表之外的 |
| **去重用代码判断，不用 agent 判断** | 是否是"新发现"应该用确定性规则（标题/描述相似度、关键词归一化）判断，不要再让 agent 去猜"这个算不算新的"，会引入噪声 |
| **设总轮数上限并显式提示** | 避免真的挖不干净时无限烧 token；到上限还没连续两轮全空，要如实告诉用户"没挖穷，是撞了轮数上限" |

---

## 流程

### 第 1 步：定模块 + 定角度池
确认要挖的模块/功能范围。准备一批"角度"供轮换（数量够多，轮换才有意义），例如：
逻辑边界、异常处理与容错、并发与竞态、兼容性（多端/多版本）、数据一致性、回归风险、配置与环境依赖、依赖服务失败时的行为……
角度不够时可以复用（第 5 轮回到第 1 个角度也没关系，只要"已知清单"够长，重复角度也会被逼着找新的）。

### 第 2 步：循环挖（loop-until-dry）
每轮：
1. 挑 2-4 个角度，各开一个 agent，prompt 里带上**当前已知清单**（标题即可，不用全文，省 token）和"避开这些，找列表之外的新问题"
2. 本轮所有 agent 产出的原始发现，先用代码按标题关键词/相似度去重，剔除和已知清单重复的
3. 剩下的才是"新发现"——追加进已知清单，`dryStreak` 清零
4. 如果本轮一条新发现都没有，`dryStreak += 1`
5. `dryStreak >= 2` 或撞到轮数上限（默认 6 轮）→ 停

### 第 3 步：落盘
产出完整发现清单（按角度/严重度归类）。如果是撞了轮数上限而不是真的挖干净，**必须在报告里注明**，别让用户误以为挖穷了。

### 第 4 步（可选）：转验证
挖到的东西如果要确认是否真的成立，转 `adversarial-verify` 走一轮对抗式验证再拿去提单。

---

## workflow 脚本骨架

```js
export const meta = {
  name: 'dig-until-dry',
  description: '穷举挖bug：loop-until-dry，连续两轮无新发现才收工',
  phases: [{ title: '循环挖掘' }],
}

const TARGET = args?.target ?? '<模块/功能描述>'
const MAX_ROUNDS = args?.maxRounds ?? 6
const ANGLES_PER_ROUND = args?.anglesPerRound ?? 3

const ANGLE_POOL = [
  '逻辑边界与极端输入', '异常处理与容错', '并发与竞态条件', '兼容性（多端/多版本）',
  '数据一致性', '回归与副作用', '配置与环境依赖', '依赖服务失败时的降级行为',
]

const FINDINGS_SCHEMA = { type:'object', additionalProperties:false, required:['findings'], properties:{
  findings:{ type:'array', items:{ type:'object', additionalProperties:false,
    required:['title','detail','severity'],
    properties:{ title:{type:'string'}, detail:{type:'string'}, severity:{type:'string', enum:['高','中','低']} } } } } }

function keyOf(title) {
  return title.toLowerCase().replace(/[^一-龥a-z0-9]/g, '').slice(0, 40)
}

phase('循环挖掘')
const seen = new Map()
let dryStreak = 0
let round = 0

while (dryStreak < 2 && round < MAX_ROUNDS) {
  round++
  const angles = Array.from({ length: ANGLES_PER_ROUND }, (_, i) => ANGLE_POOL[(round * ANGLES_PER_ROUND + i) % ANGLE_POOL.length])
  const knownTitles = Array.from(seen.values()).map(f => f.title)

  const batch = await parallel(angles.map(angle => () =>
    agent(`挖掘目标：${TARGET}\n\n本轮请从「${angle}」角度找问题。已知发现清单（避开这些，找列表之外的新问题）：\n${knownTitles.join('\n') || '（暂无）'}`,
      { label: `round${round}:${angle}`, phase: '循环挖掘', schema: FINDINGS_SCHEMA })))

  const fresh = batch.filter(Boolean).flatMap(r => r.findings || [])
    .filter(f => !seen.has(keyOf(f.title)))

  if (!fresh.length) {
    dryStreak++
    log(`第 ${round} 轮：无新发现（连续 ${dryStreak} 轮空）`)
  } else {
    dryStreak = 0
    fresh.forEach(f => seen.set(keyOf(f.title), f))
    log(`第 ${round} 轮：新增 ${fresh.length} 条，累计 ${seen.size} 条`)
  }
}

const hitCap = round >= MAX_ROUNDS && dryStreak < 2
return { findings: Array.from(seen.values()), rounds: round, hitRoundCap: hitCap }
```

**若 `hitRoundCap` 为 true，报告顶部必须写明"未挖穷，撞了 ${MAX_ROUNDS} 轮上限"**，不能默认当作挖干净了。

---

## 常见失败与对策

| 症状 | 原因 | 对策 |
|---|---|---|
| 每轮都在挖同样几条 | 已知清单没喂给 agent，或喂了但没强调"避开" | prompt 里明确列出已知标题 + "找列表之外的" |
| 循环几十轮不停 | 没设轮数上限 | `MAX_ROUNDS` 硬上限，撞到就停并如实标注 |
| 去重漏判（同一问题换个说法又报一遍） | 只按完整标题字符串匹配 | `keyOf` 做归一化（去标点、转小写、截断），必要时可加一轮"人工/agent 复核疑似重复对" |
| 挖出来的东西掺了臆想 | loop-until-dry 只管"挖多"，不管"挖对" | 挖完转 `adversarial-verify` 再定案 |

## 使用示例

- 「把登录模块挖穷，我要看看到底有多少坑」→ `target` 填模块描述，默认 6 轮上限
- 「这个支付接口穷举挖一下，狠一点，20 轮」→ 传 `maxRounds: 20`
- 「挖完这批 bug 帮我过一遍验证再给我」→ 挖完接 `adversarial-verify`

## 铁律
- 停止条件是"连续两轮无新发现"，**不是**"挖够 N 条"
- 去重判断用代码规则，不要交给 agent 主观判断"算不算新的"
- 撞轮数上限时必须在报告里如实标注，不能默认当成"已挖穷"
