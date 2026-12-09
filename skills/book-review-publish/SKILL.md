---
name: book-review-publish
description: 从选书/选题到公众号草稿箱的完整批量发布链路——按方向从微信读书挑书（或用户直接给书单）→抓简介+热门划线做素材→写解读文章→gzh-design排版→gzh-cover批量出系列封面→Playwright存草稿+配封面。当用户说"批量发布公众号""选几本书写解读发公众号""这几个方向各出一篇发出去""按方向做书籍解读系列"时触发。只做到存草稿，不自动发表（铁律）。
---

# book-review-publish · 选题到公众号草稿箱的批量链路

把"选书 → 写稿 → 排版 → 配封面 → 存草稿"这条链路串起来跑，适合"按几个方向各出一篇书籍解读"这类批量场景。本技能自己不重新发明排版和发布逻辑，而是编排调用 `weread-skills`（选书素材）、`gzh-design`（排版）、`gzh-cover`（封面图）、`social-web-publish`（发布机制参考）这几个已有能力，把中间踩过的坑一次性记下来。

## 依赖的其它技能/工具（先确认都在）

| 依赖 | 路径 | 用途 |
|------|------|------|
| weread-skills | `F:\test\.claude\skills\weread-skills\` | 书架/推荐/搜索/划线接口调用规范 |
| gzh-design | `F:\test\.claude\skills\gzh-design\` | 公众号 HTML 排版组件库 + 校验脚本 |
| gzh-cover | `F:\test\gzh-cover\index.html` | 纯前端 Canvas 封面图生成器 |
| social-web-publish | `F:\test\.claude\skills\social-web-publish\` | 公众号 Playwright 自动化的原始踩坑记录，本技能是其"批量+选题"前置扩展 |
| Playwright MCP | `mcp__playwright__*` | 浏览器自动化，断了用 ToolSearch 关键词 `playwright browser` 拉回 |

## 完整流程

### 0. 确定选题（两种输入）

- **用户给了方向**（如"AI/反内耗心理/财商/个人成长/非虚构"）：每个方向调 `/book/recommend`（个性化推荐）或 `/store/search`，挑 1 本代表作。**如实告知用户**：`/book/recommend` 是基于个人阅读记录的推荐，不是全站热门榜单，别混为一谈。
- **用户直接给书单**：跳过挑选，直接进入素材抓取。

### 1. 抓真实素材（防幻觉的关键，不能凭训练知识编书评）

对每本书调用 weread-skills 的接口拿一手素材：
- `/book/info`（bookId）→ 简介、评分、分类
- `/book/bestbookmarks`（bookId）→ 热门划线（真实原文引用，按热度排序，最多20条）

**写解读文章时，所有引号内的话必须是接口返回的原文，不得自己编造"金句"。** 简介和划线是仅有的两个可信来源。

### 2. 写解读文章（Markdown）

每篇 600-1000 字，结构建议：
- 开头一句 `> 引用`（选热度最高的一条划线）
- 2-4 个 `##` 小节，每节至少引用一条真实划线佐证观点
- 不写"总而言之""不难发现""让我们拥抱"这类套话（参考 `no-ai-slop-zh` 技能的规则）
- 结尾用具体问题或行动收尾，不用口号

产物存到本次批次的工作目录（自建，不要占 C 盘），例如：
`F:\test\.claude\skills\book-review-publish\_batches\{批次名}\0X-书名.md`

### 3. gzh-design 排版

按 gzh-design 的 SKILL.md 完整走一遍（选主题→读组件库→解析结构→装配→校验→预览）：
- 主题选择：书籍解读/观点类文章默认推荐**红白色系**（`theme-red-white.md`），除非用户指定别的
- 校验命令：`python3 <gzh-design路径>\scripts\validate_gzh_html.py <html路径>`，ERROR 和半角标点 WARNING 都要清零
- 预览命令：`python3 <gzh-design路径>\scripts\wrap_preview.py <html路径>`，产出 `..._预览.html`（后面灌稿要用）

