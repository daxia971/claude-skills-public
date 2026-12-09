#!/usr/bin/env bash
# 轮询等待「飞书AI小能手」的新回复（跳过"正在思考"占位，容忍开放接口延迟）。
# 用法: poll_reply.sh <chat_id> <baseline_file> [max_tries] [interval_sec]
#   baseline_file: 里面存「上一轮回复正文」；本脚本拿到新回复后会把它覆盖写入，供下一轮用。
#   成功: stdout 打印回复正文, 退出 0, 并更新 baseline_file。
#   超时: 退出 1。
set -u
CHAT_ID="$1"; BASE="$2"; MAX="${3:-15}"; IVL="${4:-18}"
HERE="$(cd "$(dirname "$0")" && pwd)"
TMP="$(dirname "$BASE")/_poll_$$.json"
touch "$BASE" 2>/dev/null || true
for i in $(seq 1 "$MAX"); do
  sleep "$IVL"
  lark-cli im +chat-messages-list --chat-id "$CHAT_ID" --sort desc --page-size 8 --as user > "$TMP" 2>/dev/null
  out="$(node "$HERE/get_reply.js" "$TMP" "$BASE" 2>/dev/null)"
  if [ "${out%%$'\n'*}" = "REPLY" ]; then
    body="${out#REPLY$'\n'}"
    printf '%s' "$body" > "$BASE"
    echo "$body"
    rm -f "$TMP"
    exit 0
  fi
  echo ">> 第 $i 次轮询：还没新回复（思考中/延迟），继续等…" 1>&2
done
rm -f "$TMP"
echo ">> 超时：$((MAX*IVL))s 内未取到新回复。手动再拉一次或检查桌面端 bridge 是否在跑。" 1>&2
exit 1
