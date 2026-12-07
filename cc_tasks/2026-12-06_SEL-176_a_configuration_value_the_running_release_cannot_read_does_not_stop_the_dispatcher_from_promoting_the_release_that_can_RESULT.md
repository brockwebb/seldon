# RESULT: SEL-176, a configuration value the running release cannot read does not stop the dispatcher from promoting the release that can

**Done: Parts A and B are built, tested and committed on this branch. The hypothesis was tested in two replays and
held in both.**

- **The cause is confirmed.** `dispatch once` loaded the whole `dispatch:` block before its release step. A merge that
  added a value only the new code reads therefore stopped every pass before the step that would promote that code.
  - The log shows it: 3 passes ended rc=1 at SEL-171 and 2 at SEL-175 (`docs/evidence/sel176/count_before.txt`).
  - The replays' before arms show it again: 3 of 3 passes, in each case.
- **The change (AD-037-R32).** When the running release cannot read the block, the pass:
  - prints one line naming the key and the release;
  - writes one `dispatch_config_unreadable` record per condition;
  - in seldon's own checkout, runs the release step on the four keys it reads.
  The pass ends 0 only when it promoted. The strict loader is unchanged, so a value no release reads still ends rc=1.
- **The experiment.** Two replays, each in a throwaway clone, against the prediction written first:
  - SEL-171 (`c73a75ec` against `b576053e`): the pass promoted `b576053e` and ended 0. The release the console script
    started next read the block.
  - SEL-175 (`b576053e` against `60de0bda`): the pass promoted `cb8ea887` and ended 0, the same promotion the operator
    made by hand at 06:23Z.
- **The occurrence count is 4, not 1.** The task's Failure class says "first" and ADDENDUM 01 says twice. The log also
  holds 11-29 and 11-30, before releases existed; AD-037 ADDENDUM 11 counted those two and R29 answered them.

**Date:** 2026-12-07. **Task:** `cc_tasks/2026-12-06_SEL-176_a_configuration_value_the_running_release_cannot_read_does_not_stop_the_dispatcher_from_promoting_the_release_that_can.md`
(`029bd3b7`) and its ADDENDUM 01, both read before starting. **Decision:**
`docs/design/AD-037_ADDENDUM_13_a_configuration_value_the_running_release_cannot_read_does_not_stop_seldons_pass_promoting_the_release_that_can.md`
(AD-037-R32; register accept event pending in `docs/decisions/register/pending/`; `seldon decision check`: clean).
**Evidence:** `docs/evidence/sel176/README.md`.

Recall used: seldon:AD-037-R26

AD-037-R26 shaped both the design and the experiment. Under R26 the process that runs the next pass reads `current`
once, at its start. So a pass that promotes can simply end, and the next pass is the new release. The replay's
"pass after" is therefore the console script on `current`, not code set up by hand. The other hits were not used.

## Part A

