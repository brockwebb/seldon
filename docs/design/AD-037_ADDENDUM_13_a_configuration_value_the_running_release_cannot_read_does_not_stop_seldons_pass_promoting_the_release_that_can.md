# AD-037 ADDENDUM 13: a configuration value the running release cannot read does not stop seldon's pass from promoting the release that can

**Date:** 2026-12-07. **Status:** Accepted. Implemented by SEL-176
(`cc_tasks/2026-12-06_SEL-176_a_configuration_value_the_running_release_cannot_read_does_not_stop_the_dispatcher_from_promoting_the_release_that_can.md`
and its ADDENDUM 01).
**Reads, does not amend:** AD-037-R26 (a process runs the release it started with), R27 (`current` moves after a build
and a smoke), R29 (a pass that merged seldon's own code ends); AD-034-R30 (closed key lists under `dispatch.gate`);
DN-006 ADDENDUM_03 (a standing condition is recorded once). One new ruling, AD-037-R32.
**Code:** `seldon/core/dispatch.py` (`unreadable_keys`, `release_view`, `EVENT_CONFIG_UNREADABLE`);
`seldon/commands/dispatch.py` (`dispatch_once`, `_config_unreadable`, `_promote_under_lease`,
`_config_readable_again`; `_promote_release` now returns its outcome).
**Tests:** `tests/test_sel176_an_unreadable_config_value_does_not_stop_promotion.py`.
**Evidence:** `docs/evidence/sel176/` (`README.md`, the red run, the prediction, both replays, the log count, the
prior-art searches, the tools that made them).

## 1. Observed

Measured in `logs/seldon_dispatch.log` (`docs/evidence/sel176/count_before.txt`):

| merge | running release | passes ending rc=1 | message |
|---|---|---|---|
| SEL-171, 2026-12-07 ~02:37Z | `c73a75ec` | 3 (02:42:06Z, 02:47:08Z, 02:52:09Z) | `dispatch.gate.coverage_map must be one of ['none']` |
| SEL-175, 2026-12-07 06:08Z (`60de0bda`) | `b576053e` | 2 (06:13:47Z, 06:18:48Z) | `dispatch.gate.coverage_map: unknown key(s) ['record']` |

Each ended when the coordinator put the old value in the working file for one pass, uncommitted. Nothing launched
for 20 and 19 minutes. No pass wrote an event; the notifications the operator received described the repair (the
dirty tree it left), not the fault. Two earlier passes of the same family (2026-11-29 18:15Z and 11-30,
`dispatch.stations` unknown keys, `logs/dispatch/seldon_dispatch.20261201T161054Z.log`) came before releases existed;
AD-037 ADDENDUM 11 section 1 counts them, and R29 answered them. The task file's "first" was the fourth occurrence.

## 2. Cause

`dispatch once` called `load_dispatch_config` before anything else, and `_release_step` (R27's promotion) runs after
it. A merge that brings a `seldon.yaml` value together with the code that reads it is read, on the next pass, by the
release still running, which refuses it; the pass raises before the step that would promote the code that reads it.
Every following pass repeats it. Confirmed by the replay's before arm (section 6): release `c73a75ec` against main
`b576053e`, three passes, three `DispatchConfigError` at `dispatch.py` line 998, `current` unmoved.

**Other repositories.** A consumer's pass runs seldon's release against its own `seldon.yaml`. A consumer that sets a
value before the release that reads it has reached it meets the same refusal from the other side, every pass, and no
consumer pass promotes anything (R27: only seldon's own pass does). After this addendum it gets the same one line and
one record naming the key and the release, and it clears when seldon's pass promotes a release that reads the value
and the consumer's next fire starts on it (R26). When a release reaches consumers is SEL-161's question. The reverse
case (a new release that cannot read a consumer's existing value) is already caught before promotion by R27's smoke
(`dispatch status` in every dispatching repository).

## 3. Prior art

### Internal (first)

- **SEL-174 ADDENDUM 02**: land the code with the parameter off, switch it on after the release is promoted. The
  ordering rule done by hand, per task; this addendum stops one missed instance from stopping the line.
- **SEL-127's `release.keep`** (`seldon/commands/release.py`, `RETENTION_BLOCK`): placed at the top level of
  `seldon.yaml` "because no loader validates seldon.yaml's top-level keys ... so the release that is running when this
  key merges reads past it". **SEL-114's `SMOKE_TIMEOUT_S`**: a constant, not a key, for the same reason. Two
  workarounds of this fault, each local to one key.
- AD-037-R29 (SEL-127): a pass whose own merge changed `seldon.yaml` ends; the cure for the 11-29 case before
  releases. **AD-037 ADDENDUM 06** cites Postel's principle and RFC 9413's limits for R22: accept a second unambiguous
  form; never guess at an ambiguous one.

### Held (read)

- **RFC 9162** (Certificate Transparency 2.0), section 5, held as `doc_rfc9162_1` in the seldon-biblio graph: "JSON
  objects and URL parameters may contain fields not specified here to allow for experimentation. Any fields that are
  not understood SHOULD be ignored." Adopted for one reader: the release step.

### Named, not held (requires verification)

The task's Network is `none`, and neither the library nor the internal arm holds a copy
(`docs/evidence/sel176/prior_art_searches.txt`: eight queries, both arms).

- **Parallel change / expand and contract** (Sato, martinfowler.com, 2014): change an interface in compatible steps:
  the reader that understands the new form first, the writers that use it second, the old form removed last. Here the
  "reader first" step is the promotion; the fault is that the step depends on the migrated configuration.
- **Tolerant Reader** (Fowler 2011; Daigneau, *Service Design Patterns*, 2011): a consumer takes only what it needs
  and ignores the rest. **Postel's robustness principle** (RFC 761 section 2.10) and its critique, **RFC 9413**
  (2023): tolerance that is unbounded hides defects and lets them become permanent; fail visibly on what matters.
- **Feature flag default off** (the SEL-174 ADDENDUM 02 practice): unchanged and still the authoring rule.

**What the sources say, and what is done.** Order: code before configuration (parallel change), unchanged as the
authoring rule. A reader and a value it does not know: ignore it when it is not needed (RFC 9162, Tolerant Reader),
but do not make tolerance the general rule (RFC 9413). Detection: the reader says what it did not understand. So the
full loader stays strict (AD-034-R30's closed lists exist to catch a typed key), and only the release step, which
needs four keys, reads past the rest. The departure, stated: tolerance is not applied to the configuration as a whole.

## 4. Options

- **Chosen: on a refused block, the release step runs on a view of its four keys, then the pass ends.** Minimal: the
  normal path is unchanged, the strict loader keeps refusing, and the one step that ends the condition runs.
- **Make the loader ignore unknown keys.** Rejected: it does not cover the first form (a value of a known key), and it
  removes the check that catches a mistyped key in every project (RFC 9413's harm).
- **Run the release step before the load on every pass.** Equivalent in effect; rejected as a larger change to the
  path every pass takes, for no case the chosen one misses.
- **A merge-time check that a `seldon.yaml` change is readable by `current`.** Useful as a second line and named as a
  follow-up; on its own it would refuse SEL-171's and SEL-175's merges, not repair a pass that already meets one.

## 5. Hypothesis and refutation

With a `seldon.yaml` value the running release rejects and a newer package commit on the branch, the next pass of
seldon's own dispatcher promotes the newer release and ends 0, writing one `dispatch_config_unreadable` record that
names the key and the release; the pass after it runs the promoted release, which reads the configuration. No pass
ends rc=1 for this cause. Refuted if, in the replay, the pass with the change ends rc=1, does not promote, or the
release the console script then starts does not read the block. With no newer release (a value no release reads), the
pass still ends rc=1: a configuration defect stays loud.

## 6. Experiment (`docs/evidence/sel176/README.md`)

A throwaway `--shared` clone under `/tmp`, its own releases home, no remote, notifier replaced by `true`, registered
list naming the clone; the prediction was written first (`prediction.md`).

| case | arm | running | passes | rc | `current` after |
|---|---|---|---|---|---|
| SEL-171 | before | `c73a75ec` | 3 | 1, 1, 1 | `c73a75ec` |
| SEL-171 | after | `c73a75ec` + this change | 1 | 0 (`release_promoted`) | `b576053e` |
| SEL-171 | after | `b576053e` (console script on `current`) | `dispatch status` | 0 | |
| SEL-175 | before | `b576053e` | 3 | 1, 1, 1 | `b576053e` |
| SEL-175 | after | `b576053e` + this change | 1 | 0 (`release_promoted`) | `cb8ea887` |
| SEL-175 | after | `cb8ea887` | `dispatch status` | 0 | |

The hypothesis stands. The keys recorded were `dispatch.gate.coverage_map` and `dispatch.gate.coverage_map.record`.
Each promotion printed `old releases NOT removed: the leases of seldon cannot be read`: retention reads the leases with
the running code and skips on any error (SEL-127, never removing on a guess); the next promotion retains as usual.

## 7. Ruling

- **AD-037-R32. When the running release cannot read a project's `dispatch:` block, `dispatch once` prints one line naming the key(s) and the release, writes one `dispatch_config_unreadable` record per condition, and, in seldon's own checkout with the kill switch off and under the pass lease, runs the release step on the block's `enabled`, `stop_file`, `lease_file` and `branch` (and `notify` when valid) alone; the pass ends 0 when it promoted a release and otherwise re-raises, so a value no release reads still ends rc=1.**
  The key is read from the refusal's message (`unreadable_keys`: `dispatch.<path>`, joined to each name an `unknown
  key(s)` list gives); the record carries the message, `key`, `keys`, `release` (12 characters, or `live checkout`),
  `release_sha` and `code`. A condition is the (keys, release, message) triple, held in `config_unreadable.json` beside
  the pass lease; the first pass that reads the block removes it and prints one line. A record the store cannot take
  is printed and retried by the next pass; it does not stop the promotion. A dry run prints the line only. Nothing
  else of a pass runs on the view: no sweep, reconcile, cadence or launch. The pass's `outcome` is `refused`,
  `outcome_detail` `config_unreadable`. No stop, alert or notification is added: the record is the sensor.

## 8. Monitoring

The number: passes of seldon's dispatcher ending rc=1 on `DispatchConfigError` while a newer package commit was on the
branch. Before: 3 (SEL-171) and 2 (SEL-175). Predicted after: 0. Read from `logs/seldon_dispatch.log` with
`docs/evidence/sel176/tools/count_config_error_passes.py`, and from the store's `dispatch_config_unreadable` records,
each of which should be followed within one poll interval by a `release_promoted`.

## 9. Not in this addendum

1. A merge-time check that the merged `seldon.yaml` is readable by `current` (section 4, last option).
2. `load_project_config` (in `_open_project`, before this code) validates `event_store:`; a future top-level block it
   validates would meet the same fault one step earlier. None does today.
