---
name: feishu-zentao
description: 飞书聊天确认的 bug 一句话提禅道。用户在飞书上（单聊或群聊）和开发/产品沟通确认了一个 bug 后，对桌面端 Claude 或飞书AI小能手说"把和XX聊天里确认的bug提禅道""从XX群提单""刚才群里确认的那个问题提禅道"时触发。流程：拉聊天记录→提取确认的bug→查重→草稿预览→用户回"确认"才落库。桌面端和小能手共用本技能（同一技能目录）。
---

# feishu-zentao：飞书聊天确认的 bug 一句话提单

**场景**：你在飞书上和开发/产品沟通，对方确认了某个问题是 bug。你不想手动整理提单，
直接说一句"把刚才和<开发>聊的那个 bug 提禅道"，剩下的交给本技能。

**铁律（不可省）**：草稿预览发给用户 → 用户明确回"确认"→ 才调脚本落库。
用户没回确认字样（确认/可以/提吧/OK）绝不提交。预览后用户改字段就改完再预览一轮。

## 双端说明

- **桌面端 Claude Code**：用户在桌面对话里说触发语，预览发在对话里，用户打字确认。
- **飞书AI小能手**（bridge 那套 Claude Code，同一台机器、同一技能目录）：用户在飞书里
  对小能手说触发语，预览用 `+messages-send` 发回给用户，轮询等用户回"确认"。
  ⚠️ 小能手发消息正文**严禁反引号**（bash 会当命令替换执行，见 xiaonengshou-talk 技能）。

## 第一步：定位会话（2026-08-22 实测可用）

工作目录固定 `F:/test/个人大屏`（lark-cli 已在此授权；`auth status` 显示 user
needs_refresh 属正常，下次调用自动刷新，**别去重新登录**；有新版本提示也**不要升级**）。

```bash
cd F:/test/个人大屏
# 群聊：按群名关键词搜 chat_id
lark-cli im +chat-search --query "<群名关键词>" --as user
# 单聊：不用搜，+chat-messages-list 直接给 --user-id（对方 open_id，可用 lark-contact 按姓名解析）
```

已知会话（省一次搜索）：
| 会话 | chat_id |
|---|---|
| <项目群名> | oc_xxxxxxxx |
| 飞书AI小能手（P2P） | oc_xxxxxxxx |

## 第二步：拉记录，提取"确认了的 bug"

```bash
lark-cli im +chat-messages-list --chat-id <CHAT_ID> --sort desc --as user
# 单聊用 --user-id <open_id>；也可 +messages-search 按关键词跨会话搜
```

默认拉最近 50 条或用户指的时间段。提取时认这些信号：
- **对方的确认话语**（"确实是个bug""这是后端问题，我改""产品确认要改"）——原话带姓名
  摘进正文「定位」或「备注」段，这是最硬的证据；
- 具体数据：接口路径、错误值、单号、截图；
- **聊天里的截图要下载**（lark-im 支持下载消息图片），存 `F:\test\bug-shots\`，
  提单时按 zentao-ticket 的三步内联进正文。聊天里没截图且是界面类 bug → 预览时提醒
  用户"没配图，要不要补一张/说明原因"，不硬造对比图。
- 一段聊天里确认了**多个 bug** → 逐个出草稿，逐个确认，别打包。

## 第三步：查重

提单前先查目标产品历史单（zentao-bug-dedup 技能，或 zentao-cli 只读拉
`--recPerPage=500` 粗筛标题关键词）。命中疑似重复 → 预览里标出来让用户裁决。

## 第四步：草稿预览（发给用户等确认）

按 zentao-ticket 的正文六段框架组草稿（环境/复现步骤/实际结果/期望结果/定位/回归判据，
回归判据必须落具体实测数字）。产品/项目/指派推断：

| 线索 | product/project | 默认指派 | 前缀 |
|---|---|---|---|
| 群名或内容含"<系统A关键词>" | <PID> / <PROJ> | <dev_account> | 【<系统A>】 |
| 含"<系统B关键词>" | <PID> / <PROJ> | <dev_account>（开发）/ <pm_account>（产品口径） | 【<系统B>】 |
| **聊天对象本人是开发** | 同上按产品 | 直接指派给聊天对象（他都确认了） | |

严重度自动判（致命1/严重2/一般3/轻微4，规则见 zentao-ticket SKILL.md），预览里写明
"自动判为X，可改"。预览格式：标题、severity/pri、指派、正文全文、查重结果、
（有图时）图片清单，最后一句"回【确认】提单，或直接说要改哪里"。

## 第五步：确认后落库

**只用 `zentao_submit.py`**（zentao-ticket 技能 scripts/ 下，自动登录，
`--submit` 必须同时带 `--project-id` 和 `--product-id`，缺一静默失败；
指派用 `--assigned-to`；截图走 --upload-image → <img> 内联三步，全流程照
zentao-ticket SKILL.md 的"每条 Bug 三步"执行，PYTHONUTF8=1、用 Python314 全路径）。
成功拿到 BUG_ID/BUG_URL 后回用户：单号 + 链接 + 指派给了谁。

## 已知坑

- lark-cli 开放接口读消息有延迟（飞书 App 秒显，CLI 滞后数十秒~几分钟）——
  用户说"刚才聊的"而拉不到最新消息时，等 30s 重拉，别急着说没有。
- 小能手侧等用户回"确认"用 xiaonengshou-talk 的 poll_reply.sh 轮询套路。
- zentao-cli 只读（查重）可用，**建单/指派/写正文一律 zentao_submit.py**。
- 不要把用户和开发的闲聊内容写进单子，只取与 bug 相关的事实。
