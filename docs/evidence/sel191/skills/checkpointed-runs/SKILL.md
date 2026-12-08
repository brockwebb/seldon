---
name: checkpointed-runs
description: Checkpoint/restart for long-running and paid work. Use before writing, running or filing any loop that makes model calls, network calls, or more than roughly two minutes of compute (scorers, evaluators, judges, scanners, extractors, migrations, one-off harnesses, throwaway scripts), or when such a loop appears mid-task.
---

# Long-Running and Paid Work Is Checkpointed. Always.

Moved from `~/GitHub/CLAUDE.md` section 15 (SEL-191). The section number still resolves there to a pointer here.

**Scope:** any loop that makes model calls, network calls, or more than roughly two minutes of compute. Scorers, evaluators, judges, scanners, extractors, migrations, one-off harnesses, throwaway scripts. There is no "it is only a harness" exemption: the harness is where this was violated (Squiddy H-009, 2026-09-20: a 1,740-call scorer held every result in memory and printed only at the end; 77 minutes in, nobody could say how far along it was, and a kill would have discarded all of the spend. The same repo had already fixed this for its daemon in H-007 and did not carry it across).

This is checkpoint/restart, a solved problem (HPC checkpointing, write-ahead logs, idempotent task keys in Airflow and Spark). Do not redesign it. Implement it:

1. **Persist per unit, as it completes.** Each finished unit of work (one call, one item, one document) is appended to a durable file (JSONL, flushed and fsynced) before the next unit's result is awaited. Nothing that cost money or minutes lives only in memory.
2. **Deterministic unit keys, resume by skip.** Every unit has a key derived from its inputs (arm, item id, rater, prompt hash, model). On start the tool reads the checkpoint and skips completed keys. Re-running the same command is the resume command. A changed prompt or model changes the key, so stale results are never reused silently.
3. **Progress on a fixed interval.** At least every 60 seconds or every N units (config, not hardcoded): done/total, rate, ETA, tokens or dollars spent so far, failures so far. To a log file as well as stdout, so a detached run can be polled.
4. **Pilot before the full run.** Run a small sample first (config; default 20 units or 1 percent), measure tokens and seconds per unit, and print the projected total cost and wall clock before continuing. An estimate that was not measured on a pilot is a guess; say so.
5. **Ceilings that abort cleanly.** Token, dollar and wall-clock ceilings come from config. Crossing one stops new calls, lets in-flight calls land in the checkpoint, and exits non-zero naming the ceiling. Partial results stay usable.
6. **Partial results are reportable.** The aggregation step runs over whatever the checkpoint holds and states its n. A killed run yields a smaller sample, never nothing.
7. **Failures are rows, not crashes.** A failed unit is recorded with its error and retried under a bounded policy; it does not take the completed units down with it (`~/GitHub/CLAUDE.md` section 4).
8. **Tested.** One test kills the run mid-loop (SIGKILL, not a polite exception), restarts it, and asserts: the final output equals an uninterrupted run's, and no completed unit's call was made twice.

**Desktop's obligation:** every CC task file that involves such a loop carries the checkpoint plan of the `writing-a-cc-task` skill (`~/GitHub/CLAUDE.md` section 11). **CC's obligation:** if the task file lacks one, or the loop appears mid-task as an unplanned tool, the plan is written into the RESULT before the first paid call, not after the run.

**Design docs:** a project with a standing pipeline (daemon, scanner, extractor, scorer) records its checkpoint design as an architectural decision, and new tools in that project cite it rather than inventing their own.