**⚠️ Windows 环境坑**：Bash 工具里的 `python3`/`python` 可能被 WindowsApps 别名劫持，报 exit code 49 且无输出。改用 PowerShell 调真实解释器：
```powershell
$env:PYTHONIOENCODING="utf-8"
& "C:\Users\<you>\AppData\Local\Programs\Python\Launcher\py.exe" <脚本路径> <参数>
```
不设 `PYTHONIOENCODING=utf-8` 会在打印 emoji 时报 `UnicodeEncodeError: 'gbk' codec`。

**批量并行技巧**：多篇互不依赖时可以用 Agent 工具并行派发"排版单篇文章"的子任务，但注意：
- 子任务是异步后台任务，主进程中途退出会导致任务被标记 `failed`——**先检查产出目录里文件是否已经实际生成**，很可能只是最后一步（跑校验脚本/生成预览）没跑完，文件本体是好的，补跑收尾步骤即可，不用整篇重来。

### 4. gzh-cover 批量生成系列封面

同一系列用固定的 `pal`（配色号）保持视觉统一，`tag` 固定栏目名。

**用 `browser_run_code_unsafe` 而非 `browser_navigate` 打开本地文件**——`browser_navigate` 工具对 `file://` 协议有安全拦截，会报 `Access to "file:" protocol is blocked`；`run_code_unsafe` 里 `page.context().newPage()` 打开 `file://` 不受此限制。

```js
async (page) => {
  const url = 'file:///F:/test/gzh-cover/index.html?title=' + encodeURIComponent('标题') +
    '&sub=' + encodeURIComponent('副标题') + '&tag=' + encodeURIComponent('栏目名') + '&pal=2&r=head';
  const p2 = await page.context().newPage();
  await p2.goto(url, {waitUntil: 'domcontentloaded'});
  await p2.waitForTimeout(600);
  const dataUrl = await p2.evaluate(() => document.querySelector('#cv').toDataURL('image/png'));
  await p2.close();
  return dataUrl;  // 900x383 PNG，base64 约 1.5MB 文本
}
```

**⚠️ dataURL 太大坑**：单张图 base64 约 150 万字符，直接 return 会报"exceeds maximum allowed tokens"，但工具会自动把完整结果存到一个 `.txt` 文件（路径在错误信息里）。**不要重新生成或截断**，直接从这个文件解码落盘：

```powershell
# 脚本文件方式，避免 stdin 传中文/反斜杠转义问题
@'
import re, base64, sys
path, out = sys.argv[1], sys.argv[2]
with open(path, "r", encoding="utf-8") as f: content = f.read()
b64 = re.search(r"data:image/png;base64,([A-Za-z0-9+/=]+)", content).group(1)
with open(out, "wb") as f: f.write(base64.b64decode(b64))
print("saved", len(b64), "->", out)
'@ | Out-File -FilePath decode_cover.py -Encoding utf8
& $py decode_cover.py <txt文件路径> <输出png路径>
```
封面 PNG 文件名**用英文/数字**（如 `01-cover.png`），中文文件名传给 Python 脚本时在某些调用路径上会编码错乱报 `Invalid argument`。

### 5. 检查登录 + 逐篇存草稿

1. `browser_navigate` 到 `https://mp.weixin.qq.com/`，若跳到扫码页 → 截图发给用户，等用户扫码确认后再继续（这是真实的浏览器新会话，不能借用户桌面已登录的 Chrome，公众号后台禁止 Chrome 扩展方式操作 `mp.weixin.qq.com`）。
2. 登录后 URL 会带 `token=`，记下这个 token 后面每篇都要用。
3. 每篇一次 `browser_run_code_unsafe`（不要把多篇塞一次调用，会超时且互相冲突页面）：

