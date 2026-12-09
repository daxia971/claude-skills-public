---
name: chat-memory
description: 跨会话历史对话检索（本机长期记忆）。当用户问"我们之前/上次聊过(处理过)…吗"、"之前那个…怎么弄的/结论是什么"、"找一下历史对话/聊天记录"、"回忆一下…"，或当前会话需要从过往会话里查信息时触发。基于本地 SQLite FTS5 全文检索，零联网、数据全在 F:\test\.claude\skills\chat-memory，支持中文。
---

# 历史会话检索 chat-memory

把本机所有 Claude Code 历史会话（JSONL 转录）建成本地 SQLite FTS5 全文库，支持按关键词跨会话检索，只把命中的相关片段带回上下文（不整本加载，省 token）。

- 数据源(只读)：`C:\Users\<you>\.claude\projects\<project>\*.jsonl`
- 库文件(F盘，不占C)：`F:\test\.claude\skills\chat-memory\chat_memory.db`
- 引擎：Python 自带 sqlite3 + FTS5 trigram 分词（中文友好），无需安装任何第三方包。

## 何时用
- 用户提到"之前/上次/历史/回忆/找聊天记录"等，需要从过往会话取信息。
- 当前任务似曾相识、想确认以前怎么处理/结论是什么。

## 怎么用（命令）
Windows 用 `py` 运行。

1) 检索（最常用）：
```
py "F:\test\.claude\skills\chat-memory\scripts\search_chats.py" "关键词"
```
- 多关键词用空格，例：`"禅道 提单 无鉴权"`
- `-n 10` 调返回条数；`--role user` 只看用户说的、`--role assistant` 只看助手回答。

2) 建库 / 增量更新（首次必跑；之后想纳入最新会话时再跑）：
```
py "F:\test\.claude\skills\chat-memory\scripts\index_chats.py"
```
- 默认只索引 `f--test` 项目；`--all` 索引所有项目；`--project 目录名` 指定项目。
- 按消息 uuid 去重，重复运行只追加新消息。

## 输出怎么读
每条结果含：时间、角色(用户/助手)、会话ID前8位、命中片段。据此判断是否相关，必要时按会话ID去对应 JSONL 看上下文。

## 注意
- 当前会话刚发生的内容可能尚未入库，需要时先跑一次 `index_chats.py` 再检索。
- 检索词建议 ≥3 字（trigram 特性）；更短的词会自动走 LIKE 子串兜底。
