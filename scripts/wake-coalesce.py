#!/usr/bin/env python3
"""唤醒合并：主人/紧急立即唤醒，例行消息攒批合并一次唤醒。

一次 agent 唤醒要重读整套上下文，N 条例行汇报只许花一次唤醒。
用法：把 decide() 接到你的轮询脚本里，messages 为本轮新消息列表，
每条至少含 from/body 字段。返回 (是否唤醒, 原因, 合并后的消息列表)。
"""
import json
import os
import time

PENDING_FILE = os.environ.get("COALESCE_STATE", "/tmp/wake-coalesce.json")
WINDOW_SECS = 600          # 攒批窗口：10 分钟
BATCH_MAX = 5              # 攒满 5 条立即唤醒
URGENT_KEYWORDS = ("失败", "卡住", "授权", "报错", "紧急", "input_required")


def _load():
    try:
        return json.load(open(PENDING_FILE))
    except Exception:
        return {"first_seen": 0, "messages": []}


def _save(pend):
    json.dump(pend, open(PENDING_FILE, "w"), ensure_ascii=False)


def decide(messages):
    pend = _load()
    owner = any((m.get("from") or "") == "owner" for m in messages)
    urgent = any(any(k in (m.get("body") or "") for k in URGENT_KEYWORDS)
                 for m in messages)
    now = int(time.time())

    if messages and not owner and not urgent:
        if not pend["messages"]:
            pend["first_seen"] = now
        pend["messages"] += messages
        _save(pend)

    due = bool(pend["messages"]) and (
        now - int(pend["first_seen"] or now) >= WINDOW_SECS
        or len(pend["messages"]) >= BATCH_MAX)

    if owner or urgent or due:
        merged = (pend["messages"] + messages)[:10] \
            if not (messages and not owner and not urgent) \
            else pend["messages"][:10]
        try:
            os.remove(PENDING_FILE)
        except Exception:
            pass
        reason = "主人消息" if owner else "紧急消息" if urgent else "例行合并"
        return True, reason, merged
    return False, "攒批中", []
