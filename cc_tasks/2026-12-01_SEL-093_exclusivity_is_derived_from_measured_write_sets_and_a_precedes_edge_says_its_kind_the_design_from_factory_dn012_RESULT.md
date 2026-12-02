# RESULT: SEL-093, measured write sets: independence is checked at the merge, not predicted at launch; a kept branch holds what it wrote; append-only ledgers merge by union; and a precedes edge says its kind

**Task:** `ea0600b7`. **From:** factory FAC-155 (DN-012 section 7, items 1 and 2).
**Design:** `docs/design/AD-034_ADDENDUM_22_independence_is_validated_on_measured_write_sets_at_the_merge_and_a_precedes_edge_says_its_kind.md`
(`seldon prior-art verify`: PASS, sha256 9657f1af6dd0).
**Register (pending, numbered at merge):** AD-034-R1 amended (`docs/decisions/register/pending/00001_1a792e9ddb26bc22_seldon-ad-034-r1_amend.yaml`),
AD-034-R45 to R49 accepted (`pending/00002` to `00006`).
**Evidence:** `docs/evidence/sel093/write_sets.md` and `write_sets.json`, written by `scripts/sel093_write_sets.py`
(settings `scripts/sel093_write_sets.toml`, window pinned to 2026-11-18T04:00Z to 2026-12-02T04:00Z).

Recall used: seldon:AD-029, seldon:AD-037-R9, seldon:2026-11-30_SEL-075_ad037_r9s_demand_condition_is_ruled_on_against_the_operators_words_and_what_was_measured_RESULT

(AD-029 kept finish-to-start, having rejected the other PDM link types. So R48's kind says why an edge exists and is
not a new link type. AD-037-R9, as SEL-075 amended it, gave R45 its form: an opt-in record with a measured baseline
and a return rule. SEL-075's RESULT gave the amend recipe: `--changes` with `statement_check: null`. The SEL-004
RESULT, AD-038-R40 and SEL-054's RESULT were read as the task cites them and did not change the approach. The two
arnold hits share words only.)

## First step

- No `*SEL-093*ADDENDUM*.md` exists; the base task stands.
- Read in full, as the task asks: factory DN-012 and `docs/evidence/fac155/what_waited_on_what.md`, the comment above
  `HEADER_EXCLUSIVE`, AD-029, AD-034 (section 6 included), AD-037 ADDENDUM 10 and AD-038 ADDENDUM 16.

## Part A: the write sets, measured

`scripts/sel093_write_sets.py` reads, without writing, each of the five repositories' `seldon_events.jsonl`, its
main reflog and `git diff`, and spends zero tokens.

- **Exact write sets.** All 590 merged or merge-blocked finishes were read exactly, none as a lower bound. A merged
  branch's write set comes from the fast-forward its merge round made: the reflog's `old..new`, which is the
  branch's own commits. A blocked branch's comes from its kept tree. The finish record alone was not enough: it keeps
  only `undeclared_writes`, and its `writes` key is dropped before the record is written
  (`dispatch_worktree.py:2195`).
- **Own and shared.** 11,762 non-union paths, 81% written by one task only. Shared paths and directories are ranked in
  section 2 of the evidence.
- **Pairs.** 1,888 pairs were pending together with no edge between them. The planner held 96% apart, and 1,514 of
  those wrote nothing in common. 315 pairs wrote a common path.
- **Hunk-level check (beyond the task's ask, needed to decide).** On the overlapping pairs, `git diff -U0` on blobs
  shared a line numbering: 123 pairs conflict, 78 merge clean, 114 unknown. Once append-only ledgers merge by union,
  106 (6%) conflict, at most 211 (11%) counting every unknown.
- **Rules judged.** Each launch rule is judged by what it holds apart and what conflicts it lets through. There is a
  holdout: resources named from the first week, judged on the second. Result: no prediction made before a task runs
  separates the pairs that conflict from those that don't (ADDENDUM 22, item 4).
- **Blocks and other writers.**
  - Of 39 merge blocks, 5 were rebase conflicts. None came from one dispatched task landing on another's files: two
    were Desktop commits, and three had no change to the file on main's reflog.
  - Main's other writers (Desktop, the dispatcher's journals) are counted, because a graph that sees only tasks would
    miss them.
