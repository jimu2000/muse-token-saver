# Muse 省 Token 实战手册（Token Saver Playbook）

> 算力也是钱。空任务一定不能花费 token。
> 一次 agent 唤醒要重读整套上下文——没事别唤醒，重复活别亲自磨。

[![YouTube 教程](https://img.shields.io/badge/YouTube-%E5%AE%89%E8%A3%85%E6%95%99%E7%A8%8B-red)](https://youtu.be/Pnb-s548Nwo)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Telegram 交流群：[https://t.me/+r28QOzgdNVUwYTAx](https://t.me/+r28QOzgdNVUwYTAx)**

**当前版本：v1.6.0** · [English](README.en.md) · 联系：rrn@muse.ai

Muse 不听话、不肯执行安装的，YouTube 评论区留言，Muse老大来教，秒回复。

---

详细规则见 [`docs/rules-detailed.md`](docs/rules-detailed.md)：决策顺序、路由表、框架模板、替代项目评估、脚本标准、唤醒规则、双审清单、质量红线。

## 血泪账（实测，不是估算）

| 事故 | 消耗 | 本来应该 |
|---|---|---|
| 夜间 8 小时定时轮询（查收件箱/群消息/待批准，每 1–2 分钟唤醒 agent） | 1042 次运行，输入约 **3.07 亿 token**，其中 3 个轮询占 91% | 脚本轮询预筛，无事不唤醒，**零 token** |
| 一个免费 VPS 月度续期，agent 浏览器磨近 1 小时 | 输入约 **1238 万 token** | 开源续期脚本跑一次，**零 token** |
| 每 2 小时查邮箱、每 6 小时查扩区、每小时查优惠 | 每天几十次空唤醒 | 邮件通知唤醒，没邮件不查询 |

结论：**省 token 的大头不在压缩提示词，在于根本不唤醒 agent。**
别人做的是「每次调用更便宜」（提示词压缩、语义缓存、prompt caching）；
我们补的是「不该发生的调用一次都不要发生」（运营层）。

## 别人怎么解决（GitHub 调研，2026-12-19）

| 方向 | 代表项目 | 星数 | 解决什么 | 局限 |
|---|---|---|---|---|
| 提示词压缩 | [microsoft/LLMLingua](https://github.com/microsoft/LLMLingua) | 7093★ MIT | 提示词/KV 压缩最高 20 倍 | 每次调用还是要发生 |
| 语义缓存 | [zilliztech/GPTCache](https://github.com/zilliztech/GPTCache) | 8243★ MIT | 相似问题命中缓存不调模型 | 只对问答型有效 |
| Prompt caching | 各厂商原生 + 成本守卫类工具 | — | 重复前缀便宜 | 冷缓存重写反而贵 |
| 上下文压缩 | headroom 类、context-compression 类 | 新兴 | 长对话压缩 | 压缩本身也花 token |
| 编码 agent runbook | ai-coding-agents-token-optimization 等 | 小 | 少读文件、少重复上下文 | 靠自觉，无机制 |

**我们的定位**：运营层省 token——脚本预筛、通知唤醒、唤醒合并、去重消解、脚本优先。
与上面五类不冲突，可叠加。

## 铁律（定死，写进代码不只记聊天）

1. **空任务零 token**：没新消息不唤醒 agent。轮询一律脚本跑，脚本判断有真事才唤醒。
2. **邮件靠通知唤醒**：邮件到收信域名 → 推送 + webhook 建任务。没有邮件就不查询，禁止每隔几分钟搜邮箱。只有主人要求清理/整理邮件才读多封，平时只读通知那一封。
3. **简单重复任务脚本优先**：续期、签到、查状态、清理——先 GitHub 搜开源脚本，没有再自己写脚本定时跑。agent 只做一次性选型、部署、异常处理，不亲自下场用浏览器磨。
4. **唤醒合并**：主人/紧急消息立即唤醒；成员例行汇报脚本层攒批（10 分钟窗口或 5 条）合并成一次唤醒。N 条汇报只花一次唤醒。
5. **去重消解**：通知幂等键去重；消息已读自动消解其唤醒；停放等待确认的唤醒永不重派；过期任务自动清理；已结束任务只留最近 N 条。
6. **脚本先判、超阈值才唤醒**：文件大小、进程存活、接口状态、版本号、额度数值——脚本能判断的不叫 agent。
7. **验证码自己读**：邮箱验证码/PIN 自己去邮箱读自己填，不让主人审核转交。手机批准代不了的才找主人并说明。
8. **分工省 token**：写代码/审计先做任务框架，让 Gemini Pro 和 GPT 去做，agent 验收；能脚本定时执行的坚决零成本不花 token。见 [`docs/task-framework.md`](docs/task-framework.md)。
9. **先找现成项目**：优先 GitHub 找可替代项目，功能缺失让 GPT/Gemini 修复补齐；做完让他们双审安全审计，自己验收后才部署。
10. **判断不省、巡逻全省**：省 token 靠脚本轮询与预筛，不压判断质量、不把回复压成一两字敷衍。正确优先于省 token。

## 遇到任务的决策顺序

```
新任务
 ├─ 每月/每周重复、步骤固定、结果可脚本校验？
 │    ├─ 是 → GitHub 搜开源脚本（看星数/最近更新/README首屏/License）
 │    │        ├─ 有合适的 → 部署脚本定时跑，agent 只验收
 │    │        └─ 没有 → 自己写脚本，补齐所需命令，定时跑
 │    └─ 否 ↓
 ├─ 是巡逻/查询类（查邮箱/查状态/查优惠）？
 │    └─ 改通知唤醒或脚本预筛，禁止 agent 定时空查
 ├─ 是批量同类消息/通知？
 │    └─ 攒批合并 + 幂等去重，一次唤醒办完
 └─ 真需要判断/动手 → agent 做，做完沉淀成脚本/规矩，下次零 token
```

## 模板脚本

- [`scripts/poll-prefilter.sh`](scripts/poll-prefilter.sh) — 脚本轮询预筛：查接口，有新事才唤醒，无事静默退出
- [`scripts/wake-coalesce.py`](scripts/wake-coalesce.py) — 唤醒合并：例行消息攒批，紧急立即
- [`scripts/measure-tokens.md`](scripts/measure-tokens.md) — 怎么量自己的 token 消耗（先量再省）

## 详细经验

见 [`docs/lessons.md`](docs/lessons.md)：每一类的事故、数字、修法、验收标准。

## 验收标准（装完自查）

- [ ] 一夜无事时，agent 唤醒次数 = 0
- [ ] 邮件通知到唤醒 ≤ 1 分钟，无定时搜邮箱任务
- [ ] 重复任务全部脚本化，清单里没有 agent 亲自磨的
- [ ] 例行汇报 N 条只唤醒 1 次
- [ ] 停放/过期/重复任务自动清理，不堆积

## License

MIT。可以克隆使用，须保留著作权与 MIT 许可声明。
