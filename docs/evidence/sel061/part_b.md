# SEL-061 Part B: the decisions SEL-060 left to this count

**Produced by:** `split_by_selection.py` and `summarize.py` (B.1, B.2's count), then `seldon qc recall-replay --repo
seldon --repo factory --repo critical-thinking-ai --last 30 --checkpoint docs/evidence/sel061/replay_rows.jsonl`
(B.2's replay, AD-031-R7) and `python docs/evidence/sel061/replay_stages.py <rows>` (its split by stage). Raw output:
`replay_output.txt`, `replay_after_cited_output.txt`. Zero model calls.

## B.1 The file-history stage: kept at one hit

**The rule from SEL-060:** if hits with `arms: [files]` were opened less often than SEL-060's uncited RESULT (2.2%),
set `max_file_hits` to 0.

**The count:** 20 of 398 opened (5.0%, Wilson 95% 3.3 to 7.6%), and 29 used (7.3%). The interval lies above 2.2%,
so the rule leaves the value at 1.

By repository the opened share was critical-thinking-ai 6.8% (88), factory 4.8% (207), seldon 3.5% (85) and
hazbrief-mcp 0 of 16. On the same week's lexical lists the uncited RESULT was opened 2.4% (n 2,041), so the file
stage is about twice the lexical RESULT it replaced. It is still the weakest stage that hands RESULTs.

## B.2 The previous task of the same series: built (AD-031-R8)

**What SEL-060's replay saw:** in eight of factory's thirty tasks, the hit the old list held and the new one lost was
the RESULT of the previous task of the same kind (OODA-011 for OODA-012, FAC-43 for FAC-47). The session opened it,
and the task file did not cite it.

**Measured the same way on the week's sessions.** For each session with a task file, the predecessor is found. Then
the count is whether the session's own tool calls opened it, using the audit's `opened()`. Two definitions:

- `prefix`: the latest earlier task of the same code prefix with a lower number, whose RESULT had reached the
  checkout's history (committer time, `landed_times`) before the session's first launch.
- `title`: the same, restricted to tasks whose title matches once digits are removed. In practice this finds only
  factory's OODA check-ins.

| lists | definition | sessions with a predecessor | handed it | opened when handed | not handed | opened when not handed |
|---|---|---|---|---|---|---|
| touch | prefix | 669 | 32 | 28 (87.5%) | 637 | 131 (20.6%, Wilson 17.6 to 23.9%) |
| touch | title | 264 | 1 | 1 | 263 | 41 (15.6%) |
| lexical | prefix | 315 | 35 | 24 (68.6%) | 280 | 116 (41.4%) |

Unprompted opens by series, touch lists (prefix): factory OODA 41 of 263 (15.6%), factory FAC 20 of 183 (10.9%),
seldon SEL 26 of 84 (31.0%), critical-thinking-ai CTAI 13 of 45 (28.9%), factory DIAG 8 of 14, factory REVIEW 4 of 9,
seldon REVIEW 9 of 12.

**Reading.** Sessions went and read the predecessor without being told it existed in one case in five. Recall's
handed file-history hits were opened in one case in twenty, and its handed cited hits in fewer than one in five (17.8%).
A hit that is handed is opened more often than one that is not: 87.5% against 20.6% here, though the handed ones were
mostly cited. So 20.6% is a lower bound on what the stage would see. The counts support a stage, and it is built:
`recall.selection.max_previous_hits`, AD-031 ADDENDUM 02, ruling AD-031-R8.

### Where it goes in the list: replayed both ways (AD-031-R7)

Replay of the last 30 dispatched tasks in seldon, factory and critical-thinking-ai. OLD is the list each session was
handed at registration (the touch selection without the stage; one critical-thinking-ai task had none recorded and is
replayed lexically).

| | seldon | factory | critical-thinking-ai |
|---|---|---|---|
| OLD: hits, opened | 237, 31 | 240, 22 | 141, 28 |
| stage after the cited stage: hits, opened | 240, 44 | 240, 25 | 161, 36 |
| stage first: hits, opened | 240, **47** | 240, **27** | 161, **36** |
| RESULTs consulted that the list held (of 35 / 54 / 58): old, after, first | 4, 4, 6 | 8, 10, 11 | 12, 16, 16 |

Placed after the cited stage, the stage got 33 slots and its hits were opened 9 times. In factory it got 3 slots,
because OODA lists fill all 8 slots with citations. Placed first, it got 70 slots and 14 opens (seldon 9 of 27,
factory 2 of 27, critical-thinking-ai 3 of 16). With the stage first, the hits in the old lists and not in the new
were opened 2 times in 106. They were mostly factory's last citations (33) and seldon's lexical hits and citations
(33). That count also includes drift between the recorded and replayed lists, not only the stage's displacement. Placing it first is equal or better in every
repository, so it goes first. When the predecessor is also cited, it is labelled as cited.

## B.3 Rulings changed

- **AD-031-R5** (the touch selection's order) is amended: R8's stage now comes before R5's first stage when
  `max_previous_hits` is set. `seldon decision amend seldon:AD-031-R5`.
- **AD-031-R8** is new and is accepted from ADDENDUM 02.
- **R7** is unchanged. Its replay was run before adoption, as it requires. One defect found in it is recorded in the
  RESULT: the replay's checkpoint key does not cover the selection code.
- `max_file_hits` is unchanged (B.1), so no ruling changed for it.
