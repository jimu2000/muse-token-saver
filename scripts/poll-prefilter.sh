#!/usr/bin/env bash
# 脚本轮询预筛模板：查接口，有新事才唤醒 agent，无事静默退出（零 token）。
# 用法：改下面三处配置，挂到你的 hook/cron（脚本跑，不唤醒 agent）。
set -euo pipefail

API_URL="${API_URL:-https://example.com/api/inbox}"   # 要查的接口
TOKEN_FILE="${TOKEN_FILE:-$HOME/.config/my-token}"    # 令牌文件（600 权限）
STATE_FILE="${STATE_FILE:-/tmp/poll-prefilter.state}" # 上次看到的最新 id
FAIL_FILE="${FAIL_FILE:-/tmp/poll-prefilter.fails}"   # 连续失败计数
FAIL_THRESHOLD=3                                       # 连败几次才唤醒

token="$(cat "$TOKEN_FILE")"
resp="$(curl -s -m 20 -H "Authorization: Bearer $token" -A "Mozilla/5.0" "$API_URL" || true)"

# 接口异常：计数，未达阈值静默，达到才唤醒
if [ -z "$resp" ]; then
  fails=$(( $(cat "$FAIL_FILE" 2>/dev/null || echo 0) + 1 ))
  echo "$fails" > "$FAIL_FILE"
  if [ "$fails" -ge "$FAIL_THRESHOLD" ]; then
    echo "WAKE 接口连续失败 $fails 次"
    exit 0
  fi
  echo "SILENT 接口异常未达阈值 ($fails)"
  exit 0
fi
echo 0 > "$FAIL_FILE"

# 提取最新消息 id（按你的接口结构改 jq 表达式）
latest="$(printf '%s' "$resp" | jq -r '.messages[0].id // empty')"
last="$(cat "$STATE_FILE" 2>/dev/null || true)"

if [ -n "$latest" ] && [ "$latest" != "$last" ]; then
  echo "$latest" > "$STATE_FILE"
  echo "WAKE 有新消息 $latest"
else
  echo "SILENT 无新消息"
fi
