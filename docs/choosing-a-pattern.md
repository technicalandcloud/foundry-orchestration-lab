# Which pattern for which need?

🇬🇧 English · [🇫🇷 Français](choisir-un-pattern.md)

The real question is always the same: **who decides which agent speaks, and when?**

```
Predictable, cheap                                              Autonomous, costlier
◄──────────────────────────────────────────────────────────────────────────────►
 Sequential      Concurrent       Group chat        Handoff          Magentic
 (fixed order)   (in parallel)    (a chair)         (the agent       (a manager
                                                     hands off)       plans)
```

## Decision tree

1. **The steps are known and always in the same order?** → **Sequential**
2. **Several independent opinions on the same question?** → **Concurrent**
3. **A text to approve or critique over several rounds?** → **Group chat**
4. **You don't know in advance which specialist will be needed?** → **Handoff**
5. **The task is open-ended and you don't even know the steps?** → **Magentic**

When in doubt, start with the simplest one that works. A well-designed sequential flow
often beats a poorly scoped Magentic one.

## Comparison

| | Sequential | Concurrent | Group chat | Handoff | Magentic |
|---|---|---|---|---|---|
| Order | Fixed | None (parallel) | Dynamic | Dynamic | Dynamic and re-planned |
| Active agents | One at a time | All at once | One at a time | One at a time | One at a time |
| Shared context | The whole chain | No (isolated) | Yes, everyone sees everything | Yes, the conversation follows | Yes, plus the manager's ledgers |
| Who decides | The developer | Nobody, we aggregate | The orchestrator | The active agent | The manager |
| Token cost | Low | Medium | High (grows every round) | Low to medium | The highest |
| Predictability | ★★★★★ | ★★★★☆ | ★★★☆☆ | ★★☆☆☆ | ★☆☆☆☆ |
| Main risk | An error propagates | Conflicting opinions to merge | Loops without a stop criterion | Wrong routing, handoff loops | Drift, cost, hard debugging |
| Guardrail in this lab | Reviewer at the end of the chain | Synthesis agent | "APPROVED" + 8 rounds maximum | Can go back to the front desk | 10 rounds max, re-plans after 2 rounds without progress |

## The distinction that trips everyone up: group chat or handoff?

- **Group chat**: a central chair gives the floor, and everyone hears everything.
- **Handoff**: no chair, each agent passes the baton to the next one, like a switchboard.

## And Magentic, compared with group chat?

Both have a leader. The group chat's leader only gives the floor. Magentic's manager
keeps two ledgers:
- the **task ledger**: known facts, facts to look up, the plan;
- the **progress ledger**, updated every round: are we done? are we going round in
  circles? who speaks next, with which instruction?

If it sees progress stalling, it **re-plans**. That's what makes it powerful, and hard to
predict.
