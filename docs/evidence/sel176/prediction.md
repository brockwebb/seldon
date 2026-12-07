# SEL-176 replay: the prediction, written before the run

Written 2026-12-07, before `/tmp/sel176_replay.sh` was first run. The script is copied beside this file as
`replay.sh`; its output is `replay_log.txt`.

**Case.** SEL-171's merge: main at `b576053e` (its `seldon.yaml` sets `dispatch.gate.coverage_map` to a mapping),
read by release `c73a75ec`, whose loader accepts only `none`. In a throwaway clone with its own releases home.

| arm | running release | pass | predicted |
|---|---|---|---|
| before | `c73a75ec` | 1, 2, 3 | rc=1, `DispatchConfigError ... coverage_map`; `current` stays `c73a75ec`; no event |
| after | `c73a75ec` + this branch's `seldon/` change | 1 | rc=0; one line naming `dispatch.gate.coverage_map` and the release; one `dispatch_config_unreadable` record; `release_built` and `release_promoted` to `b576053e`; `current` = `b576053e` |
| after | `b576053e` (promoted by pass 1) | 2 (`dispatch status`) | rc=0; no `DispatchConfigError` |

**Refuted if:** the after arm's first pass ends rc=1, or does not promote, or the release started by the console script
after it does not read the block (status rc != 0 with `DispatchConfigError`). Then the task stops and reports.

**The count (Part B step 4).** Passes ending rc=1 for this cause: 3 at the first occurrence, 2 at the second
(`logs/seldon_dispatch.log`), predicted 0 in the after arm.