1. **Cause, from the code and the log.**
   - Before: `seldon/commands/dispatch.py` `dispatch_once` called `D.load_dispatch_config` first. `_release_step`
     ran later, under the pass lease.
   - The tracebacks of both occurrences point to that first line (line 998 in `c73a75ec` and `b576053e`).
   - `count_before.txt` lists every pass in seldon's dispatch logs that ended on `DispatchConfigError`:
     - 02:42:06Z, 02:47:08Z and 02:52:09Z (`coverage_map must be one of ['none']`);
     - 06:13:47Z and 06:18:48Z (`coverage_map: unknown key(s) ['record']`);
     - two `dispatch.stations` unknown-key passes on 11-29 and 11-30.
   - **Other repositories can meet it.** A consumer's pass reads its own `seldon.yaml` with seldon's release. A
     consumer that sets a value before the release that reads it reaches it fails every pass in the same way.
   - No consumer pass promotes anything (R27). After this change such a pass gets the same line and record. The
     condition clears once seldon's pass promotes a release that reads the value and the consumer's next fire starts
     on it (R26). When a release reaches consumers is SEL-161's question.
   - The reverse case (a new release that cannot read a consumer's existing value) is already caught before promotion
     by R27's smoke.
2. **Prior art.**
   - Eight queries, both arms (`prior_art_searches.txt`): the task's five, plus "tolerant reader", "unknown key
     configuration" and "robustness principle". Two follow-up library queries were also recorded by the tool as
     commits `a2a45bfc` and `06f68bff`.
   - **Held and read:** RFC 9162 section 5 (`doc_rfc9162_1`, block 305): "Any fields that are not understood SHOULD be
     ignored."
   - **Named, not held (requires verification):** parallel change (expand and contract), Tolerant Reader, Postel's
     principle and its critique in RFC 9413. Network is `none`, and neither arm holds a copy.
   - **Internal:**
     - SEL-174 ADDENDUM 02 (code first, switch-on later);
     - two earlier one-key workarounds of this fault: `release.keep` placed at the top level, and `SMOKE_TIMEOUT_S`
       kept as a constant;
     - AD-037-R29.
   - **What the sources say, and what was done:**
     - Order: code before configuration. That stays the rule for writing tasks.
     - A value the reader does not know: ignore it where it is not needed.
     - Tolerance: not as a general rule (RFC 9413).
     - So only the release step reads tolerantly, and the full loader stays strict.
3. **Addendum.** AD-037 ADDENDUM 13 holds:
   - the hypothesis, with its refutation condition (section 5);
   - the options considered: loosening the loader (rejected, since it does not cover the first form and it removes the
     typo check), running the release step first on every pass (rejected as larger), and a merge-time check (a
     follow-up).

## Part B

1. **Failing test first.** `tests/test_sel176_an_unreadable_config_value_does_not_stop_promotion.py`. The red run on
   main's code is `docs/evidence/sel176/red_run_before_fix.txt`: 6 failed, 2 passed. The 2 that passed are the
   kill-switch guards, which hold before and after.
   - The main test is parametrized over **both forms** (ADDENDUM 01 item 1):
     - a value of a known key (`dispatch.gate.coverage_map`);
     - an unknown key in a closed block (`dispatch.stations.<new key>`).
   - It runs the real `dispatch once` against a scratch project that is its own seldon checkout, with a newer
     `seldon/` commit. It asserts four things:
     - rc 0;
     - one record whose `key` is the planted key and whose `release` is the running release;
     - `release_promoted` to the newer commit;
     - the pass after it (with the newer loader) reads the block and prints that the condition cleared.
   - Further tests:
     - with no newer release, the pass still raises, and two passes write one record;
     - a consumer pass promotes nothing and still records the key;
     - STOP and `enabled: false` promote nothing;
     - a dry run records nothing;
     - a record the store cannot take does not stop the promotion (added after the replay's first attempt, below);
     - the key parser on both messages, verbatim from the log.
2. **The change** (commit `5cd61214`):
   - `seldon/core/dispatch.py`: `unreadable_keys`, `release_view`, `EVENT_CONFIG_UNREADABLE`,
     `CONFIG_UNREADABLE_STATE_FILE`, `CONFIG_UNREADABLE_DETAIL`.
   - `seldon/commands/dispatch.py`: the `try` around the load in `dispatch_once`, plus `_config_unreadable`,
     `_promote_under_lease` and `_config_readable_again`. `_promote_release` now returns its outcome.
   - **The one line**, e.g. from the replay: `dispatch: release 66cda410c4e6 cannot read the configuration:
     dispatch.gate.coverage_map.record: <message> (AD-037-R32)`.
   - **The record** carries `key`, `keys`, `release`, `release_sha`, `message` and `code`.
   - **Both occurrences would have produced it**, with keys `dispatch.gate.coverage_map` and
     `dispatch.gate.coverage_map.record`. Both replays did produce it (`replay_sel171/`, `replay_sel175/`). Before
     this change, five failed passes left a traceback and no record.
3. **The experiment** (`docs/evidence/sel176/README.md`; prediction in `prediction.md`, written before the run).

   | case | arm | predicted | actual |
   |---|---|---|---|
   | SEL-171 | before, 3 passes on `c73a75ec` | rc=1 each | rc=1, 1, 1 |
   | SEL-171 | after, pass 1 on `c73a75ec` + change | rc=0, promoted `b576053e` | rc=0, `release_promoted` -> `b576053e` |
   | SEL-171 | after, `dispatch status` on `current` | rc=0 | rc=0 under `b576053e` |
   | SEL-175 | before, 3 passes on `b576053e` | rc=1 each | rc=1, 1, 1 |
   | SEL-175 | after, pass 1 on `b576053e` + change | rc=0, promoted `cb8ea887` | rc=0, `release_promoted` -> `cb8ea887` |
   | SEL-175 | after, `dispatch status` on `current` | rc=0 | rc=0 under `cb8ea887` |

   **The replay's departures from a real pass**, each stated in the evidence README:
   - The notifier was replaced by `true`, and the registered list names only the clone.
   - The sibling checkouts were linked beside the clone.
   - "The pass after" was `dispatch status`, not `dispatch once`. A real pass from a clone would act on the graph the
     clone's configuration names.

   **Two earlier attempts are not the evidence:**
   - **The first attempt found a defect, now fixed and tested.** The clone lacked `refs/seldon/events`, so writing the
     new record raised and stopped the promotion. The record is now behind a bulkhead: its failure is printed and the
     next pass retries it.
   - **The second was held on the replay's own setup:** `standing_band_ref` `../squiddy/...` did not exist beside
     `/tmp`.

   **Not predicted:** each promotion printed `old releases NOT removed: the leases of seldon cannot be read`. Retention
   reads leases with the running code and skips on any error (SEL-127: nothing is removed on a guess). The next
   promotion cleans up as usual.
4. **Monitoring.** The record is the sensor. No stop, alert or check-in was added.
   - **The number:** passes of seldon's dispatcher that end rc=1 on `DispatchConfigError` while a newer package commit
     is on the branch.
     - Before: 3 at the first occurrence and 2 at the second.
     - Predicted after: 0. The replays measured 0 in both cases.
   - **Where it is read:**
     - `logs/seldon_dispatch.log`, with `docs/evidence/sel176/tools/count_config_error_passes.py`;
     - the store's `dispatch_config_unreadable` records, each of which should be followed by a `release_promoted`
       within one poll interval.

## Checks

- Part A: `test -d docs/evidence/sel176`: present. Recorded with `seldon dispatch part-complete --part A`.
- Part B: `python -m pytest tests/test_sel176_an_unreadable_config_value_does_not_stop_promotion.py -q -p
  no:cacheprovider`: 9 passed.
- Neighbouring files (SEL-114 promotion, release pin and supervisor lost; SEL-145; SEL-127; the serial transcript;
  SEL-022): 62 passed.
- Scoped gate (`seldon gate run`, 90 of 325 test files) on `5cd61214`: **pass**, 1,436 tests in 1,740 s, `gate_run`
  record `fb67645b`. The full tier is the dispatcher's to run at merge.

## Stop conditions

- **`seldon.yaml` is unchanged on this branch.** The replay's two edits were made in the throwaway clone only.
- **The experiment did not refute the hypothesis.**
- **No session was stopped for spend.**

## Not done, and follow-ups (AD-037 ADDENDUM 13 section 9)

1. **A merge-time check** that a merged `seldon.yaml` is readable by `current`, as a second line of defence.
2. **`load_project_config`** (in `_open_project`, before this code) validates only `event_store:`. A future top-level
   block it validates would meet the same fault one step earlier.
3. **The task file's `Failure class` line says "first".** This RESULT and the addendum correct it to four occurrences
   of one family. The task file itself is not edited.
