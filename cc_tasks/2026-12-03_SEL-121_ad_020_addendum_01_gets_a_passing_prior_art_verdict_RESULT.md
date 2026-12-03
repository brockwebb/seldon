SEL-118 (`ba8227a9`) can launch once this branch is on main. On this branch, `governing_unverified` returns `[]` for SEL-118's task file. Against the primary checkout it still returns the FAIL on sha256 `b497d1088160`, because main does not have ADDENDUM 02 yet. AD-020 ADDENDUM 01's family now passes `seldon prior-art verify`, with all 26 receipts passing (ledger event `0e1935cb`). Nothing held contradicts AD-020-R1. One factual slip in ADDENDUM 01 is recorded but not edited: it calls the chapter plan "factory DN-003", and the plan is critical-thinking-ai's DN-003.

# RESULT: SEL-121, AD-020 ADDENDUM 01 gets a passing prior-art verdict

Recall used: seldon:2026-12-01_SEL-082_ad034_addendum_19_gets_its_prior_art_verdict_from_held_work_so_sel081_which_it_governs_can_launch_RESULT. Its form was followed: mark each unsupported external item "from recall, not held; not relied on", keep every receipt in evidence files, and let verify commit the ledger before the addendum commit. ADDENDUM 01 is a committed note, so its section was completed by a new sibling addendum (AD-036-R7, as SEL-094 did for AD-032), not edited in place. The other hits (AD-020, AD-036-R1/R7/R13/R38, SEL-088, SEL-109) were read and did not change the approach.

Spend: 143,286 tokens at Part A's `part_complete` `b014cce2` (estimate 0.55M). Wall time 1,033 s. One Part. This task has no addendum. Network: none, and nothing was fetched.

## Step 1: verify before

`docs/evidence/sel121/verify_before.txt`: exit 2, FAIL on sha256 `b497d1088160`, recorded as event `5dfc061a`. The verify found no `### External` and no `### Internal` subsection. It ran unchanged and still failed, so the task went on.

## Step 2: ADDENDUM 01's items

ADDENDUM 01's section 2 has three bullets and no receipts:

| # | item | held? | outcome |
|---|---|---|---|
| 1 | Brod 2021, "Predicting as a learning strategy", quoted | **held**, in critical-thinking-ai's `critical-thinking-evidence` graph (`c52_brod2021predicting`) | quote checked against the parsed copy (`plain_text` offset 2108). It matches word for word. Cited as held. |
| 2 | no primary source of Feynman's method is held | confirmed: no hit in seldon-biblio or factory-kg | kept as ADDENDUM 01 states it |
| 3 | AD-037-R4 (one model's personas are one correlated instrument) | internal, line 206 of AD-037 | cited with receipts. The held external support is Mahbub and Feng, "Mitigating Self-Preference by Authorship Obfuscation" (seldon-biblio `aaai_v40i44_41105`). |

Added and marked **from recall, not held here; not relied on**: the attempt-before-instruction (pretesting / productive failure) literature, Kapur 2014 in particular. Bloom's taxonomy is held only as a catalog record (`bloom1956taxonomy`, no text), and ADDENDUM 02 says so.

To fetch later (step 4):
1. Kapur, M. (2014), "Productive failure in learning math", Cognitive Science 38(5). Critical-thinking-ai DN-003 cites it. Factory's FAC-171 found no open copy.
2. A primary source for Feynman's teaching method. Factory's FAC-171 found the hosts off the Network line.

**Brod 2021 has no library receipt, and why.** Running `seldon prior-art search --library --graph critical-thinking-ai/critical-thinking-evidence` returned `release_unavailable`, because that graph has no index manifest. Building the index (`python -m squiddy.index build --graph graphs/critical-thinking-evidence --pilot-only`, run in critical-thinking-ai) refused with FATAL "the encoder on disk is not the pinned instrument": torch is 2.10.0 against a pin of 2.14.0, and numpy is 1.26.4 against 2.5.3. Nothing was written to that repository. The held passage is therefore cited by the parsed file's path and sha256 (`b12986f9ba46`). Two internal receipts locate the notes that quote it: factory DN-018:136 and critical-thinking-ai DN-003:188. Building that index needs the pinned kit, which is the governed graph build recipe's repin. Once it is built, a library receipt for Brod can be added in a later addendum.

## Step 3: searches

One query at a time, through `/tmp/sel121/search.py`, which saved each result as it finished:

- **Library**, 7 queries over seldon-biblio and the shared library, plus 3 on `factory/factory-kg`.
  - The note cites the seldon-biblio and factory-kg receipts: 10 in total.
  - It does not cite the shared library's receipts. They come from `library_graph_20261203_sq178_relocate_2026-12-03.json`, which is NOT SEALED and verifies only while that export stays on disk. SEL-127 retains releases by count.
  - The evidence file keeps all of them.
- **Internal**, 9 queries with `--note` set to ADDENDUM 01, across the 11 registered repositories. Every query had at least one hit. The note carries the 16 receipts that returned hits; the empty ones are in the evidence file.
- Files: `docs/evidence/sel121/receipts_library.txt` and `docs/evidence/sel121/receipts_internal.txt`.

**Found:**
- seldon's April note, at line 21 and lines 25-30.
- factory DN-018 section 6, lines 133-143.
- critical-thinking-ai DN-003, lines 127-131 and 188-200. Line 131: "The 'Feynman technique' label is not used."
- AD-037-R4, line 206.
- AD-020 section 2.1, lines 47-48, and section 3.3, line 149.
- register records 00009, 00115, 00254, 00267 and 00502.

**Not found:** any held or internal work that argues for a blocking pedagogy gate, and any other note that names a prediction lens.

## Step 5: what changed

- New file: `docs/design/AD-020_ADDENDUM_02_addendum_01s_prior_art_completed_from_held_work.md`. It contains section 1 (what verify found, why the shared-library receipts are left out, and the DN-003 correction) and section 2 (`### External` and `### Internal`, with receipts).
- Unchanged: AD-020, ADDENDUM 01, every register record, all code and all tests. SEL-118's task file was not edited.
- The task's **Touches** line names ADDENDUM 01 and not the new ADDENDUM 02 file. The task allows "the note (or addendum)", and AD-036-R7 rules out editing ADDENDUM 01, so the new file is the addendum the task's step 5 calls for.

## Step 6: verify

- `docs/evidence/sel121/verify.txt`: exit 0, **PASS** on sha256 `b497d1088160`, with ADDENDUM 02 read as its sibling. All 26 receipts pass: 10 library and 16 internal.
- Verify committed the verdict itself, as ledger event `0e1935cb` in commit `3d0644aa`. A `--no-record` dry run had committed its query log first, in `6f2ce282`.
- The addendum and evidence follow in their own commit. The commit gate accepted that order, as it did for SEL-082 and SEL-094.

## Acceptance

- `test -f docs/evidence/sel121/verify.txt`: exit 0.
- `python -m seldon prior-art verify --no-record docs/design/AD-020_ADDENDUM_01_…md`: exit 0, PASS.

Both checks were run in this worktree before `part_complete`.
