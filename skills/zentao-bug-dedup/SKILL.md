---
name: zentao-bug-dedup
description: 禅道 Bug 提单前查重。给定新 Bug 的标题和描述，在指定禅道产品/项目里拉取历史 Bug，先关键词粗筛再 AI 精排，返回最相似的历史单，避免重复提单。当用户说"查下重"、"这个 bug 之前提过没"、"有没有重复的单"、"提单前查重"、"找相似 bug"时触发。只读操作，不改任何数据。
---

# zentao-bug-dedup 禅道提单查重

提单前拿新 Bug 描述去禅道找相似历史单，避免重复提单。全程只读。

## 工具位置

项目在 `F:\AI\projects\zentao-bug-dedup`，命令在该目录下用 `py -m bugdedup` 执行。

## 前置条件

1. 已安装 zentao-cli 且已登录（`zentao login`）——本工具靠它拉数据，不接触账号密码
2. Python 依赖：`py -m pip install httpx PyYAML`
3. 一个 `config.yaml`（参考 `config.example.yaml`），关键字段：
   - `product`：查重范围的禅道产品 ID（或 `project`）
   - `coarse_top`/`result_top`/`min_score`：候选数、返回数、相似度阈值
   - `llm`：AI 精排用（OpenAI 兼容，`api_key` 支持 `env:变量名`）；不配则降级为纯关键词相似度
   - `bug_url_tmpl`：禅道 Bug 链接模板，用于展示

## 使用

```bash
cd /f/AI/projects/zentao-bug-dedup && py -m bugdedup check --title "新bug标题" --desc "新bug描述/复现步骤" -c config.yaml
```

工作流：拉某产品历史 Bug（只读）→ 关键词粗筛（中文 bigram + 英文词，取 Top-M 候选）→ AI 精排（打相似分 + 理由）→ 返回 Top-N。

把结果用大白话讲给用户：有没有疑似重复的历史单、分别是哪几个、相似度多少、理由是什么，最后提醒是否重复由人工判断。

## 与 apitest-bridge 配合

提单前可先用本技能查重，确认不是重复单后，再让 apitest-bridge 提单。

## 常见场景

| 用户说 | 操作 |
|--------|------|
| 这个 bug 之前提过没 | check --title/--desc，展示相似单 |
| 提单前先查下重 | 同上，再决定是否提单 |
| 换个产品查 | 改 config 的 product |

## 仓库

https://github.com/daxia971/zentao-bug-dedup
