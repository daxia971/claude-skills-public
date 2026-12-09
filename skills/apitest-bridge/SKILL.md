---
name: apitest-bridge
description: 接口测试自动提单桥。读取 API 文档（Swagger/OpenAPI、Postman、Markdown）自动生成并执行接口测试用例（正常/边界/异常），按状态码和 JSON Schema 校验契约，AI 研判缺陷并按模块+前端/后端智能分派，生成 HTML 报告，人工确认后可提交禅道。当用户说"跑接口测试"、"测一下这个接口文档"、"接口自动化测试"、"测接口并提单"、"用 apitest-bridge"时触发。
---

# apitest-bridge 接口测试自动提单桥

一座连接「接口测试」与「缺陷管理」的桥：喂一份 API 文档，自动测试、发现问题、（人工确认后）提禅道单。

## 工具位置

项目在 `F:\AI\projects\apitest-bridge`，所有命令在该目录下执行（用 `py -m apitest_bridge`）。

## 前置检查

```bash
cd /f/AI/projects/apitest-bridge && py -c "import httpx,jsonschema,yaml" 2>&1
```
若报缺模块，运行 `py -m pip install httpx jsonschema PyYAML`。

## 使用流程

### 第一步：确认/准备配置

工具靠一个 `config.yaml` 驱动。若用户没有现成配置，根据用户提供的信息帮他生成（参考 `config.example.yaml`）。关键字段：

- `base_url`：被测系统地址
- `doc.type`：`swagger` / `postman` / `markdown`（markdown 需配 llm）
- `doc.path`：文档路径或 URL
- `auth.mode`：`none` / `bearer` / `cookie` / `login`
- `run.case_kinds`：`["normal","boundary","invalid"]` 可多选
- `llm`：可选，配了才能解析 markdown 文档 + AI 研判缺陷（OpenAI 兼容，`api_key` 支持 `env:变量名`）
- `zentao`：提单配置，含路由表 `routing`（按接口路径模块 + backend/frontend 分派指派人）

### 第二步：跑测试（默认只预览，不提单）

```bash
cd /f/AI/projects/apitest-bridge && py -m apitest_bridge run <config.yaml>
```

输出：控制台摘要 + `reports/report.html` + 若有缺陷生成 `reports/tickets.json` 草稿（**不提交**）。
把结果用大白话讲给用户：测了几个接口、通过几个、发现什么问题、每个问题会分派给谁。

### 第三步：真正提单（危险操作，需用户明确确认）

**只有用户明确说"提交/提单/确认提交"时**才加 `--submit`，且需 `config.yaml` 里 `zentao.enabled: true`：

```bash
cd /f/AI/projects/apitest-bridge && py -m apitest_bridge run <config.yaml> --submit
```

⚠️ 提单是对外可见操作（会通知相关同事）。执行前务必先展示提单草稿（项目、指派人、标题、严重度），得到用户明确同意后再加 `--submit`。不确定就只做预览。

## 判定逻辑说明（给用户解释时用）

- 正常用例：期望成功码；返回 4xx/5xx 或 schema 不符 → 问题
- 边界/异常用例：期望接口用 4xx 优雅拒绝；若被接受(2xx)或崩溃(5xx) → 健壮性问题
- 严重度：AI 判 高/中/低/轻微 → 禅道 severity 1-4

## 常见场景

| 用户说 | 操作 |
|--------|------|
| 测一下这个接口文档 | 帮建 config，跑 run（预览） |
| 只测正常情况 | config 里 case_kinds 设 ["normal"] |
| 测完把问题提单 | 先预览草稿给用户看，确认后加 --submit |
| 换个系统测 | 改 config 的 base_url + doc |

## 仓库

https://github.com/daxia971/apitest-bridge