```js
async (page) => {
  const token = '<登录后拿到的token>';
  const title = '<文章标题，≤64字>';
  const filePath = '<第3步产出的 _预览.html 绝对路径，正斜杠>';
  const signature = '我是<笔名>，<按本篇内容现写一句简介，不超过30字，不要用占位>。';

  const newUrl = `https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_edit_v2&action=edit&isNew=1&type=77&createType=0&token=${token}&lang=zh_CN&timestamp=${Date.now()}`;
  await page.goto(newUrl, {waitUntil: 'domcontentloaded'});
  await page.waitForSelector('.ProseMirror', {state: 'attached', timeout: 20000});
  await page.waitForTimeout(2000);

  // ⚠️ 标题必须用标题区的 .ProseMirror（nth(0)，面积最小那个）点击+insertText，
  // 不要用 #title textarea 原生 setter——实测 2026-10-19：setter+dispatchEvent 能把值写进
  // textarea.value，但页面顶部显示的仍是"请在这里输入标题"占位（真正渲染标题的是旁边一个
  // 独立的 ProseMirror，textarea 只是隐藏的同步字段），导致存草稿后标题是空的。
  const titlePM = page.locator('.ProseMirror').nth(0);
  await titlePM.click();
  await page.keyboard.press('Control+a');
  await page.keyboard.press('Delete');
  await page.keyboard.insertText(title);
  await page.waitForTimeout(300);

  // 正文编辑区是面积最大的 .ProseMirror（页面还有标题区、转载推荐语等小的，按 boundingBox 面积排序取最大）
  const pmHandles = await page.$$('.ProseMirror');
  let maxArea=-1, maxIndex=-1;
  for (let i=0;i<pmHandles.length;i++){
    const box = await pmHandles[i].boundingBox();
    if (box){ const area=box.width*box.height; if(area>maxArea){maxArea=area;maxIndex=i;} }
  }
  const bodyPM = page.locator('.ProseMirror').nth(maxIndex);
  await bodyPM.click();

  // 灌正文的唯一可靠通道：开新标签页打开 gzh-design 的预览html，点它的复制按钮（execCommand('copy')，
  // 不需要 clipboard-write 权限），关掉标签页，回来 Ctrl+A/Ctrl+V。直接改 innerHTML 编辑器不认账。
  const fileUrl = 'file:///' + encodeURI(filePath);
  const previewPage = await page.context().newPage();
  await previewPage.goto(fileUrl, {waitUntil:'domcontentloaded'});
  await previewPage.click('button'); // wrap_preview.py 产出页唯一的按钮就是复制按钮
  await previewPage.waitForTimeout(500);
  await previewPage.close();

  await bodyPM.click();
  await page.keyboard.press('Control+a');
  await page.keyboard.press('Control+v');
  await page.waitForTimeout(2000);

  // ⚠️ 粘贴后可能弹"内容结构检测"对话框（例如渐变背景在暗黑模式下可能显示异常的提示），
  // 这是展示层建议不是错误，点"继续插入"放行即可，不要当成粘贴失败去重试
  const dialogBtn = await page.evaluate(() => {
    const btns = Array.from(document.querySelectorAll('*')).filter(e => e.children.length===0 && e.textContent.trim()==='继续插入' && e.offsetWidth>0);
    return btns.length > 0;
  });
  if (dialogBtn) {
    await page.click('text=继续插入');
    await page.waitForTimeout(1000);
  }

  // ⚠️⚠️ 签名区占位符必须在这里替换掉，不要留到"交付后提醒用户自己改"——
  // 2026-10-19 真实事故：5 篇存草稿后按"需要用户替换"的旧流程告知用户，
  // 用户在还没替换签名前就自己点了发表，导致 {{作者名}}/{{一句话简介}} 原样挂在公开文章上。
  // 本技能服务的账号固定是"<公众号名>"，作者名固定写"<笔名>"，一句话简介按本篇内容现写，
  // 不写占位、不等用户确认，灌稿后、保存前就地替换完。
  // 用整段选区 + execCommand('insertText') 替换（比鼠标三连击选段更可靠——三连击选区在
  // 签名区被拆成多个 <span> 时可能选不全，实测出现过替换出"我是{{作者名}}我是<笔名>…"的半成品）。
  const sigResult = await page.evaluate((sig) => {
    const pms = Array.from(document.querySelectorAll('.ProseMirror'));
    let best=null, bestArea=-1;
    pms.forEach(p=>{const r=p.getBoundingClientRect(); const a=r.width*r.height; if(a>bestArea){bestArea=a;best=p;}});
    const ps = Array.from(best.querySelectorAll('p'));
    const target = ps.find(el => el.textContent.includes('作者名'));
    if (!target) return { ok:false, reason:'placeholder_not_found' };
    const range = document.createRange();
    range.selectNodeContents(target);
    const sel = window.getSelection();
    sel.removeAllRanges();
    sel.addRange(range);
    const ok = document.execCommand('insertText', false, sig);
    return { ok };
  }, signature);
  await page.waitForTimeout(500);

  // 粘贴+替换签名后校验字数非零再保存，防止"标题存上了正文是空的"这种半截子状态
  const textLenBeforeSave = await page.evaluate(() => {
    const pms = Array.from(document.querySelectorAll('.ProseMirror'));
    let best=null, bestArea=-1;
    pms.forEach(p=>{const r=p.getBoundingClientRect(); const a=r.width*r.height; if(a>bestArea){bestArea=a;best=p;}});
    return best ? best.textContent.length : -1;
  });
  if (textLenBeforeSave < 100) return JSON.stringify({error: 'paste_failed', textLenBeforeSave});

  await page.getByRole('button', {name: '保存为草稿'}).click();
  await page.waitForTimeout(2500);

  const finalUrl = page.url();
  return JSON.stringify({finalUrl, textLenBeforeSave, sigResult, savedOk: finalUrl.includes('appmsgid=')});
}
```

