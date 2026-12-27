# SEL-335 replay: the new reading over sections whose outcome is on the record

Run 2026-12-27 by `replay.py` in this directory, read-only, with this branch's code. It read 116 sections: SQ-267's in two
versions, the 65 whose return the merged finish wrote since SEL-124, and, beyond what the task asked, the 49 whose return
the session filed itself. The prediction was written in the task before the code.

| Section | Predicted | Actual |
|---|---|---|
| SQ-267 as first committed (squiddy `07636562`) | refused, naming Touches and `concurrency_undeclared` | refused, naming both |
| SQ-267 as SQ-278 left it (squiddy `43749e09`) | passes | passes |
| The 65 returns the finish wrote | all pass | 65 pass |
| The 49 returns the sessions filed | all pass | 49 pass |

No false refusal, so the hypothesis stands. No reading was `unrunnable`.

What the replay cannot show: each section was judged with its consumer's configuration as it is today, not as it was on the
day, and one refusal is one example. The other headers are covered by the test, not by the record.

## The program's output

| How the return was filed | Predicted | Actual | Sections |
|---|---|---|---|
| filed_by_session | passes | passes | 49 |
| refused | passes | passes | 1 |
| refused | refused | refused | 1 |
| written | passes | passes | 65 |

Headers the sections set: {'Nothing to build': 19, 'Title': 13, 'Network': 12, 'Touches': 11, 'Spend': 11, 'Parts': 5, 'Edit needed': 5, 'Exclusive': 3, 'Needs seldon': 2, 'Model': 1, 'Lands': 1}

Every row whose actual is not `passes`:

- squiddy 36da6f1a at 07636562 (cc_tasks/2026-12-25_SQ-267_filing_fe9556d1_is_answered_a_claim_is_returned_with_its_recorded_link.md), refused, predicted refused, refused: has a `For critical-thinking-ai` section whose return critical-thinking-ai's registration refuses. `**Exclusive:** no` and `**Touches:** nothing in `graphs/critical-thinking-evidence`; this is an answer, and it asks for no change.`: concurrency_undeclared: Touches item: 'nothing in `graphs/critical-thinking-evidence`; this is an answer' is not a repository-relative path glob; expected `**Exclusive:** yes` or `**Exclusive:** no` (absent means yes), and `**Touches:** none` or `**Touches:** <item>, <item>, ...` where each item is a resource named under `dispatch.resources` in seldon.yaml or a repository-relative path glob (fnmatch syntax; a trailing `/` means the whole directory; `./name` for a root file whose name has no dot; no absolute paths, no `..`, no whitespace). A task with `Exclusive: no` must carry `Touches`
