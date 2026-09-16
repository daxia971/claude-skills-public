---
name: testcase-gen
description: Generates structured test case documents (Markdown table / CSV / Excel-ready) from requirements, PRDs, user stories, BRDs, or interface specs. Applies ISTQB test design techniques (equivalence partitioning, boundary value analysis, decision table, state transition, pairwise) plus BDD Given-When-Then. Use when the user says "生成测试用例", "写测试用例", "根据需求出用例", "test case design", or pastes a PRD / 需求文档 / user story.
---

# testcase-gen

## What this skill does

Reads a requirement (PRD / user story / interface spec / 需求文档) and produces a **traceable, reviewable test case set** in tabular form — covering functional, exception, boundary, security, and compatibility dimensions. Output is human-readable first; can later be fed into `pytest-gen` / `api-test-gen` / `ui-test-gen` to convert into executable code.

## When to trigger

- User says: "给了需求生成测试用例" / "根据这份 PRD 写用例" / "出一份测试用例" / "test case design"
- User pastes a requirements document, user story, API contract, or feature description
- User explicitly asks for review-ready cases (not code), e.g. for QMS / TestLink / Kiwi-TCMS / 飞书多维表

## Methodology — high-star references

| Source | Stars | Method | Used as |
|---|---|---|---|
| ISTQB CTFL syllabus | de-facto | Equivalence / Boundary / Decision Table / State Transition / Use Case | Step 3 design matrix |
| cucumber/cucumber | ~22k | BDD Gherkin Given/When/Then | step template |
| HypothesisWorks/hypothesis | ~7.7k | Property-based | property class |
| schemathesis/schemathesis | ~2.4k | OpenAPI fuzzing | API supplement |
| microsoft/pict | ~1k | Pairwise combinatorial | shrink combos |
| kiwitcms/Kiwi | ~1.1k | TCMS column standard | output schema |
| James Bach HTSM | classic | Heuristic Test Strategy | dimension checklist |

## Workflow

```
- [ ] Step 1: Identify input type (PRD / story / API / UI mockup)
- [ ] Step 2: Extract functional points → build Feature Tree
- [ ] Step 3: For each point, run 7 design techniques
- [ ] Step 4: Tag priority (P0/P1/P2) + type
- [ ] Step 5: Emit Markdown table with standard columns
- [ ] Step 6: Add coverage summary + traceability matrix
- [ ] Step 7: Ask: convert to pytest / API / UI code?
```

### Step 3 — Seven design techniques

1. Equivalence Partitioning 等价类
2. Boundary Value Analysis 边界值
3. Decision Table 判定表
4. State Transition 状态转换
5. Pairwise (PICT/allpairspy) when params ≥ 3
6. Error Guessing 错误推测（空值/超长/特殊字符/并发）
7. Use Case 用例图（主成功/扩展/异常）

## Output format — standard 10 columns

```markdown
| 用例编号 | 所属模块 | 用例标题 | 优先级 | 用例类型 | 前置条件 | 测试步骤 | 测试数据 | 预期结果 | 关联需求 |
|---|---|---|---|---|---|---|---|---|---|
| TC-ORDER-001 | 订单 | 普通用户成功下单 | P0 | 功能-正向 | 已登录;购物车非空;库存≥1 | 1.进入购物车<br>2.点击结算<br>3.提交订单 | sku=P0001, qty=1 | 1.跳转支付页<br>2.订单待支付<br>3.库存预扣 | REQ-ORDER-01 |
| TC-ORDER-002 | 订单 | 库存不足下单失败 | P1 | 功能-异常 | 已登录;库存=0 | 同上 | sku=P0001, qty=1 | 提示"库存不足" | REQ-ORDER-01 |
```

### 编号规范

`TC-<MODULE>-<SEQ3>`，接口类 `TC-API-`，UI 类 `TC-UI-`，安全类 `TC-SEC-`

### 优先级分布建议

| 等级 | 含义 | 占比 |
|---|---|---|
| P0 | 主流程/核心 | 20% |
| P1 | 重要分支/常见异常 | 50% |
| P2 | 边界/兼容/长尾 | 30% |

### 用例类型枚举

`功能-正向 / 功能-异常 / 边界值 / 等价类 / 判定表 / 状态转换 / 安全 / 性能 / 兼容性 / 易用性 / 接口 / UI`

## Required appendices

### A. 覆盖率矩阵

```markdown
| 需求编号 | 需求点 | 覆盖用例数 | 用例编号 |
|---|---|---|---|
| REQ-ORDER-01 | 用户能正常下单 | 3 | TC-ORDER-001/002/003 |
```

### B. 设计技术 Checklist

```
- [x] 等价类
- [x] 边界值
- [x] 判定表
- [ ] 状态转换    ← 未用必须说明原因
- [x] Pairwise
- [x] 错误推测
- [x] 用例图
```

### C. 风险与未覆盖项

明确列出本轮未覆盖的场景与原因。

## BDD 模式（可选）

```gherkin
Feature: 用户下单
  Scenario: 普通用户成功下单
    Given 用户已登录
      And 购物车存在 1 件商品 sku=P0001 qty=1
      And 商品 P0001 库存 ≥ 1
    When 用户点击结算并提交订单
    Then 跳转到支付页面
      And 订单状态变为"待支付"
      And 库存预扣 1
```

## CSV 输出（可选）

```
用例编号,所属模块,用例标题,优先级,用例类型,前置条件,测试步骤,测试数据,预期结果,关联需求
TC-ORDER-001,订单,普通用户成功下单,P0,功能-正向,已登录;购物车非空,1.进入购物车;2.点击结算;3.提交,sku=P0001|qty=1,跳转支付页;订单待支付,REQ-ORDER-01
```

> CSV 多步骤用 `;` 分隔；多键值用 `|` 分隔；逗号字段用双引号包裹。

## Rules

- 禁止编造需求：源文档未明确的标记 `⚠️ 需澄清`
- 每条用例只验证一个意图；步骤 ≤ 6 步；预期 ≤ 3 条
- 测试数据必须具体：写 `qty=999`，不写"数量较大"
- 预期必须可观测：写"接口返回 400 + msg='qty exceed'"
- 正负样本配对：每个等价类正向必须有对应负向
- 优先级符合 20/50/30 分布
- 每条用例必须填关联需求列

## Hand-off to other skills

| 用户后续意图 | 调用 |
|---|---|
| "把这些用例转成可执行 pytest" | pytest-gen |
| "把接口类用例转成 httpx 自动化" | api-test-gen |
| "把 UI 类用例录成 Playwright" | ui-test-gen |
| "用这批用例跑一下，出报告" | allure-report |

## Anti-patterns

- 大段复述需求原文当成用例
- 步骤写"按需求执行"、预期写"符合预期"
- 全部 P0 或全部 P2
- 缺少负向用例（只有 happy path）
- 没有需求 ↔ 用例追溯关系
- 多参数组合时穷举笛卡尔积而不用 pairwise

## Quick output structure

```
1. 一句话需求摘要
2. 功能点拆解（树状）
3. 用例总表（Markdown 10 列）
4. 覆盖率矩阵
5. 设计技术 Checklist
6. 风险与未覆盖
7. 询问：要转可执行代码吗？
```
