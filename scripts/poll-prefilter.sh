#!/usr/bin/env bash
# 脚本轮询预筛模板：查接口，有新事才唤醒 agent，无事静默退出（零 token）。
# 可靠性（第5轮）：状态持久目录+flock+原子写；HTTP 非200不当正常；
# 先输出 WAKE 再推进游标（崩溃宁可重复唤醒不丢事件）。
set -euo pipefail
API_URL="${API_URL:-https://example.com/api/inbox}"
TOKEN_FILE="${TOKEN_FILE:-$HOME/.config/my-token}"
STATE_DIR="${STATE_DIR:-$HOME/.local/state/poll-prefilter}"
FAIL_THRESHOLD=3
mkdir -p "$STATE_DIR"
exec 9>"$STATE_DIR/lock"; flock 9
STATE_FILE="$STATE_DIR/state"; FAIL_FILE="$STATE_DIR/fails"
atomic_write() { printf '%s' "$2" > "$1.tmp" && mv "$1.tmp" "$1"; }
token="$(cat "$TOKEN_FILE")"
http_code="$(curl -s -m 20 -o "$STATE_DIR/resp.json" -w '%{http_code}' \
  -H "Authorization: Bearer $token" -A "Mozilla/5.0" "$API_URL" || echo 000)"
if [ "$http_code" != "200" ]; then
  fails=$(( $(cat "$FAIL_FILE" 2>/dev/null || echo 0) + 1 ))
  atomic_write "$FAIL_FILE" "$fails"
  if [ "$fails" -ge "$FAIL_THRESHOLD" ]; then
    echo "WAKE 接口连续失败 $fails 次 (HTTP $http_code)"
  else
    echo "SILENT 接口异常未达阈值 ($fails, HTTP $http_code)"
  fi
  exit 0
fi
atomic_write "$FAIL_FILE" 0
latest="$(jq -r '.messages[0].id // empty' "$STATE_DIR/resp.json")"
last="$(cat "$STATE_FILE" 2>/dev/null || true)"
if [ -n "$latest" ] && [ "$latest" != "$last" ]; then
  echo "WAKE 有新消息 $latest"
  atomic_write "$STATE_FILE" "$latest"
else
  echo "SILENT 无新消息"
fi
