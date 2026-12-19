#!/usr/bin/env python3
"""工具输出瘦身（第5轮）：大输出截断保留头尾+错误行，JSON 压缩。

用法：cmd | output-cap.py [上限字符=4000]
保留：头部 40%、尾部 40%、含 error/fail/异常 的行；中间标注省略字节数。
大文件不整份进上下文：输出 Handle（路径+大小+sha+摘要）见 docs。
"""
import hashlib
import json
import sys

CAP = int(sys.argv[1]) if len(sys.argv) > 1 else 4000
data = sys.stdin.read()

# JSON: drop null/empty, compact separators
try:
    obj = json.loads(data)
    def prune(o):
        if isinstance(o, dict):
            return {k: prune(v) for k, v in o.items()
                    if v not in (None, "", [], {})}
        if isinstance(o, list):
            return [prune(x) for x in o]
        return o
    compact = json.dumps(prune(obj), ensure_ascii=False,
                         separators=(",", ":"))
    if len(compact) < len(data):
        data = compact
except Exception:
    pass

if len(data) <= CAP:
    sys.stdout.write(data)
    raise SystemExit(0)

lines = data.splitlines()
err = [l for l in lines
       if any(k in l.lower() for k in ("error", "fail", "exception",
                                       "traceback", "异常", "失败"))]
head = data[: int(CAP * 0.4)]
tail = data[-int(CAP * 0.4):]
err_text = "\n".join(err[:20])
sha = hashlib.sha256(data.encode()).hexdigest()[:12]
sys.stdout.write(
    f"{head}\n...[省略 {len(data) - CAP} 字符, sha256:{sha}]...\n"
    + (f"[错误行]\n{err_text}\n" if err_text else "")
    + tail)
