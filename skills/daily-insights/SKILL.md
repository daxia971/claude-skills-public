---
name: daily-insights
description: 维护并更新用户的「每日观点学堂」网站——妙搭托管的名人观点学习站（单页自包含 HTML，app_id app_xxxxxxxx）。收录 AI 大佬 / 财经投资人 / 励志名人的近期视频、演讲、访谈核心观点，首页按日期轮换"今日观点"和"每日学习"卡片。当用户说"更新观点站""观点学堂""刷新名人观点""往观点站加个人""加XX的观点"时触发。
---

# 每日观点学堂

## 资产位置

- 源码：`<工作目录>\内容创作\每日观点学堂\index.html`（单文件自包含）
- 妙搭 app_id：`app_xxxxxxxx`
- 发布命令：`cd "<工作目录>\内容创作\每日观点学堂" && lark-cli --profile personal apps +html-publish --app-id app_xxxxxxxx --path ./index.html --as user`

## 数据结构（都在 index.html 内嵌 script 里）

- `const UPDATED = "YYYY-MM-DD"` —— 数据更新日期，每次更新改它
- `const INSIGHTS = [...]` —— 观点数组，每条：
  `{category:"ai"|"finance"|"growth", person, personEn, role, title, source, date, url, points:[3-4条中文观点], quote, quoteEn}`
- `const LESSONS = [...]` —— 每日学习卡（学习方法/思维模型），一般不动，用户要求时增补
- 首页"今日观点"和"每日学习"按 `Math.floor(Date.now()/86400000) % 数组长度` 轮换，**天然每日变化，无需每天发布**；发布只在内容更新时做

## 更新流程（用户说"更新观点站"）

1. 派 2-3 个并行研究 agent（按 ai / finance / growth 分类），联网搜集各人物**近期**（以当天日期为准往前推 3-6 个月）公开视频/演讲/访谈的核心观点，返回上述 JSON 结构。要求真实可查证、附来源和日期，**绝不编造**；查不到近期的就标注实际日期。
2. 把新条目**追加**到 INSIGHTS（同一人同一场合的旧条目可替换），更新 UPDATED。
3. 重新发布（上面的命令），把返回的 `data.url` 报给用户。

## 加人物（用户说"加XX的观点"）

派一个 agent 按同样 JSON 结构调研该人物近期观点，判断 category，追加进 INSIGHTS 后重新发布。

## 现有人物名单（初版）

- ai：Sam Altman、Andrej Karpathy、黄仁勋、Demis Hassabis、李飞飞、Dario Amodei
- finance：巴菲特、段永平、霍华德·马克斯、达利欧
- growth：俞敏洪、董宇辉、罗振宇、樊登、出圈毕业演讲

## 注意

- 观点必须来自真实可查证的公开内容，宁缺毋滥；这是本技能的铁律
- 发布用 `--as user`；发布后链接可见范围问题参考 lark-apps 技能
- 若用户要"每天自动更新"，提醒：页面轮换是自动的；内容抓取自动化需另建定时任务，先征求确认
