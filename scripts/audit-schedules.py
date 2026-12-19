#!/usr/bin/env python3
"""盘点定时任务并判定可脚本化（第7轮）。零 token：纯脚本扫描。

判定：巡逻/查询/续期/清理/备份类 + 结果可校验 -> 可脚本化；
需判断/创作/沟通 -> 保留 agent。输出 markdown 表。
用法：audit-schedules.py [hooks定义目录] [cron列表文件]
"""
import glob
import json
import os
import sys

SCRIPTABLE = ("poll", "check", "watch", "monitor", "renew", "clean",
              "backup", "巡逻", "查询", "续期", "清理", "备份", "心跳")
JUDGMENT = ("video", "report", "write", "视频", "报告", "创作")


def classify(name, desc=""):
    text = (name + " " + desc).lower()
    if any(k in text for k in JUDGMENT):
        return "保留agent", "需判断/创作"
    if any(k in text for k in SCRIPTABLE):
        return "可脚本化", "重复固定+可校验"
    return "人工判定", "特征不明显"


def main():
    hooks_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
        "~/hooks/definitions")
    rows = []
    for path in sorted(glob.glob(os.path.join(hooks_dir, "*.json"))):
        try:
            d = json.load(open(path))
        except Exception:
            continue
        name = d.get("id") or os.path.basename(path)
        kind = "script-hook" if "script" in name else "agent?"
        verdict, why = classify(name, str(d.get("description", "")))
        rows.append((name, kind, verdict, why))
    print("| 任务 | 类型 | 判定 | 理由 |")
    print("|---|---|---|---|")
    for r in rows:
        print("| " + " | ".join(r) + " |")
    bad = [r for r in rows if r[2] == "可脚本化" and r[1] != "script-hook"]
    print(f"\n共 {len(rows)} 项，疑似应脚本化未脚本化 {len(bad)} 项")


if __name__ == "__main__":
    main()
