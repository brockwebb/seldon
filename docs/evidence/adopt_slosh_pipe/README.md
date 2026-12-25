# slosh-pipe is adopted by the standing dispatcher (SEL-306, 2026-12-25)

## Why his command wrote nothing

It was never finished. `seldon dispatch adopt --project /Users/brock/GitHub/slosh-pipe` was still running when this
session looked, at 12:36 EST: PID 99442, started 09:49:26 EST, state `S+` on terminal `ttys000`, all three streams on
that terminal. Without `--yes` the command asks four questions (token cap reference, branch, launchd label, merge gate)
and writes only after the last is answered (`seldon/commands/dispatch.py`, `dispatch_adopt`). It was not refused: the
same command with `--yes --dry-run` proposed the whole adoption and exited 0.

The process was left alone. Answering it now does nothing: `adopt.adoption` was run against the adopted project with
every default, and again with other answers, and both times had no `seldon.yaml` change, no plist and no ignore line
to write. Closing that terminal window is as harmless.

## What was there before

No `dispatch:` block, no `scripts/jobs/`, no job in `~/Library/LaunchAgents`. Main was 51 commits ahead of GitHub. The
`.env` sets two names, `ANTRHOPIC_KEY` (spelled so) and `ANTHROPIC_WORKSPACE_ID`. Neither is a name that makes a pass
refuse (`API_KEY_VARS`: `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`), so SEL-248's remedy was not needed.

## What was committed in slosh-pipe

| commit | what |
|---|---|
| `8d120a7` | the waiting register files, DN-001 D1 to D3 |
| `a542721`, `f68b5a9` | by `seldon hooks install`: two tracked hooks, and `merge=union` for the four append-only ledgers |
| `ff96127` | the `dispatch:` block with its reasons, log caps, `environment:` packages, the plist, the ignore lines |
| `6e27c88` | `enabled: true`, after the job was loaded |

Two settings go beyond the task's list:

- **`merge=union`.** Without it c16 refuses every launch. `seldon dispatch adopt` names `seldon hooks install` as a step
  but does not run it.
- **`stations.interpreter: .venv/bin/python` and the link to `literature/pdfs`.** The dispatcher's own python has none of
  clawpack, jitcdde, pint, SALib or pydantic_pint. A PDF saved in a worktree would go when the worktree does, and the
  third task saves two. The ignore line for that folder lost its trailing slash, so that the link is ignored too.

## The job

Label `com.brock.slosh-pipe-dispatch`, every 300 s, installed by symlink, loaded at 12:42:04 EST.

## The gate

    PYTHONPATH="$(pwd -P)/src${PYTHONPATH:+:$PYTHONPATH}" /Users/brock/GitHub/slosh-pipe/.venv/bin/python -m pytest tests/ -q -p no:cacheprovider --deselect=tests/test_fluid_runs.py::test_sigkill_then_resume_matches_uninterrupted

Run once, with `--durations=15` added to list the slowest tests, in a clean checkout of main at `c075e2a` with the primary's `.venv`: **1,264 s wall (21 min 4 s), about
440 s of CPU**, 521 tests, 519 passed, 2 failed, 1 left out by name. The load average was 26 at the start, 245 near the
end and 229 after it, from other projects' work. slosh-pipe's October RESULTs have the suite at 177 to 234 s. The
default ceiling of 3,600 s is 2.8 times the loaded run, so none is set. A merge runs a bounded set (250 test-seconds by
seldon's default); the whole suite runs on main about once a day.

The two failures are main's own, and each fails alone too. The adoption did not cause them.

| test | cause | Issue |
|---|---|---|
| `test_control_stability.py::test_critical_delay_of_milton_eq_2_3[100]` | the scan holds no stable point; its first row is the stability boundary, radius 1, so rounding decides: lowest radius - 1 is -1.3e-15 at 60 steps (passes), +2.2e-16 at 100 (fails) | `19bd78f8` |
| `test_paper_display.py::test_every_registered_display_matches_its_value` | four glossary Results have no `display` | `b72a1823` |

The first passed in October with the same packages. numpy and scipy here use Apple's Accelerate, and macOS went to 27.2.1
on 2026-12-10. That this flipped it is inferred, not tested.

## The first pass

`/Users/brock/GitHub/slosh-pipe/logs/seldon_dispatch.log` (long lines cut here):

    === 2026-12-25T17:47:03Z | seldon-dispatch fire
    record: ... 6 line(s) written by desktop, cc; reconciled by the standing dispatcher (event_store, AD-038-R1) -> c938304
    order: asked_for a687bec6, 8334b38d, 39a460a8, 82f4cf3c; then 0 by when they were filed (AD-034 ADDENDUM 52)
    record: ... limits_tried, dispatch_refused a687bec6 — 2 line(s) written by dispatcher; reconciled ... -> 6790849
    push: pushed 59 commit(s)
    refused: environment_in_flight: seldon: dispatcher:HexagonMBP.local:30194 holds it, task cd18a38e, phase session since 2026-12-25T17:34:57.617150Z; the holder's task writes this project by path during its session
    === rc=0

It launched nothing. Task `cd18a38e` is SEL-306 itself: while this session may write in slosh-pipe, slosh-pipe's
dispatcher waits, and no setting of the adoption should change that. The wait ends with this session, and the launch of
`a687bec6` belongs to a pass after it. `seldon go` in slosh-pipe says
`dispatch: on (enabled, launchd job com.brock.slosh-pipe-dispatch loaded)`.
