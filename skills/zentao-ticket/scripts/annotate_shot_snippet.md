# 标注图注入片段（提单必用 · Playwright browser_evaluate 直接粘）

用途：给禅道单的界面截图注入「蓝色入口横幅 + 红框圈问题点 + 红底白字『现状/实际→建议/期望』标签」，让开发一眼看清"哪个入口、哪处问题、要改啥"。

## 用法三步
1. 把目标界面点开（列表/弹窗/抽屉/页签），用 `browser_evaluate` 粘下面的注入函数，改 `TARGET_SELECTOR`、`ENTRY`、`NOW`、`WANT` 四处。
2. `browser_take_screenshot`（scale=css）存到 `f:/test/bug-shots/an_<单号>.png`。
3. 走 zentao-ticket 的「每条Bug三步」：`--upload-image` 拿 FID → 拼 `<img width="1100">` 放正文**最上方** → `--update`。回读 `IMG_IN_STEPS:True` 即成。

## 注入函数（改 4 处大写占位）
```js
() => {
  document.querySelectorAll('.qa-anno').forEach(e=>e.remove());   // 先清旧标注（Vue 重渲染会掉，每次重打）
  // ① 定位目标元素：可用 querySelector，或按文本找（叶子精确匹配最稳）
  let el = document.querySelector('TARGET_SELECTOR');
  // 例：找弹窗/抽屉 —— document.querySelector('.el-dialog__body') || document.querySelector('.el-drawer__body')
  // 例：按表头文本找列 —— [...document.querySelectorAll('th,div,span')].find(x=>x.textContent.trim()==='操作')
  if(!el) return 'target not found';
  const r = el.getBoundingClientRect();
  // ② 红框
  const box=document.createElement('div'); box.className='qa-anno';
  box.style.cssText=`position:fixed;left:${r.left-4}px;top:${r.top-4}px;width:${r.width+8}px;height:${r.height+8}px;border:3px solid #e11d48;border-radius:8px;z-index:99999;box-shadow:0 0 0 2px #fff;pointer-events:none`;
  document.body.appendChild(box);
  // ③ 红底白字标签：两行写清 现状/实际 → 建议/期望（要说"改啥"）
  const lb=document.createElement('div'); lb.className='qa-anno';
  lb.innerHTML='✘ NOW<br />✔ WANT';   // NOW=现状/实际… ；WANT=建议/期望…（可用 <b> 加粗关键词）
  lb.style.cssText=`position:fixed;left:${r.left}px;top:${r.top+r.height+12}px;width:640px;background:#e11d48;color:#fff;font:600 15px system-ui;padding:10px 14px;border-radius:8px;z-index:100000;line-height:1.7`;
  document.body.appendChild(lb);
  // ④ 蓝色入口横幅（写清菜单路径）
  const bn=document.createElement('div'); bn.className='qa-anno'; bn.textContent='入口：ENTRY';
  bn.style.cssText='position:fixed;left:20px;top:12px;background:#1f6fd6;color:#fff;font:700 16px system-ui;padding:8px 14px;border-radius:8px;z-index:100001';
  document.body.appendChild(bn);
  return 'ok';
}
```

## 坑位（实测踩过）
- 标签放不下就把 `left/top` 挪到红框右侧或下方（`r.right+16` / `r.top+r.height+12`）、`width` 调宽。
- 自动滚动/轮播列表要**先冻结动画**再标注：注入 `*{animation:none!important;transition:none!important}` 的 style，隔 700ms 两次读同一元素 top 相等即已冻结。
- 弹窗是 dialog 还是 drawer 要试：`.el-dialog__body` / `.el-drawer__body` 二选一。
- 截完清标注：`document.querySelectorAll('.qa-anno').forEach(e=>e.remove())`，再去点别的。
- 图存 `f:/test/bug-shots/`（F盘允许根目录），别写 D 盘 scratchpad（上传会被拒）。

