# 先量再省：怎么查自己的 token 消耗

没有数字就没有优化。优化前先回答三个问题：
1. 哪些任务在跑、跑多少次？
2. 每次输入多少 token、占总量的多少？
3. 查完没事的比例是多少？

## Muse 本机用量记录

用量在本地数据库表 `agent.agent_message_token_usage`
（agent_id / message_id / input_tokens / output_tokens / created_at 秒级时间戳），
定时任务运行记录在 `scheduler.job_runs`。

查某时间窗总量（示例：最近 1 小时）：

```sql
SELECT count(*) AS calls,
       sum(input_tokens) AS input_tok,
       sum(output_tokens) AS output_tok
FROM agent.agent_message_token_usage
WHERE created_at >= <窗口开始epoch秒>
  AND created_at <= <窗口结束epoch秒>;
```

实测案例：
- 夜间 8 小时：1042 次定时运行，输入约 3.07 亿 token，
  3 个轮询任务占 91% → 先砍轮询。
- 单个续期任务 40 分钟：输入约 1238 万 token → 改脚本零 token。

## 判断标准

- 输入 token 占大头（每次唤醒重读上下文），输出通常只占零头。
  省 token = 减少唤醒次数，不是缩短回复。
- 某任务「查完没事」比例 > 90% → 改脚本预筛或通知唤醒。
- 重复任务单次消耗 > 10 万输入 → 脚本化，零 token 跑。
