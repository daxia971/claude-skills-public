---
name: knowledge-flywheel
description: 知识飞轮——把"读过的书、测过的坑、写过的技能"统一沉淀成可检索的个人知识库（SQLite FTS5 全文索引），并驱动"选题→公众号成文→存草稿"的内容化流水线。当用户说"搜一下我的知识库""我以前踩过这个坑吗""知识飞轮""重建知识索引""从知识库里选题写公众号"时触发。
---

# knowledge-flywheel 知识飞轮

输入是日常工作（读书笔记、踩坑记忆、技能说明书），输出是可检索的知识库 + 公众号文章。

## 工具位置

索引器：`F:\AI\projects\knowledge-flywheel\kb.py`（纯 stdlib，`py` 直接跑，无依赖）
索引库：同目录 `kb.db`（SQLite FTS5，中文 bigram 分词）

## 三类资产（索引范围）

| source | 内容 | 路径 |
|--------|------|------|
| vault | 读书精华/视频精华/行动清单/知识库笔记/已发文章 | `<工作目录>\**\*.md` |
| skill | 写过的全部技能说明书 | `F:\test\.claude\skills\*\SKILL.md` |
| memory | 踩过的坑/工作约定（长期记忆） | `F:\test\.claude\projects\F--test-test0626\memory\*.md` |

**隐私铁律**：`kb.py` 里 `EXCLUDE_KEYWORDS`（隐私关键词，自行配置）命中的文件**不进索引**——隐私内容绝不进内容池、绝不出本机。往内容化输出走的东西同样要过这道关。

## 常用命令

```bash
# 重建索引（全量，约 1 秒；新增笔记/技能/记忆后跑一次）
cd F:/AI/projects/knowledge-flywheel && py kb.py index

# 检索（中文按 bigram AND 匹配；可加 --source vault|skill|memory 限定）
py kb.py search "禅道 截图 正文" -n 8
py kb.py search "playwright 镜像" --source skill

# 看库里有什么
py kb.py stats
```

## 内容化流水线（沉淀 → 文章）

1. **选题**：从选题队列 `<工作目录>\技能内容\queue.json` 取 pending 条目；或用 `kb.py search` 把某主题的书摘+踩坑+技能一次捞齐当素材。
2. **成文**：按 `skills-to-content` 技能的写法写公众号版（第一人称、讲踩坑故事、2000-3000 字、结尾埋下篇钩子），存 `<工作目录>\技能内容\<日期>_<主题>\公众号.md`。**只做公众号，不做小红书**（用户怕封号，已弃）。
3. **存草稿**：按 `social-web-publish` 技能走 Playwright 把文章存进公众号草稿箱（mp.weixin.qq.com 需已登录；一次 `browser_run_code` 能完成 新建→填标题正文→保存）。
4. **回写**：queue.json 状态改 drafted；重跑 `kb.py index` 让新文章也进索引（飞轮转起来：文章本身又成了可检索资产）。

## 自动化（可选，需用户确认后才配）

- 全自动周更 = 定时任务（如每周五）跑"index → 取一条 pending → 成文 → 存草稿 → 飞书通知"。
- 卡点：公众号登录态过期需人工扫码；无人值守建议 Playwright MCP 加 `--headless` 并接受偶尔失败降级为"只成文不存草稿"。
- 没配定时任务前，用户说一声"知识飞轮转一圈"就手动跑一轮。

## 防幻觉

- 检索结果引用文件内容时，以 `path` 指向的原文为准，别凭 snippet 脑补。
- 文章素材必须能追溯到库里真实文件；技能命令写进文章前先核对 SKILL.md 原文。
