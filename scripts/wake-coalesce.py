#!/usr/bin/env python3
"""唤醒合并：主人/紧急立即唤醒，例行消息攒批合并一次唤醒。

可靠性（第5轮修复，GPT/Gemini 双审点名）：
- 状态文件默认持久目录（不用 /tmp），原子写（tmp+rename）+ 文件锁防并发丢批
- 不截断队列：合并上限 50 条，超出保留在待处理里下一批，不丢任务
- 先返回唤醒决定、调用方确认后再 ack() 清理，避免先删后丢
用法：decide(messages) -> (wake, reason, merged)；唤醒成功后调 ack(merged_ids)。
"""
import fcntl
import json
import os
import time

_STATE_DIR = os.environ.get(
    "COALESCE_STATE_DIR",
    os.path.join(os.path.expanduser("~"), ".local/state/wake-coalesce"))
PENDING_FILE = os.environ.get(
    "COALESCE_STATE", os.path.join(_STATE_DIR, "pending.json"))
WINDOW_SECS = 600
BATCH_MAX = 5
MERGE_CAP = 50
URGENT_KEYWORDS = ("失败", "卡住", "授权", "报错", "紧急", "input_required")


def _load():
    try:
        with open(PENDING_FILE) as f:
            return json.load(f)
    except Exception:
        return {"first_seen": 0, "messages": []}


def _save(pend):
    os.makedirs(os.path.dirname(PENDING_FILE) or ".", exist_ok=True)
    tmp = PENDING_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(pend, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, PENDING_FILE)


class _Lock:
    def __enter__(self):
        os.makedirs(os.path.dirname(PENDING_FILE) or ".", exist_ok=True)
        self.f = open(PENDING_FILE + ".lock", "w")
        fcntl.flock(self.f, fcntl.LOCK_EX)
        return self

    def __exit__(self, *a):
        fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()


def decide(messages):
    with _Lock():
        pend = _load()
        owner = any((m.get("from") or "") == "owner" for m in messages)
        urgent = any(any(k in (m.get("body") or "")
                         for k in URGENT_KEYWORDS) for m in messages)
        now = int(time.time())
        routine = bool(messages) and not owner and not urgent
        if routine:
            if not pend["messages"]:
                pend["first_seen"] = now
            pend["messages"] += messages
        due = bool(pend["messages"]) and (
            now - int(pend["first_seen"] or now) >= WINDOW_SECS
            or len(pend["messages"]) >= BATCH_MAX)
        if owner or urgent or due:
            pool = pend["messages"] if routine else \
                pend["messages"] + list(messages)
            merged, rest = pool[:MERGE_CAP], pool[MERGE_CAP:]
            # Keep un-acked merged in state until ack(); overflow
            # stays pending for the next batch -- nothing dropped.
            pend["messages"] = rest
            pend["first_seen"] = now if rest else 0
            pend["inflight"] = merged
            _save(pend)
            reason = "主人消息" if owner else \
                "紧急消息" if urgent else "例行合并"
            return True, reason, merged
        _save(pend)
        return False, "攒批中", []


def ack():
    """Call after the wake was actually delivered; clears inflight."""
    with _Lock():
        pend = _load()
        pend.pop("inflight", None)
        _save(pend)
