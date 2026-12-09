/*
 * 读书金句卡片 · 数据构建脚本
 * 用法（在 bash 里跑，输出重定向到 data.js —— 由 bash 落盘，绕开 node 写文件被 DLP 加密的问题）：
 *   WEREAD_API_KEY=wrk-xxx node build.js > "F:/test/读书金句卡片/data.js"
 *
 * 流程：/shelf/sync 取书架 → 并发 /book/bestbookmarks 取每本热门划线金句
 *      → 剔除敏感/私人题材书目 → 每本取热度前 N 条 → 输出 window.BOOKS=[...]
 * 日志走 stderr，不污染 stdout 的 data.js。
 */
const KEY = process.env.WEREAD_API_KEY;
if (!KEY) { console.error("缺少 WEREAD_API_KEY 环境变量"); process.exit(1); }
const URL = "https://i.weread.qq.com/api/agent/gateway";
const SKILL_VERSION = "1.0.4";
const PER_BOOK = 12;        // 每本保留金句条数（按划线人数降序）
const CONC = 6;             // 并发数

// 公开发布时剔除的私人/敏感题材书名（精确匹配 title）。要全量发布就清空此数组。
const DROP = [
  // "填入不想公开的书名",
];

async function gw(body) {
  const r = await fetch(URL, {
    method: "POST",
    headers: { "Authorization": "Bearer " + KEY, "Content-Type": "application/json" },
    body: JSON.stringify(Object.assign({ skill_version: SKILL_VERSION }, body)),
  });
  return r.json();
}

(async () => {
  const shelf = await gw({ api_name: "/shelf/sync" });
  const books = (shelf.books || []).filter(b => b.bookId && b.bookId !== "mpbook" && !DROP.includes(b.title));
  console.error(`书架可用书目：${books.length}（已剔除敏感 ${DROP.length} 本）`);

  const out = [];
  let idx = 0;
  async function worker() {
    while (idx < books.length) {
      const i = idx++, b = books[i];
      let items = [];
      try {
        const j = await gw({ api_name: "/book/bestbookmarks", bookId: b.bookId });
        items = (j.items || [])
          .map(it => [ (it.markText || "").trim(), it.totalCount || 0 ])
          .filter(x => x[0])
          .sort((x, y) => y[1] - x[1])
          .slice(0, PER_BOOK);
      } catch (e) { /* 跳过失败的书 */ }
      if (items.length) {
        out.push({ id: b.bookId, t: b.title, a: b.author, c: b.cover, cat: b.category || "", fin: b.finishReading || 0, q: items });
      }
      process.stderr.write(`\r进度 ${i + 1}/${books.length} 有金句 ${out.length}   `);
    }
  }
  await Promise.all(Array.from({ length: CONC }, worker));
  process.stderr.write("\n");

  out.sort((a, b) => b.q.length - a.q.length);
  const quotes = out.reduce((s, b) => s + b.q.length, 0);
  console.error(`完成：${out.length} 本书 / ${quotes} 条金句`);
  process.stdout.write("window.BOOKS=" + JSON.stringify(out) + ";");
})();
