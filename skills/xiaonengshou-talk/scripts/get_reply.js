// 从 lark-cli im +chat-messages-list 的 JSON 里取「小能手」最新一条真实回复。
// 小能手的回复都是 <card>…</card> 格式；处理中会先出现占位卡片 "🧠 正在思考…"。
// 用法: node get_reply.js <chatMessagesJson> [baselineFile]
//   - 打印 "PENDING"            => 还没有新回复（仍在思考 / 仍是上一轮那条）
//   - 打印 "REPLY\n<正文>"      => 拿到本轮新回复
const fs = require("fs");
const jsonPath = process.argv[2];
const baselinePath = process.argv[3];
const s = fs.readFileSync(jsonPath, "utf8");

// 抽取所有消息 content（desc 排序，最新在前）
const re = /"content":\s*"((?:[^"\\]|\\.)*)"/g;
let x, all = [];
while ((x = re.exec(s))) {
  let c = x[1];
  try { c = JSON.parse('"' + c + '"'); } catch (e) {}
  try { const o = JSON.parse(c); c = o.text || o.content || c; } catch (e) {}
  all.push(c);
}
const cards = all.filter(c => /<card/.test(c)).map(c => c.replace(/<\/?card[^>]*>/g, "").trim());
const newest = cards[0] || "";

const baseline = baselinePath && fs.existsSync(baselinePath)
  ? fs.readFileSync(baselinePath, "utf8").trim() : "";

if (!newest || /正在思考|🧠/.test(newest)) { console.log("PENDING"); process.exit(0); }
if (baseline && newest === baseline) { console.log("PENDING"); process.exit(0); }
console.log("REPLY\n" + newest);