- **Ledgers.** 21 of the 23 conflicting `.jsonl` files are append-only. factory's `graphs/factory-kg/ledger/open.jsonl`
  is rewritten whole, and its `graphs/factory-kg/catalog_basis.jsonl` lost 4 lines.
- **Edges.** 323 `precedes` edges were filed in the window, 67% citing only the After header. Of the 263 with both
  ends measured, 54% have ends that wrote a common path.

Check: `test -f docs/evidence/sel093/write_sets.md` passes (`part_complete` A, recorded).

## Part B: the design

ADDENDUM 22 rules on each of the task's four questions:

1. **Exclusivity derived from a proposed write set:** no. SEL-004 decision 1 is amended, not kept.
   - What failed: every proposal measured either held as many pairs apart as today's declarations, or let most
     conflicts through. The proposals tried were declared Touches, own paths, paths named in the task file, files
     and directories of the same kind, hot files, and named resources (in-sample and on the holdout).
   - The amendment: a project may opt in under the new R45 to have undeclared tasks validated at the merge round on
     their measured write sets. This is optimistic concurrency control, in the shape of Mokhov et al.'s restarting
     scheduler. It needs a baseline record (AD-037-R9's form) and union ledgers first, and has a return rule.
     `declared` stays the default.
   - DN-012's proposal step is declined. Its option D (32%) is an upper bound that lets 83 known conflicts through.
2. **A kept branch holds its write set:** yes, under optimistic dispatch (R46).
   - Both sides are measured, so no prediction is involved. A merge that meets a held path waits for at most
     `kept_hold_s`, and the holder's redrive goes first.
   - Under declared dispatch it is not built: in 14 days, no block came from one task landing on a kept branch's
     files.
3. **A `precedes` edge carries a kind:** yes (R48).
   - The kinds are `reads`, `writes` and `order`; an edge with no kind is `order`.
   - A `writes` edge becomes mutual exclusion with no order (Bernstein's output dependence), and the merge records
     whether the two write sets met.
4. **`dispatch.resources`:** none, in any repository (R49). The conflicting files are of three kinds, each handled
   elsewhere:
   - ledgers, which merge by union (R47, with the list of 21 files);
   - tool-written files, which each repository either regenerates after the merge or stops tracking;
   - hand-edited registers.

Section 4 of the addendum names the planned tasks; none is filed:
- seldon: a `precedes` edge says its kind;
- seldon: optimistic validation and the kept branch's hold;
- each consumer: its `.gitattributes` union lines and what it does with its tool-written files;
- a re-measurement after the first week under R45.

Check: `sh -c "ls docs/design/*measured_write_sets*.md"` passes (`part_complete` B, recorded).
`seldon prior-art verify` on the addendum: PASS.

## Deviations and things to know

- **The task's framing was tested, and the data went the other way.** The title assumed exclusivity would be derived
  from a measured write set before launch. A write set is only measured after the task runs, and nothing measured
  predicts it well enough beforehand. So the design moves the decision to the merge, where the write set is known,
  instead of to the launch.
- **The holdout is lopsided.** The first week has 44 pairs and the second 1,831; the addendum says so. The finding it
  supports is that the conflicting files moved with the work, not a precise rate.
- **Not held, so cited from memory and unverified:** Kung and Robinson 1981, Bernstein 1966, Brun et al. 2011,
  Kasi and Sarma 2013, Wang and Kimura 2016. The library searches that failed are on the note as receipts. The
  task's Network line is `none`, so nothing was fetched.
- **Section 15 (checkpointing):** not a paid, networked or long loop. There are no model or network calls, a run
  takes under two minutes, and the output is deterministic for the pinned window, so a rerun is the resume. Reflogs
  expire (git's default is 90 days). The JSON keeps every finish's write set for after that.
- **The JSON is 2.1 MB.** It holds every finish's write set, plus the pairs that overlapped or ran together.
- The commit gate refused bold ruling labels in the Internal prior-art bullets. They were unbolded before the
  register records were made, so the records carry the final note's bytes.
- Nothing was written to factory, squiddy, hazbrief-mcp or critical-thinking-ai. No `max_parallel`, `Exclusive`
  default or `plan_launches` was changed.

**Spend:** 385,615 tokens at Part B's boundary (stop-gate count: input plus cache writes plus output), against 0.9M
estimated. The measurement script made no model calls.
