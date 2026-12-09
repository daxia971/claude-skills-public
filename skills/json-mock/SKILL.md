---
name: json-mock
description: 接口 Mock 速搭 —— 给一段 JSON 或一组「字段:类型」，生成一个可分享的 Mock 展示链接（打开即看到这份 Mock 响应，只读视图），方便贴群/存档/评审。也能校验美化 JSON、按字段模板造 mock 数据。背后是纯静态站 daxia971/json-mock（把 JSON base64 编进 URL 的 #mock= hash）。当用户说"做个 mock 页""接口 mock""贴 json 生成 mock""mock 分享链接""造个 mock 接口数据""把这段 JSON 做成可分享的页"时触发。
---

# json-mock 接口 Mock 速搭

把一段 **JSON**（或一组**字段模板**）变成一个**可分享的 Mock 展示链接**——对方打开链接就看到这份
Mock 响应（高亮、只读视图），适合贴群、存档、接口评审。

> 边界（诚实说明）：公开静态页**无法提供真实可请求的 HTTP Mock 接口**。本工具做的是「把 JSON 编码进链接」
> 的**展示页**——分享的是「看这份响应长啥样」，不是一个能被代码 GET/POST 的 endpoint。要真实可请求的
> mock server，用本地工具（如 json-server / mockoon）。

## 关键坐标
- 站点：`https://daxia971.github.io/json-mock/`（GitHub `daxia971/json-mock`，本地 `F:\test\json-mock\index.html`）
- 分享链接格式：`https://daxia971.github.io/json-mock/#mock=<base64(UTF-8 JSON)>`
- 打开带 `#mock=` 的链接 = 只读 Mock 视图；不带 = 编辑器。

## 两种用法

### A. 用户自己在网页上操作（把链接给他）
直接发站点链接，让他贴 JSON → 点「🔗 生成分享链接」。适合他要反复改的场景。

### B. 我（Claude）直接把分享链接算好发给他（推荐，省事）
用户在飞书给 **JSON** 或 **字段描述**，我生成 JSON 再算出分享链接直接回发：

1. **拿到/造出 JSON**：
   - 用户给了 JSON → 校验、按需美化。
   - 用户给「字段:类型」或自然语言描述 → 我造一份合理的 mock JSON（类型可含 int/float/string/bool/date/phone/name/id/array/object/嵌套）。造的是**假数据**，别编成真实个人信息。
2. **算分享链接**（base64 必须按 UTF-8，和站点解码方式一致 `decodeURIComponent(escape(atob(x)))`）。用 python 最稳（不要用 node，会被 DLP 加密）：
   ```bash
   python -c "import base64,json,sys; d=json.load(open('mock.json',encoding='utf-8')); print('https://daxia971.github.io/json-mock/#mock='+base64.b64encode(json.dumps(d,ensure_ascii=False,separators=(',',':')).encode('utf-8')).decode())"
   ```
   （或把 JSON 直接内联进 python 字符串。注意 `ensure_ascii=False` + UTF-8，才能和站点 `atob`→`escape`→`decodeURIComponent` 正确还原中文。）
3. **回发**：把分享链接给用户（说明"打开即只读 Mock 视图"），需要的话把 JSON 也贴上。
4. 想验证链接能正常还原：可起本地服务用 Playwright 打开该 `#mock=` 链接、确认渲染出 JSON 再发（可选）。

## 注意
- 链接把整份 JSON 编进 URL，**数据大了 URL 会很长**；几十 KB 以内没问题，别塞大文件。
- 编码进 URL 的内容对拿到链接的人**可见**，别放真实密钥/隐私数据。
- 造 mock 数据用假值；涉及手机号/身份证等用明显假的、格式对但非真实。
- 站点是纯前端零依赖；更新站点走 [[github-push-setup]] 推 `daxia971/json-mock`。
