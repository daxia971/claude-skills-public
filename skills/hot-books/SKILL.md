---
name: hot-books
description: 热门书单·精华阅读工具——按分类（理财/健康/职场/女性家庭/朝代历史）从微信读书拉热门榜单（在读人数=热度），每类Top20一页，含简介+核心论点+核心价值+热门划线+Claude按语，每日更新带↑↓新上榜变化标记。当用户说"更新热门书单""刷新书单""热门书单""打开书单""书单加个分类"时触发。
---

# hot-books — 热门书单·精华阅读

代码与数据在 `F:\AI\projects\hot-books\`：

```
fetch_dangdang.py  ★主数据管道：当当近7日分类畅销榜→清洗去重→每类Top20（热度=评论数）
fetch_books.py     备用管道：微信读书网关版（含热门划线；key 被封时不可用，见下）
build.py           合并 books.json + essence_*.json → 注入 template.html → index.html
template.html      前端模板（勿直接改 index.html，会被覆盖）
data/books.json    榜单主数据
data/essence_<分类>.json  精华内容 {bookId:{intro,oneLiner,corePoints,coreValue,myTake,quotes,author?,fixTitle?}}
data/history/<日期>.json  每日榜单快照（算↑↓变化用）
index.html         最终产物，浏览器直接打开
```

## 每日更新流程（用户说"更新热门书单"）

1. `python F:\AI\projects\hot-books\fetch_dangdang.py`（秒级完成，熔断保护：抓不够不落盘）
2. `python F:\AI\projects\hot-books\enrich_weread.py`（可选但推荐）：按书名匹配微信读书，回填真实热门划线+阅读链接+评分；约200次调用1秒/次，403自动停且保留已回填部分
   - 微信读书坑：key 曾因连续500+次调用被封403约1.5小时（2026-11-24，自动恢复）；不要用 curl 发中文 JSON（编码坏→空结果）；回包带 `upgrade_info` 要先升级技能版本（VER 常量同步改）
   - 备用全量管道 `fetch_books.py`（纯微信读书版，含小说过滤）
3. **只为新上榜的书补写精华**：对比 `data/books.json` 里 `delta == 'new'`（或 essence 文件中缺失 bookId）的书，按分类派 agent 补写到对应 `essence_<分类>.json`（已有的书绝不重写，省 token）
   - 精华格式：`oneLiner` 一句话点评（≤30字）、`corePoints` 核心论点3-5条（每条40-80字，讲清主张而非目录）、`coreValue` 核心价值2-3条（读者能带走什么）、`myTake` 我的理解/按语（100-150字，可质疑可延伸，有独立观点不吹捧）
4. `python F:\AI\projects\hot-books\build.py` 重新生成 index.html
5. 浏览器打开 `F:\AI\projects\hot-books\index.html` 验证后告知用户（本地预览可用 `python -m http.server 8766 --directory F:/AI/projects/hot-books`，launch.json 已配 hot-books）
6. **同步发布妙搭在线版**（2026-11-25 起，已挂到用户大屏 read 分类）：
   `cd F:/AI/projects/hot-books && lark-cli --profile personal apps +html-publish --app-id app_xxxxxxxx --path ./index.html --as user`
   在线地址 https://<tenant>.feishuapp.com/app/app_xxxxxxxx ；大屏磁贴 id=hotbooks，地址不变不用动大屏

## 加分类 / 调关键词

改 `fetch_books.py` 顶部 `CATEGORIES` 字典（分类名→关键词列表），模板的 `CAT_DESC` 可选补一句分类描述；首次新增分类需为全部 20 本写精华。

## 注意

- 热度口径 = 微信读书搜索回包 `readingCount`（在读人数），搜索回包里评分常为 None，评分从 `/book/info` 补
- 排名变化对比的是 `data/history/` 里最近一个非当天快照；同一天重跑会覆盖当天快照、不影响对比基准
- API Key 用环境变量 `WEREAD_API_KEY`
- 产物是本地单文件，如要发布到妙搭/对外，先问用户确认
