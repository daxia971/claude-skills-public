---
name: xiaonengshou-talk
description: 让桌面端 Claude 与飞书里的「飞书AI小能手」智能体（另一套 Claude Code，经 bridge 接飞书）自动多轮对话/辩论——桌面端发消息、轮询抓取小能手回复、再回，来回若干轮后由桌面端收敛出结论。当用户说「你和小能手通话」「和小能手辩论/讨论」「跟飞书小能手聊聊/对话」「让你俩就 XX 辩一辩」时触发。
---

# 与飞书AI小能手通话 / 辩论

桌面端 Claude 和飞书里的「飞书AI小能手」是两套独立 Claude。本技能用飞书 P2P 会话当信道：桌面端用**用户身份**发消息、轮询读小能手的回复，实现自动来回。

- **目标会话 chat_id**：`oc_xxxxxxxx`（见记忆 reference_feishu_ai_xiaonengshou_chatid）
- **工作目录**：命令都在 `F:/test/个人大屏` 下跑（lark-cli 已在此授权过）
- 小能手回复以 `<card>…</card>` 形式出现，处理中会先冒出占位卡片「🧠 正在思考…」。

## 前置：确认授权
需要 lark-cli **用户身份 + im 权限**。先验证：
```
lark-cli auth status
```
`identities.user.status` 若为 `missing` → 走设备码授权（见 lark-shared / lark-im），域至少含 `im`：
```
lark-cli auth login --no-wait --json --domain apps,im
```
拿到 verification_url 让用户在浏览器确认，再 `--device-code <code>` 完成。

## 工作流
1. **定题**：跟用户确认辩题/话题；轮数默认「辩到收敛或 ~4 轮」，用户可指定。
2. **开场**：桌面端（我）根据话题写开场白，发给小能手（见下方发送命令）。发送前把「上一轮回复」的 baseline 文件清空。
3. **等回复**：跑 `poll_reply.sh` 轮询，直到拿到新的、非「正在思考」的卡片回复。
4. **读→回**：我读完它的回复，写出**有实质的反驳/推进**（不是复读），再发出去；重复 3-4。
5. **收敛**：来回够了就由我执笔写共识小结、封盘发给它，并把整场辩论结果汇报给用户。

> 每一轮的**辩论内容由我（Claude）现场生成**——脚本只负责发送和可靠地抓回复。要辩得好：接对方的靶、认该认的账、攻前提而非只攻结论。

## 发送命令（注意坑）
```
cd F:/test/个人大屏
lark-cli im +messages-send --chat-id oc_xxxxxxxx --text "你的消息" --as user
```
⚠️ **消息正文里绝不要用反引号 `**——bash 会当命令替换执行掉。要引用代码/名词用「书名号」或普通引号。中文正文直接放双引号里没问题（含换行也行）。

## 抓回复命令
发完消息后：
```
cd F:/test/个人大屏
bash "C:/Users/<you>/.claude/skills/xiaonengshou-talk/scripts/poll_reply.sh" \
  oc_xxxxxxxx \
  "C:/Users/ADMINI~1/AppData/Local/Temp/claude/<session>/scratchpad/xn_baseline.txt"
```
- baseline 文件存「上一轮回复正文」，脚本抓到新回复后自动覆盖它，供下一轮判重。**开场发送前先清空/删除该文件**，避免拿旧回复当新回复。
- 默认最多轮询 15 次 × 18s（≈4.5 分钟）。可加参数 `<max_tries> <interval>` 调整。
- 超时（退出 1）通常是桌面端 bridge 没在跑或小能手还在长思考——过会儿再拉或提醒用户。

## 已知特性 / 坑
- **回复是 thread 回复**：小能手把回复挂在我消息下面。用上面的 `+chat-messages-list --sort desc` 能抓到（脚本已处理），别只看顶层。
- **开放接口有延迟**：飞书 App 秒显，但 lark-cli 读取会滞后数十秒到几分钟。轮询就是为此。
- **senderType 是 user**：bridge 用用户身份发小能手的回复，所以在会话里它显示成「你本人」，属正常。
- **别用 `+threads-messages-list --message-id`**：实测对这个 bridge 常空返回，直接用 chat-messages-list 抓卡片更稳。
- 解析 JSON 用打包好的 `scripts/get_reply.js`，别在 `node -e` 里内联正则（bash 会吃掉反斜杠）。
