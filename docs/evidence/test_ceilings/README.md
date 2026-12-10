# SEL-215 evidence: test ceilings in seconds against the tests' recorded durations

Task: `cc_tasks/2026-12-10_SEL-215_the_ceilings_in_seconds_inside_seldon_s_tests_that_drive_real_processe.md` (no addenda).
Everything here was computed at zero tokens from the code, the event store and the gate JUnit files. No test was run.

| file | what it is | step | made by |
|---|---|---|---|
| `read.md` | what Berndt 2024, Luo 2014, AD-034 ADDENDUM 23, SEL-079 A3 and AD-041 say a test's bound should be and how it is kept current, quoted from the held text | 1 | by hand |
| `ceilings.md` | every ceiling in seconds in `tests/` (238 sites, 76 files) and every test that carries one (221), with SEL-188R's class | 2 | `tools/ceilings.py tests docs/evidence/sel188/data/all.json` |
| `ceilings_by_test.json` | the same per test, read by the replay | 2 | `tools/ceilings.py` |
| `replay.md` | each time-bound red since 2026-12-01 against `2 x max` of its earlier greens, the ratio table, and predicted beside found | 3 | `tools/runs.py`, then `tools/replay.py`; the last section is by hand |
| `replay_summary.json` | the replay's rows and counts | 3 | `tools/replay.py` |
| `red_gates.md` | the red gates' wall, seconds asleep, load and failed files | 3 | `tools/red_gates.py <primary> <task8>...` |
| `baseline.md` | carriers by SEL-188R class and migration; the weekly baseline of the number to watch | 5, 6 | `tools/baseline.py` |
| `decision_draft.md` | the draft AD-034 addendum (not registered) | 5 | by hand |

**Rebuild** (from this worktree; the extract is 191 MB and is not kept):

    python3 docs/evidence/test_ceilings/tools/ceilings.py tests docs/evidence/sel188/data/all.json > docs/evidence/test_ceilings/ceilings.md
    python3 docs/evidence/test_ceilings/tools/runs.py "$SELDON_PRIMARY_CHECKOUT" 2026-12-01 /tmp/sel215/runs.jsonl
    python3 docs/evidence/test_ceilings/tools/replay.py /tmp/sel215/runs.jsonl docs/evidence/test_ceilings/ceilings_by_test.json . > docs/evidence/test_ceilings/replay.md
    python3 docs/evidence/test_ceilings/tools/baseline.py /tmp/sel215/runs.jsonl docs/evidence/test_ceilings/ceilings_by_test.json docs/evidence/sel188/data/all.json > docs/evidence/test_ceilings/baseline.md

The replay and the baseline resolve test-file blobs with `git rev-parse <commit>:tests/<file>` in the current
checkout, which shares the primary's object store. `replay.md`'s hand-written section is appended after a rebuild.
The extract was taken on 2026-12-10 at about 03:20Z: 158 `gate_run` records since 2026-12-01, 137 naming a JUnit
that is on disk, and 360,761 test cases.

**Scanner limits** (`ceilings.py`): it finds bounds by name and form (`timeout=`, `.join(n)`, `.wait(n)`,
`monotonic() + n`, `*ceiling*`/`*timeout*`/`*settle_s`/`*wait_s` constants, keyword arguments and dict keys). It
counts a subject's own configured bound (`_decl(timeout_s=1)`, `wall_ceiling_s=0.1`) as a site, and it counts a
constructed `subprocess.TimeoutExpired(timeout=...)` as one too, though that is not a wait. It does not see bounds
inside `seldon/` that a test reaches, such as `controls.HOOK_TIMEOUT_S`. A value of `None` is an expression it could
not reduce to a number.