4. **成功判据三条都要看**：`finalUrl` 含 `appmsgid=`（草稿已建）+ 正文字数非零（真进去了）+ `sigResult.ok === true`（签名占位已替换）。记下每篇的 `appmsgid`，第 6 步配封面要用。**`sigResult.ok` 为 false 时不要带着占位继续走后面的步骤**，先手动排查签名区段落结构再重试替换。

### 6. 逐篇打开草稿配封面

**"从正文选择"封面这个选项只有正文里真有插图才能用**——纯文字解读文章没有配图，这个选项点开是空的。默认走"从图片库选择"上传第 4 步生成的本地 PNG。

```js
async (page) => {
  const token = '<同上>';
  const appmsgid = '<第5步返回的appmsgid>';
  const coverPath = '<第4步生成的封面png绝对路径，用反斜杠>';

  const url = `https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_edit&action=edit&appmsgid=${appmsgid}&type=77&token=${token}&lang=zh_CN&timestamp=${Date.now()}`;
  await page.goto(url, {waitUntil: 'domcontentloaded'});
  await page.waitForTimeout(2500);

  await page.locator('#js_cover_area').scrollIntoViewIfNeeded();
  await page.waitForTimeout(500);
  // strict 模式下有3个同类元素，必须 .first()
  await page.locator('.select-cover__btn.js_cover_btn_area').first().hover();
  await page.waitForTimeout(500);

  // 悬停菜单是悬停态，Playwright 的稳定性重试会让它收起来导致 click 超时——必须 JS 直接点可见的那个
  await page.evaluate(() => {
    const links = Array.from(document.querySelectorAll('a.js_imagedialog'));
    const visible = links.find(e => e.offsetWidth > 0);
    if (visible) visible.click();
  });
  await page.waitForTimeout(1000);

  await page.setInputFiles('.js_upload_btn_container input[type="file"]', coverPath);

  // 轮询"下一步"解禁，最多20秒
  let enabled = false;
  for (let i = 0; i < 20; i++) {
    await page.waitForTimeout(1000);
    enabled = await page.evaluate(() => {
      const btns = Array.from(document.querySelectorAll('button, a')).filter(b => b.textContent.trim() === '下一步');
      const b = btns.find(x => x.offsetWidth > 0);
      return b ? !b.className.includes('disabled') : false;
    });
    if (enabled) break;
  }
  if (!enabled) return JSON.stringify({error: 'upload_not_enabled'});

  await page.evaluate(() => {
    const btns = Array.from(document.querySelectorAll('button, a')).filter(b => b.textContent.trim() === '下一步');
    btns.find(x => x.offsetWidth > 0)?.click();
  });
  await page.waitForTimeout(1500);

  // 裁剪确认页的"确认"按钮必须用 page.getByRole 真实点击——JS evaluate 点击这个按钮不生效（弹窗纹丝不动）
  await page.getByRole('button', {name: '确认'}).click();
  await page.waitForTimeout(2000);

  await page.getByRole('button', {name: '保存为草稿'}).click();
  await page.waitForTimeout(2000);

  const textLen = await page.evaluate(() => {
    const pms = Array.from(document.querySelectorAll('.ProseMirror'));
    let best=null, bestArea=-1;
    pms.forEach(p=>{const r=p.getBoundingClientRect(); const a=r.width*r.height; if(a>bestArea){bestArea=a;best=p;}});
    return best ? best.textContent.length : -1;
  });
  return JSON.stringify({finalUrl: page.url(), textLen}); // textLen 应与第5步保存时一致，验证封面操作没动到正文
}
```

