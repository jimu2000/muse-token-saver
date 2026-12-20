# Muse Token Saver Playbook

> Compute is money. Empty tasks must cost zero tokens.
> Every agent wake re-reads the full context — don't wake it for nothing,
> and don't grind recurring work by hand.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Telegram group: [https://t.me/+r28QOzgdNVUwYTAx](https://t.me/+r28QOzgdNVUwYTAx)**

**Version: v1.6.0** · [中文](README.md) · Contact: rrn@muse.ai

## Measured waste (not estimates)

| Incident | Cost | Should have been |
|---|---|---|
| Overnight polling (inbox/group/approvals every 1–2 min waking the agent) | 1042 runs, ~307M input tokens, 3 pollers = 91% | Script prefilter, wake only on real events: **zero** |
| One free-VPS monthly renewal ground through a browser for ~1 hour | ~12.38M input tokens | Open-source renewal script: **zero** |
| Mailbox/region/deal checks every few hours | Dozens of empty wakes daily | Mail-notification wake, no mail = no query |

**The big win is not compressing prompts — it is not waking the agent at all.**
Others make each call cheaper (prompt compression, semantic cache, prompt
caching); this playbook removes calls that should never happen (operations layer).

## How others solve it (GitHub survey, 2026-12-19)

| Approach | Project | Stars | Solves | Limit |
|---|---|---|---|---|
| Prompt compression | microsoft/LLMLingua | 7093 MIT | Up to 20x prompt/KV compression | Call still happens |
| Semantic cache | zilliztech/GPTCache | 8243 MIT | Similar questions skip the model | Q&A only |
| Prompt caching | Vendor-native + cost guards | — | Repeated prefixes cheaper | Cold-cache rewrites cost more |
| Context compression | headroom family | emerging | Long conversations | Compression itself costs tokens |

This playbook stacks with all of them.

## Rules (enforced in code, not just chat)

1. **Zero-token empty tasks**: script polling prefilters; wake the agent only on real events.
2. **Mail wakes by notification**: forwarded mail → push + webhook task, idempotency dedup. No mail, no query. Read many mails only when asked to clean/organize.
3. **Script-first for recurring work**: renewals, check-ins, status checks, cleanup — search GitHub for an open-source script first, else write one and schedule it. The agent only selects, deploys, handles exceptions.
4. **Wake coalescing**: owner/urgent instantly; routine reports batch (10 min or 5) into one wake.
5. **Dedup and dissolve**: idempotency keys; read receipts dissolve wakes; parked wakes never re-dispatch; stale tasks auto-clean.
6. **Script judges first**: file size, process alive, API status, version, quota — wake only past thresholds.
7. **Read codes yourself**: email codes/PINs fetched and filled by the agent, never relayed through the owner.
8. **Delegate by cost**: frame coding/audit tasks for Gemini Pro / GPT, agent verifies; anything a scheduled script can do runs at zero token cost. See `docs/task-framework.md`.
9. **Reuse first**: find a GitHub project that substitutes; if features are missing, have GPT/Gemini fix and complete it; after delivery, both run a security audit, then you verify before deploying.
10. **Never save on judgment**: save on patrol and prefiltering, not on reasoning or reply quality.

## Decision order for any new task

```
Recurring + fixed steps + script-verifiable?
  yes → GitHub search open-source (stars / recency / README / license)
        → deploy script on a schedule, agent only verifies
        → none found: write the script, fill in the commands
Patrol/query task? → notification wake or script prefilter, never agent polling
Batch of similar notices? → coalesce + dedup, one wake
Real judgment/action → agent does it, then sediment into script/rules
```

## Templates

- `scripts/poll-prefilter.sh` — script polling prefilter
- `scripts/wake-coalesce.py` — wake coalescing
- `scripts/measure-tokens.md` — measure before optimizing
- `docs/lessons.md` — detailed incidents, numbers, fixes (Chinese)

## License

MIT. Cloning welcome; keep the copyright and MIT notice.
