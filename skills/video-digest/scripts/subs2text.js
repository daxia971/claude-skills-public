#!/usr/bin/env node
// subs2text.js — 把 .vtt / .srt 字幕转成干净的纯文本(去时间轴/序号/标签/重复行)。
// 用法: node subs2text.js <字幕文件路径>
// 输出: 纯文本到 stdout。

const fs = require("fs");

const file = process.argv[2];
if (!file) {
  console.error("用法: node subs2text.js <字幕文件.vtt|.srt>");
  process.exit(1);
}

let raw;
try {
  raw = fs.readFileSync(file, "utf8");
} catch (e) {
  console.error("读不到字幕文件: " + file);
  process.exit(1);
}

const isTimestamp = (l) =>
  /-->/.test(l) || /^\d\d:\d\d:\d\d[.,]\d+/.test(l);
const isNoise = (l) =>
  l === "" ||
  l === "WEBVTT" ||
  /^\d+$/.test(l) || // srt 序号
  /^(Kind|Language|NOTE|STYLE):/i.test(l) ||
  /^X-TIMESTAMP/i.test(l);

const clean = (l) =>
  l
    .replace(/<[^>]+>/g, "") // <c>、<00:00:01.000> 之类标签
    .replace(/\{[^}]+\}/g, "") // {\an8} 之类
    .replace(/&nbsp;/g, " ")
    .replace(/\s+/g, " ")
    .trim();

const out = [];
let last = "";
for (let line of raw.split(/\r?\n/)) {
  if (isTimestamp(line) || isNoise(line)) continue;
  const c = clean(line);
  if (!c) continue;
  if (c === last) continue; // 自动字幕常整行重复,去重
  out.push(c);
  last = c;
}

// 合并成段落,避免每行一个换行太碎
console.log(out.join(" ").replace(/\s+/g, " ").trim());
