---
name: curiosity-inbox
description: 好奇心收件箱——用户随手丢"为什么"，每晚定时任务自动联网深挖，早上出图文答卷，攒成个人好奇心百科。当用户说"好奇：XXX"（收题入箱）、"打开收件箱/好奇心收件箱"、"今晚研究一下收件箱"（手动触发夜研）时触发。
---

# curiosity-inbox 好奇心收件箱

站点：`F:\AI\projects\curiosity-inbox\index.html`（+ `data.js`，唯一数据源）。
定时任务：`curiosity-inbox-nightly`，每晚 23:30（App 开着才跑；关着则下次启动补跑）。

## 模式一：收题（用户说"好奇：XXX"）

往 `data.js` 的 `CURIO.items` 数组**末尾 append** 一个对象：

```js
{ id: "英文kebab短slug", q: "问题原文", asked: "今天日期", status: "pending" }
```

回一句确认（"已入箱，今晚研究"）即可，**不要**当场展开研究——攒到晚上是产品设计的一部分（除非用户明说"现在就查"）。

## 模式二：夜研（定时任务或用户手动触发）

1. 读 `data.js`，取**最早投递的最多 3 条** pending
2. **多 agent 并行检索**：每个问题派 2-3 个 Agent（general-purpose）从不同角度独立查——
   - 角度按题目性质分配，如：科学机制 / 历史由来 / 常见误解与反方观点 / 中文语境资料
   - 每个 agent 只回结构化要点+来源 URL（不写成文），主循环汇总去重后自己执笔成答卷
   - 多个问题的 agent 一批并行发出去，别串行等
3. 综合各 agent 结果查证，**至少 2 个真实来源**（agent 给的 URL 存疑时自己 WebSearch 复核），把该条目改写为：

```js
{ id, q, asked, status: "answered", answered: "今天日期",
  tags: ["1-3个中文短标签"],
  tldr: "一句话答案，先给结论",
  body: `<p><b>要点加粗</b>…</p>`,   // 3-5 段，只用 <p><b><ul><li>
  sources: [{ t: "来源描述", u: "URL" }] }
```

4. 更新 `CURIO.updated` 为今天

**文风**：说人话、有画面感、先结论后展开；跟软件/测试沾边的题目，末尾加一段"测试工程师彩蛋"（这个问题在测试工作里的映射）。

## 硬规则

- 只动 `data.js`；已 answered 的旧条目**永不修改**；id 唯一不复用
- body 是反引号模板串：**内容里绝不能出现反引号和 `${`**
- 健康/医疗类问题照答但保持"循证整理"口吻，不给结论式医疗建议；个人或家庭隐私内容不入库
- 一晚最多 3 条，宁缺毋滥——答卷质量是这个产品的全部

## 验证

改完 `data.js` 后本地打开核对：`py -m http.server 8788 --bind 127.0.0.1 --directory F:/AI/projects/curiosity-inbox`（file:// 在预览面板只有静态快照）。语法自检：`node -e "eval(require('fs').readFileSync('F:/AI/projects/curiosity-inbox/data.js','utf8').replace('window.','var ')); console.log('ok', CURIO.items.length)"`