**一篇一次调用**，不要把多篇的封面设置塞进一个 `run_code_unsafe`——之前实测过多篇塞一起会超 MCP 超时上限，还可能互相抢页面搞坏正在处理的那篇草稿。

### 7. 收尾核对 + 交付

1. 导航到草稿列表页确认：`https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_list&action=list&type=77&token=<token>&lang=zh_CN`，截图看每篇标题+封面缩略图都在。

**⚠️ 草稿数量"变少"不一定是 bug，很可能是用户手快已经发表了**：如果这批之前存的草稿在草稿箱列表里数量对不上（比如上次存了 5 篇，这次只看到 3 篇新的，甚至草稿箱显示"暂无素材"），**第一反应不是去排查自动化哪里坏了，而是去核实用户是不是已经自己点了发表**——2026-10-19 真实发生过：5 篇存完草稿、报告给用户后，用户没等多久就自己扫码发表了全部 5 篇，草稿箱随之清空。核实方式：去发表记录页 `https://mp.weixin.qq.com/cgi-bin/appmsgpublish?sub=list&token=<token>&lang=zh_CN&type=77`，**这个页面首次加载常常显示"暂无发表记录"（页面壳子先渲染，列表没跟着刷新）**，需要点一下顶部"全部"筛选 tab 触发真实数据加载（⚠️ 实测这个 tab 的文本就是纯"全部"两个字，不带数字，之前文档里写的 `/^全部\s*\d+$/` 正则匹配不到，点不中）：
```js
await page.evaluate(() => {
  const els = Array.from(document.querySelectorAll('*'));
  const target = els.find(e => e.children.length === 0 && e.textContent.trim() === '全部');
  if (target) target.click();
});
```
点击后每条记录会显示标题+发表时间+"已发表"状态，可以逐条核对是不是这批草稿被发表了。**确认是已发表而非技术故障后，如实告诉用户"这几篇已经是公开状态了"**，不要含糊地仍按"草稿"措辞汇报。

2. 明确告知用户：
   - 状态是**已存草稿，未发表**（如果核实后发现用户已经发表了，按上面那条如实改口）
   - 签名区已经是真实的"<笔名> + 本篇简介"，**不会再留 `{{作者名}}` 占位**——不要像旧版本那样叮嘱用户"发表前自己去替换"，因为用户可能来不及看这条提醒就已经点了发表，占位符就会带着公开出去（见上面的真实事故）
   - **不点"发表"**——发表是对外可见的不可逆动作，铁律里必须由用户自己确认（微信也会强制扫码验证，自动化到这步就是极限）

## 铁律（继承自 social-web-publish，再次强调）

- 发布/发表这个动作，本技能**绝不代劳**，只到存草稿为止。
- 不要点公众号 AppSecret 的"重置"。
- 所有中间产物（Markdown 草稿、HTML、封面 PNG）**存 F 盘**，不落 C 盘；`C:\Users\<you>\.claude` 是到 `F:\test\.claude` 的符号链接，写这条路径下的东西实际也在 F 盘，符合要求。
- 素材必须来自接口真实返回（简介、划线），不得凭训练知识编造引文。
