# RESULT: SEL-136, the Network header holds the MCP resource tools

**Task:** SEL-136 (`f3515640`). **Branch:** `worktree-tranquil-prancing-acorn`, forked from main `18037df0`.
**Commits:** `355c030a` (Part A: the change, its tests, the transcript re-recording, the review record), then this
RESULT.
**Addenda:** none (no `2026-12-04_SEL-136_*ADDENDUM*.md` exists).
**Drive:** a redrive. The first drive's work (`d10d57c5` on `worktree-abundant-churning-wozniak`) was green but its
gate went red on a relative `PYTHONPATH` (the hooks under test imported main's seldon), which SEL-147 (`92ab27c2`,
on main) fixed. `355c030a` is `d10d57c5` applied unchanged: none of the files it touches changed on main since its
fork (`git diff d10d57c5~1 HEAD` over them is empty; main's serial transcript is byte-identical to its pre-change one).

Recall used: none

(None of the listed hits changed the approach. What did: the first drive's commit and RESULT, and the SEL-136 and
SEL-147 session notes on the transcript re-record and the gate's PYTHONPATH.)

Spend: 75,296 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, record `f3515640`, wall
2,642 s), against the 150k estimate.

## Red first

`tests/test_sel136_mcp_resource_tools.py` on `18037df0` before any change (absolute PYTHONPATH): collection error,
`AttributeError: module 'seldon.core.controls' has no attribute 'READ_MCP_RESOURCE'`.

## Part A

**The gate.** `seldon/core/controls.py`: `READ_MCP_RESOURCE`, `LIST_MCP_RESOURCES` and `MCP_RESOURCE_TOOLS` sit beside
`MCP_PREFIX`. `network_refusal` reads those two tools as MCP calls keyed on `tool_input["server"]`, admitted only when
that server is on the allowlist (the exact-match `host_allowed` the `mcp__` tools use). A call whose `server` is
absent, empty, or not a string names no server and is refused under any list, since `ListMcpResourcesTool` without
`server` lists every connected server. Complete mediation (Saltzer and Schroeder 1975). Nothing any header admits was
widened; the header's grammar is untouched.

**The plants.** `_NETWORK_PLANTS` gains `none_mcp_resource` (refuse) and `listed_mcp_resource` (admit).

**Tests that pinned the plants, updated.**
- `tests/test_sel115_network_gate.py`: the deny-all fake gate also denies the two resource tools (it recognised MCP by
  prefix only, the defect itself).
- `tests/fixtures/dispatch_serial_transcript.txt`: the re-recorded fixture from the first drive.
  `python docs/evidence/sel136/transcript_check.py <main 18037df0 fixture> tests/fixtures/dispatch_serial_transcript.txt`
  prints `plant rows removed: 2`, `equal once removed: True`, `planted control reads unequal: True`. Erratum in
  `tests/test_dispatch_serial_transcript.py`.

**The review record.** REVIEW-012 `review.md` F-04: `fixed by SEL-136`, with its test.

## Verification

- Acceptance: `python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k
  "sel136 or sel115"`: 34 passed.
- `tests/test_dispatch_serial_transcript.py` and `tests/test_gate_pythonpath_is_absolute.py` (absolute PYTHONPATH):
  4 passed.
- Full gate, `python -m seldon gate run --full` from the worktree (record `e23d123c`, 1,883.5 s): **5455 passed,
  8 skipped, 1 failed**. The failure is
  `tests/test_replay_check.py::test_replay_check_leaves_no_scratch_database_behind`, which saw
  `seldon-replaycheck-p94944-9957ada4`, another xdist worker's in-flight scratch database: the test lists every
  scratch database on the shared server. The same flake is recorded in SEL-142's RESULT. The file passes alone on
  `355c030a` (45 passed), and it touches nothing this task changed. The dispatcher's gate re-runs before the merge.

## Not done / for the operator

- REVIEW-012 F-09 (the header's grammar) is a new decision; untouched, as the task says.
- The replay_check flake has no Issue. None of `seldon issue create`'s types fits a test-isolation flake without
  `main_red`, whose meaning to the dispatcher I did not want to trip. Its fix: filter `leftovers` to this process's own
  scratch names (the pid is in the name).
