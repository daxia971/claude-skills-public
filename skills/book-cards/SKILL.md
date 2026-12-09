---
name: book-cards
description: 把一本书生成大人版+儿童版的卡通知识卡片（自包含 HTML），用于分享传播和儿童读书启蒙。当用户说"把《XX》做成知识卡片"、"生成读书卡片"、"这本书做一版卡片给孩子看"、"书籍知识卡片"、"读书卡片HTML"时触发。
---

# book-cards 书籍知识卡片生成

把一本书生成一个自包含 HTML 页面，含「大人版（精华）」和「儿童版（图形+互动）」两版，可切换、可转发。

## 工作流

### 1. 确定书籍
- 拿到书名。若用户在微信读书里有这本书，可用 `weread-skills` 搜到 bookId。

### 2. 取金句（推荐，可选）
- 用 `weread-skills` 的 `/book/bestbookmarks`（热门划线）拿真实金句，增强可信度：
  ```bash
  curl -s -X POST "https://i.weread.qq.com/api/agent/gateway" \
    -H "Authorization: Bearer $WEREAD_API_KEY" -H "Content-Type: application/json" \
    -d '{"api_name":"/book/bestbookmarks","bookId":"<BOOKID>","skill_version":"1.0.3"}'
  ```
- 名著/公版书也可直接用公认的经典原句（判词、名句等）。

### 3. 生成卡片 HTML
- 参考 `template.html`（同目录）的样式骨架与结构，创作内容后填充。
- **大人版**（求精华）：一分钟读懂 → 关键概念/人物/家族 → 逻辑脉络 → 经典金句 → 现实启示。内容要密、要准、有洞见。
- **儿童版**（求生动）：大字 emoji 场景图 + 互动（点人物看简介、翻翻卡揭秘、选择题小问答）+ 通俗小故事 + 一个小道理。语言浅显、正向、适龄。
- 顶部用按钮切换两版；配色卡通、圆角卡片、手机友好；全部内联 CSS/JS，**单文件自包含**。
- 输出到 `reports/<书名>-知识卡片.html`（或用户指定路径，如 D:\Docs）。

### 4. 交付
- 告诉用户文件路径。
- 若在飞书 bridge 环境，可发到当前对话（**必须用 `--as bot`**，用户身份缺上传权限）：
  ```bash
  # 文件名不含目录、放到 cwd 后发送；路径参数只接受 cwd 相对路径
  lark-cli im +messages-send --as bot --chat-id <chat_id> --file "<书名>-知识卡片.html"
  ```

## 质量原则
- 知名书籍内容最佳；冷门书基于简介+划线+书评概括，主动说明深度有限。
- 儿童版"图片"用 emoji + CSS 图形 + 互动实现（自包含、可离线），不依赖外部图片。
- 引用金句注明来源（原著/微信读书热门划线）。

## 参考
- `template.html`：样式骨架与卡片结构
- `examples/`：《乌合之众》《红楼梦》两个成品范例
- 仓库：https://github.com/daxia971/book-cards
