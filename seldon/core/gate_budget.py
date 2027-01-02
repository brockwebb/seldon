"""SEL-174R (AD-034 ADDENDUM 34, AD-034-R56 to R59): the merge gate runs a budgeted share of the selected tests, the
scheduled run on main runs the rest, and what escapes is recorded, not staged as an alarm.

The field's split, as SEL-169's note section 3 and 7 (c) read it: a limited set before merge and everything after
merge. Elbaum, Rothermel and Penix 2014 (`elbaum2014cirts`, held) give the pre-merge selection this module builds:

- **What always runs (priority 1).** Algorithm 1, SelectPRETests (p. 5): a test suite runs before submit when it "(1)
  ha[s] been observed to fail within window Wf, (2) ha[s] not been executed within window We, or (3) [is] new", with
  "failure and execution windows ... assessed relative to both prior pre-submit and prior post-submit testing results".
  Here, since SEL-293 and SEL-337: the changed tests and R39's closure files run whatever they cost; the last gate's
  failures and what failed in any recorded gate within `failure_window_s` come first inside the budget, then the files
  the reach table does not hold and those no recorded gate ran within `execution_window_s`.
- **The rest (priority 2), up to the budget.** Algorithm 2's two levels (p. 6) order the rest after priority 1. Within
  a level Elbaum used no secondary criterion; it names random ordering of equal priorities as what "traditional
  coverage-based prioritization techniques" do (p. 6). The rest is taken in an order shuffled by a seed derived from
  the change set (the same change plans the same set), until the next file would pass `seconds`. The sources do not
  settle the within-level order or the fill rule; ADDENDUM 34 marks both.
- **The cost of a test file** is its unit seconds in the reach table (one pytest process, measured by the recorder).
- **What is left out runs after merge.** Elbaum p. 5: "Skipping passing test suites during pre-submit testing does not
  cause an extra load during post-submit testing as they will be executed then anyway"; p. 9: "delayed faults are still
  detected later". Here the later run is AD-034-R38's scheduled whole suite on main.

The sensors (ADDENDUM 34 section 5; the operator's words of 2026-12-06: "sensors that can see if something happens that
shouldn't. And it doesn't have to be a stop"):

- `escapes`: every scheduled run on main writes one `gate_budget_escape` per test file that failed there and was left
  out of a landed change's budgeted gate since the last green scheduled run. SEL-260: each carries how many changes
  the run charged for that file (`candidates`) and is `attributed` only when it is the one (Memon et al. 2017 p. 6);
  `escape_counts` counts the series by red run and file, for the reading.

SEL-260 (filing 17c131ea) adds `must_run` to the always-run set: test files that compare the code with a record kept
by hand (the serial transcript; the declared source readers), whose failures come from a kind of change, not from a
history the windows can see (`docs/evidence/first_red_scheduled_run_under_the_budget/`). SEL-381 (AD-034 ADDENDUM 70)
admits one more kind: a test that reads all of the source, which any changed module can break.
- `monitor_rows`: one row per budgeted gate run: predicted gate seconds, actual, the difference, the files left out;
  the difference's limits from its own history (an individuals chart, `stations.xmr_limits`).
- `reading`: the selected test-seconds per merge, long run beside a recent window, with the long run's natural process
  limits, the budget's range read from them, and whether the recent centre sits inside; written by the scheduled run
  as one `gate_budget_reading` event. Nothing reads either event to stop anything.

Statistical process control as held: Shewhart 1931 (`shewhart1931economic`, held as OCR in factory's library) sets
limits at the expected value plus and minus three standard deviations, "Experience indicates that t = 3 seems to be an
acceptable economic value" (p. 277), justified through Tchebycheff's inequality, which needs no distributional shape;
outside the limits "looking for an assignable cause is worth while" (p. 148). The standard deviation of individual
values is estimated from the mean moving range (Wheeler's individuals chart, which `stations.xmr_limits` already
computes): requires verification, no held copy.

SEL-293 (AD-034 ADDENDUM 51, Amendments 51.5 to 51.7) holds every plan to the budget, with or without a reach table.
Only changed test files and main's red ones run whatever they cost (a recent failure did too, until SEL-337);
`must_run`, the files outside the table and the files not run within We come next, inside the budget, then what the plan
selected, then (where the planner could not judge the change) the rest of the suite. Without a table a file's cost is
read from the newest whole run's per-test record (`whole_run_costs`).

SEL-329 (AD-034 ADDENDUM 60, Amendment 60.1): a file neither holds is charged what its own newest scoped gate took
(`scoped_run_costs`), and one never timed the median of those files, not the mean of all. Among the files outside the
table, the declared readers of a changed path are taken first.

SEL-337 (AD-034 ADDENDUM 62, Amendment 62.1): a file that failed lately comes first inside the budget and no longer runs
whatever it costs. In 14 days of five projects' gates that rule cost 38,810 test-seconds and caught no red the change had
caused that the budget would have left out (docs/evidence/gate_passed_reds/replay.md).

This module imports no dispatcher module at load, as `gate_plan` does not.
"""
from __future__ import annotations

import hashlib
import json
import random
import statistics
from datetime import datetime, timezone
from pathlib import Path

CONFIG_KEY = "budget"
#: The kind a plan names when the budget trimmed it.
KIND = "budget"
#: Part B step 3: one per test file a scheduled run on main failed that a landed change's budgeted gate left out.
EVENT_ESCAPE = "gate_budget_escape"
#: ADDENDUM 01 sections 1.4 and 3: the scheduled run's reading of the parameter's range, its drift, and the monitor.
EVENT_READING = "gate_budget_reading"
#: Every key of `dispatch.gate.budget` when it is a mapping. Each is required here, so no value is buried in code
#: (CLAUDE.md section 2); `gate_plan.load_gate_config` lays a project's own over `gate_defaults.yaml`'s first (SEL-303).
KEYS = ("seconds", "failure_window_s", "execution_window_s", "recent_window_s", "min_points")
#: Optional: the hypothesis ADDENDUM 34 states, which the scheduled run compares the record against once `after_merges`
#: budgeted merges are recorded; and SEL-260's `must_run`, the record checks.
OPTIONAL_KEYS = ("hypothesis", "must_run")
HYPOTHESIS_KEYS = ("after_merges", "gate_s_centre", "gate_s_lnpl", "gate_s_unpl")
#: SEL-260 (AD-034-R56 as amended): the keys of one `must_run` entry. `record` (required) names the record kept by hand
#: that the test compares the code with, or says that the test reads all of the source instead (SEL-381, ADDENDUM 70);
#: `when_changed` (optional) the path globs whose change makes that record stale, or can break such a test.
MUST_RUN_KEYS = ("record", "when_changed")
#: The reason an always-run file carries when `must_run` kept it.
MUST_RUN = "must_run"
#: The merge-path call sites whose records count as a change's gate (the scheduled run is main's, not a change's).
CHANGE_CALL_SITES = ("stop_gate", "regate", "merge_gate", "cli")
_EVENT_GATE_RUN = "gate_run"
_EVENT_FINISHED = "dispatch_finished"
_SCHEDULED = "scheduled"
_PASS, _TIMEOUT = "pass", "timeout"


class BudgetConfigError(ValueError):
    """`dispatch.gate.budget` does not load: the message names the key and what it holds."""


def _positive(value, where: str, allow_zero: bool = False) -> float:
    ok = not isinstance(value, bool) and isinstance(value, (int, float)) and (value >= 0 if allow_zero else value > 0)
    if not ok:
        raise BudgetConfigError(f"{where} must be a {'non-negative' if allow_zero else 'positive'} number, got {value!r}")
    return value


def load_config(value) -> dict | None:
    """`dispatch.gate.budget`, validated: None for `none` (absent is `none`: the plan is what SEL-171 made it).

    - `seconds`: the test-seconds (reach-table unit seconds) a scoped plan may run; the files of `WHATEVER_IT_COSTS`
      run whatever they cost, and the rest fills up to this;
    - `failure_window_s` (Elbaum's Wf): a selected test file that failed in any recorded gate this recently comes first
      inside the budget (SEL-337); 0 keeps only R31's last gate;
    - `execution_window_s` (Elbaum's We): a test file no recorded gate ran this recently comes early in the budget;
    - `recent_window_s`: the recent window the scheduled run's reading sets beside the long run, for drift;
    - `min_points`: how many points a chart needs before its limits are drawn (fewer: reported, not drawn);
    - `hypothesis` (optional): `{after_merges, gate_s_centre, gate_s_lnpl, gate_s_unpl}`, ADDENDUM 34's prediction,
      which the reading compares the record against once that many budgeted merges are recorded;
    - `must_run` (optional, SEL-260): `{test file: {record, when_changed?}}`, the test files that compare the code with
      a record a change must update by hand, or that read all of the source (SEL-381). A selected one comes next after
      the recent failures, when any changed path matches one of its `when_changed` globs or, without them, whenever
      selected. Loaded as `{}` when absent."""
    if value is None or value == "none":
        return None
    if not isinstance(value, dict):
        raise BudgetConfigError(f"dispatch.gate.budget must be `none` or a mapping with keys {list(KEYS)}, got {value!r}")
    unknown = sorted(set(value) - set(KEYS) - set(OPTIONAL_KEYS))
    missing = [k for k in KEYS if k not in value]
    if unknown or missing:
        raise BudgetConfigError(f"dispatch.gate.budget: unknown key(s) {unknown}, missing key(s) {missing}; the keys "
                                f"are {list(KEYS)}, each required, and {list(OPTIONAL_KEYS)} may be added "
                                f"(AD-034-R56)")
    out = {"seconds": _positive(value["seconds"], "dispatch.gate.budget.seconds"),
           "failure_window_s": _positive(value["failure_window_s"], "dispatch.gate.budget.failure_window_s",
                                         allow_zero=True),
           "execution_window_s": _positive(value["execution_window_s"], "dispatch.gate.budget.execution_window_s"),
           "recent_window_s": _positive(value["recent_window_s"], "dispatch.gate.budget.recent_window_s")}
    mp = value["min_points"]
    if isinstance(mp, bool) or not isinstance(mp, int) or mp < 2:
        raise BudgetConfigError(f"dispatch.gate.budget.min_points must be an integer of at least 2 (a moving range "
                                f"needs two points), got {mp!r}")
    out["min_points"] = mp
    hyp = value.get("hypothesis")
    if hyp is not None:
        if not isinstance(hyp, dict) or sorted(hyp) != sorted(HYPOTHESIS_KEYS):
            raise BudgetConfigError(f"dispatch.gate.budget.hypothesis must be a mapping with exactly the keys "
                                    f"{list(HYPOTHESIS_KEYS)}, got {hyp!r}")
        n = hyp["after_merges"]
        if isinstance(n, bool) or not isinstance(n, int) or n < 2:
            raise BudgetConfigError(f"dispatch.gate.budget.hypothesis.after_merges must be an integer of at least 2, "
                                    f"got {n!r}")
        out["hypothesis"] = {"after_merges": n, **{k: _positive(hyp[k], f"dispatch.gate.budget.hypothesis.{k}",
                                                                 allow_zero=True) for k in HYPOTHESIS_KEYS[1:]}}
    out["must_run"] = _load_must_run(value.get("must_run"))
    return out


def _load_must_run(value) -> dict:
    """`dispatch.gate.budget.must_run`, validated: `{}` when absent."""
    where = "dispatch.gate.budget.must_run"
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise BudgetConfigError(f"{where} must be a mapping of test file to {{record, when_changed}}, got {value!r}")
    out = {}
    for f, entry in value.items():
        if not isinstance(f, str) or not f.strip():
            raise BudgetConfigError(f"{where}: a key must be a test file's path, got {f!r}")
        if not isinstance(entry, dict):
            raise BudgetConfigError(f"{where}.{f} must be a mapping with `record` (and optional `when_changed`), "
                                    f"got {entry!r}")
        unknown = sorted(set(entry) - set(MUST_RUN_KEYS))
        if unknown:
            raise BudgetConfigError(f"{where}.{f}: unknown key(s) {unknown}; the keys are {list(MUST_RUN_KEYS)}")
        record = entry.get("record")
        if not isinstance(record, str) or not record.strip():
            raise BudgetConfigError(f"{where}.{f}.record must name the record the test checks, got {record!r}")
        got = {"record": record}
        if "when_changed" in entry:
            globs = entry["when_changed"]
            if (not isinstance(globs, list) or not globs
                    or not all(isinstance(g, str) and g.strip() for g in globs)):
                raise BudgetConfigError(f"{where}.{f}.when_changed must be a non-empty list of path globs (absent: "
                                        f"whenever selected), got {globs!r}")
            got["when_changed"] = list(globs)
        out[f] = got
    return out


# ================================================================================================ the history

def _ts(e: dict) -> datetime | None:
    raw = str(e.get("timestamp") or "")
    try:
        at = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    return at if at.tzinfo else at.replace(tzinfo=timezone.utc)


def ran_tests(q: dict) -> bool:
    """SEL-274 (REVIEW-016 F-16): whether the `gate_run` payload `q` is evidence that its files ran: it did not time out,
    and pytest reported a positive number of tests. A gate stopped at its deadline or at start-up ran an unknown part
    of them, and Elbaum's "not executed within We" must then hold.

    One full tier counts no tests: `gate_record` (`gate_record_rule.FULL_BY_RECORD`, squiddy's), whose reading is the
    line its command wrote, a pass only when every run passed. Its pass is the evidence; its other outcomes are not."""
    if q.get("outcome") == _TIMEOUT:
        return False
    n = q.get("tests_run")
    if isinstance(n, int) and n > 0:
        return True
    from seldon.core.gate_record_rule import FULL_BY_RECORD
    return (n is None and q.get("outcome") == _PASS
            and any(s.get("kind") == FULL_BY_RECORD for s in q.get("steps") or []))


def history(events: list) -> dict:
    """What the record says of each test file, from every `gate_run`, every call site (Elbaum p. 5: "relative to both
    prior pre-submit and prior post-submit testing results"): `{failed: {file: newest time it failed}, ran: {file:
    newest time a scoped gate ran it}, full: newest time a full gate ran every file}`.

    A full gate ran every test file; a scoped gate ran the files it lists (`tests`, after any budget); a gate `ran_tests`
    does not hold for ran none (SEL-274). A failed file is counted from any gate that names it. A load flake is
    counted as a failure (ADDENDUM 34 section 2.4): its cost is that the flaky file runs on the next selections that
    reach it, never that a fault is missed."""
    failed, ran, full = {}, {}, None
    for e in events:
        if e.get("event_type") != _EVENT_GATE_RUN:
            continue
        at = _ts(e)
        if at is None:
            continue
        q = e.get("payload") or {}
        for f in q.get("failed_files") or []:
            if f not in failed or failed[f] < at:
                failed[f] = at
        if not ran_tests(q):
            continue
        if q.get("tier") == "full":
            full = at if full is None or full < at else full
        else:
            for f in q.get("tests") or []:
                if f not in ran or ran[f] < at:
                    ran[f] = at
    return {"failed": failed, "ran": ran, "full": full}


def _last_ran(h: dict, f: str):
    xs = [x for x in (h["ran"].get(f), h["full"]) if x is not None]
    return max(xs) if xs else None


# ================================================================================================ the costs

#: How many whole runs back `whole_run_costs` looks for one whose per-test files are still on disk (gate logs are
#: runtime state and may be cleared). NO MEASURED BASIS: it bounds the reading, and a miss costs only an estimate.
WHOLE_RUNS_READ = 10


def _file_seconds(q: dict, primary) -> dict:
    """`{test file: seconds}` of one `gate_run` payload: the sum of each file's tests, from its order files under
    `primary`. `{}` when they are gone."""
    out: dict = {}
    for proc in (q.get("per_test") or {}).get("processes") or []:
        rel = (proc.get("order") or {}).get("path")
        path = Path(primary) / rel if rel else None
        if path is None or not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
                f, s = str(row["nodeid"]).split("::")[0], float(row["duration"])
            except (ValueError, KeyError, TypeError):
                continue   # a line cut short by a killed run: the other tests' times still stand
            out[f] = out.get(f, 0.0) + s
    return out


def whole_run_costs(events: list, primary) -> dict:
    """SEL-293 (AD-034-R56 as amended by Amendment 51.5): `{test file: seconds}` from the newest full gate whose
    per-test order files (SEL-094's `per_test`) can be read under `primary`, the sum of each file's tests; `{}` with
    none. A run that did not finish timed only part of the suite and is not read."""
    read = 0
    for e in reversed(events):
        q = e.get("payload") or {}
        if e.get("event_type") != _EVENT_GATE_RUN or q.get("tier") != "full" or not ran_tests(q):
            continue
        out = _file_seconds(q, primary)
        if out:
            return out
        read += 1
        if read >= WHOLE_RUNS_READ:
            break
    return {}


#: pytest's exit codes for a run that reached its end: all passed, or some failed. Any other was cut short.
_RAN_TO_ITS_END = (0, 1)


def scoped_run_costs(events: list, primary, wanted) -> dict:
    """SEL-329 (Amendment 60.1): `{test file: seconds}` for the files of `wanted`, each from the newest scoped gate that
    ran it to its end. The newest, because over five projects' gates its total came nearest the actual
    (docs/evidence/new_test_cost/estimators.md), and the budget is a total.

    A gate that timed out, whose per-test record is not whole, or whose pytest was interrupted is not read. Nor is a
    file's time from a gate it failed in: under `-x` or a failed fixture, it stopped early."""
    left, out = set(wanted), {}
    for e in reversed(events):
        if not left:
            break
        q = e.get("payload") or {}
        if e.get("event_type") != _EVENT_GATE_RUN or q.get("tier") != "scoped" or not ran_tests(q):
            continue
        here = left & set(q.get("tests") or []) - set(q.get("failed_files") or [])
        per_test = q.get("per_test") or {}
        if not here or per_test.get("status") != "recorded" or any(
                p.get("exitstatus") not in _RAN_TO_ITS_END for p in per_test.get("processes") or []):
            continue
        times = _file_seconds(q, primary)
        got = {f: times[f] for f in here if f in times}
        out.update(got)
        left -= set(got)
    return out


class Costs:
    """What each test file costs: its unit seconds in the reach table, else its seconds in the newest whole run, else
    its seconds in its newest scoped gate (`scoped`). A file with none of them is charged the median of `scoped`, else
    the median of the known costs (SEL-329, Amendment 60.1), and `default` (`dispatch.gate.file_cost_s`) where neither a
    table nor a whole run has timed the suite: a few quick files would otherwise price all of it."""

    def __init__(self, table, whole_run: dict, default: float, scoped: dict | None = None):
        suite = {**whole_run, **(table.seconds if table is not None else {})}
        self.known = {**(scoped or {}), **suite}
        self.unknown = statistics.median((scoped or suite).values()) if suite else float(default)

    def __call__(self, f: str) -> float:
        return self.known.get(f, self.unknown)

    def total(self, files) -> float:
        return sum(self(f) for f in files)


def costs_of(files, table, events: list, primary, default: float) -> Costs:
    """The costs of a plan's candidate `files`: the one place that says where each is read from. The scoped gates are
    read only for the files the table and the whole run do not hold."""
    whole = whole_run_costs(events, primary)
    held = set(whole) | set(table.seconds if table is not None else ())
    return Costs(table, whole, default, scoped_run_costs(events, primary, set(files) - held))


# ================================================================================================ the plan step

def _order(files: list, seed_text: str) -> list:
    """The priority-2 files in an order shuffled by a seed from the change set: deterministic for one change, and no
    file is favoured by its name (Elbaum p. 6 names random ordering of equal priorities as the traditional practice)."""
    seed = int(hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:16], 16)
    out = sorted(files)
    random.Random(seed).shuffle(out)
    return out


def _wall_per_test_second(events: list, seconds: dict) -> float | None:
    """The gate's wall seconds per test-second of the table, as the record holds it: the median, over passing scoped
    gate runs that name their tests, of their seconds over the table seconds of what they ran. None without one.
    This is the estimate the monitor checks against the actual (ADDENDUM 01 section 3), and it improves as the record
    grows. A full run is left out: its whole-suite start-up is not a scoped run's."""
    ratios = []
    for e in events:
        if e.get("event_type") != _EVENT_GATE_RUN:
            continue
        q = e.get("payload") or {}
        if q.get("tier") != "scoped" or q.get("outcome") != _PASS or not q.get("tests") or not q.get("seconds"):
            continue
        s = sum(seconds.get(f, 0.0) for f in q["tests"])
        if s > 0:
            ratios.append(float(q["seconds"]) / s)
    return round(statistics.median(ratios), 6) if ratios else None


def _must_run(tests: list, changed: list, must: dict) -> list:
    """SEL-260 (AD-034-R56 as amended): the candidate files `must_run` keeps. A file that is no candidate is never
    added (`must_run` is a priority among what the change reaches, not a slice); one with `when_changed` is kept only
    when a changed path matches one of its globs, in the planner's own glob grammar."""
    if not must:
        return []
    # Imported at call time: gate_plan imports this module at load.
    from seldon.core.gate_plan import glob_match
    out = []
    for f in tests:
        entry = must.get(f)
        if entry is None:
            continue
        globs = entry.get("when_changed")
        if globs is None or any(glob_match(c, g) for c in changed for g in globs):
            out.append(f)
    return out


#: AD-034-R56 as amended by Amendment 62.1 (SEL-337): `always` keys whose files run whatever they cost. Everything else is
#: taken inside the budget.
WHATEVER_IT_COSTS = ("changed_tests", "deleted_tests", "main_red")
#: SEL-337: a failure of the last gate, or of any recorded gate within `failure_window_s`, whoever's it was. SEL-391
#: (Amendment 72.1): and one of the branch's own that no later gate of the branch has run and passed, however old.
RECENT_RED = ("last_failed", "own_red", "failed_within_wf")
#: SEL-329 (Amendment 60.1): the plan's `always` key, and the reason, of a file outside the table that the change itself
#: names: a declared `source_readers` file whose glob matches a changed path. It comes first in class 4.
NEW_NAMED = "new_named"
#: The recent failures and classes 3 to 5, in their order: what is left out of them is a cause main's whole run is owed for.
FIRST_IN_BUDGET = (RECENT_RED, (MUST_RUN,), (NEW_NAMED,), ("not_in_table", "new"), ("not_run_within_we",))
#: SEL-303 (Amendment 55.3): the reason a file whose reach row was refused carries. It is not new, so it has no place in
#: class 4, but leaving it out is still a cause in `owed`.
ROW_REFUSED = "row_refused"
#: The plan's `always` key for the refused files that nothing connects to the change: taken after what was selected.
REFUSED_UNCONNECTED = "refused_unconnected"


def apply(p: dict, table, events: list, bcfg: dict, *, now: datetime | None = None, pool=(),
          costs: Costs | None = None) -> dict:
    """Hold a scoped plan `p` to the budget, in place, and return its `budget` block (also set as `p["budget"]`).

    The candidates are the plan's selected test files and `pool`, the rest of the suite where the planner could not
    judge the change (SEL-293, AD-034-R32 as amended). Candidates that cost no more than `seconds` all run. Otherwise
    they are taken in R56's order as Amendment 51.5 states it: the change's own test files and main's red ones whatever
    they cost; then the recent failures (SEL-337, Amendment 62.1), `must_run` (SEL-260), files outside the table (those
    the change names first), files not run within `execution_window_s`, the other
    selected files, the refused files nothing connects to the change (SEL-303, Amendment 55.3) and the pool, each class
    in `_order`, each file while the total stays within `seconds`. A plan with
    candidates runs at least one, the cheapest, so no gate passes having run nothing (R26). The files left out are named
    in the block, all of them; those of `FIRST_IN_BUDGET`, and every refused file, also under `always_left_out`."""
    now = now or datetime.now(timezone.utc)
    costs = costs or Costs(table, {}, 0.0)   # a caller that gives none is costed by the table alone
    selected = list(p.get("tests") or [])
    tests = sorted(set(selected) | set(pool))
    selected_s = round(costs.total(selected), 3)
    h = history(events)
    wf, we = bcfg["failure_window_s"], bcfg["execution_window_s"]
    always = p.get("always") or {}
    why: dict = {}

    def mark(f: str, reason: str) -> None:
        why.setdefault(f, []).append(reason)

    # SEL-264: `deleted_tests`, the readers and importers of a test file the branch deleted, run as a changed test does.
    here = set(tests)
    refused = set(table.refused_rows) if table is not None else set()
    for f in sorted(refused & set(selected)):
        mark(f, ROW_REFUSED)
    for key in ("changed_tests", "deleted_tests", "last_failed", "own_red", NEW_NAMED, "not_in_table", "main_red"):
        for f in always.get(key) or []:
            if f in here and not (key == "not_in_table" and f in refused):
                mark(f, key)
    for f in _must_run(tests, p.get("changed") or [], bcfg.get("must_run") or {}):
        mark(f, MUST_RUN)
    for f in tests:
        if table is not None and f not in table.units and f in selected and f not in refused:
            mark(f, "new")
        at = h["failed"].get(f)
        if at is not None and (now - at).total_seconds() <= wf:
            mark(f, "failed_within_wf")
        ran = _last_ran(h, f)
        if ran is None or (now - ran).total_seconds() > we:
            mark(f, "not_run_within_we")
    total = round(costs.total(tests), 3)
    block = {"seconds": bcfg["seconds"], "failure_window_s": wf, "execution_window_s": we,
             "selected_s": selected_s, "selected_files": len(selected)}
    if pool:
        block.update({"candidates_s": total, "candidate_files": len(tests)})
    if total <= bcfg["seconds"]:
        planned, left_out = tests, []
        block.update({"binding": False, "planned_s": total})
    else:
        order_seed = str(p.get("change_set") or p.get("commit") or "")
        must = {f for f, rs in why.items() if set(rs) & set(WHATEVER_IT_COSTS)}
        chosen, used = set(must), costs.total(must)
        classes = [{f for f, rs in why.items() if set(rs) & set(keys)} for keys in FIRST_IN_BUDGET]
        unconnected = set(always.get(REFUSED_UNCONNECTED) or []) & here
        for cls in classes + [set(selected) - unconnected, unconnected, set(tests)]:
            for f in _order(sorted(cls - chosen), order_seed):
                if used + costs(f) <= bcfg["seconds"]:
                    chosen.add(f)
                    used += costs(f)
        if not chosen:
            f = min(tests, key=lambda x: (costs(x), x))
            chosen, used = {f}, costs(f)
        planned, left_out = sorted(chosen), sorted(here - chosen)
        block.update({"binding": True, "planned_s": round(used, 3),
                      "order": "shuffled by the change set (Elbaum 2014 p. 6; ADDENDUM 34 marks it)",
                      "order_seed": order_seed})
    ratio = _wall_per_test_second(events, costs.known)
    out = set(left_out)
    block.update({"always_s": round(costs.total(why), 3),
                  "always": {f: why[f] for f in sorted(why)}, "planned_files": len(planned),
                  "left_out": left_out, "left_out_s": round(costs.total(left_out), 3),
                  "always_left_out": sorted(f for f in why if f in out),
                  "wall_per_test_s": ratio,
                  "predicted_wall_s": round(block["planned_s"] * ratio, 1) if ratio else None})
    p["tests"] = planned
    p["files_selected"] = len(planned)
    p["budget"] = block
    return block


# ================================================================================================ the sensors

def _budgeted_runs(events: list) -> list:
    return [e for e in events if e.get("event_type") == _EVENT_GATE_RUN
            and (e.get("payload") or {}).get("call_site") in CHANGE_CALL_SITES
            and isinstance((e.get("payload") or {}).get("budget"), dict)]


def _landed(payload: dict | None) -> bool:
    # `stations.finish_landed` is the one landed predicate (SEL-135); imported here, at call time, so this module
    # imports no dispatcher module at load.
    from seldon.core.stations import finish_landed
    return finish_landed(payload)


def escapes(events: list, scheduled: dict) -> list:
    """Part B step 3: the `gate_budget_escape` payloads for `scheduled` (a scheduled run's `gate_run` event, already in
    `events`): one per test file it failed that a budgeted gate of a change left out, where that change landed on main
    after its gate. The changes charged are those `scheduled`'s commit held and the newest green scheduled run's before it
    did not. Empty for a green run.

    SEL-294 (AD-034-R58 as amended by Amendment 53.3): changes land while a scheduled run is on, so which commit held a
    change is read from the runs' `landed_during`, not from the order of the records. Before, the red run charged a
    change that landed during it, and one that landed during the green run was never charged.

    SEL-274 (REVIEW-016 F-17): a file is not charged to a change whose later gate, before the landing, ran it (a full
    gate, or a scoped one that lists it, with `ran_tests`): what that gate saw is what the change merged on."""
    q = scheduled.get("payload") or {}
    failed = list(q.get("failed_files") or [])
    if not failed or q.get("outcome") == _PASS:
        return []
    idx = next((i for i, e in enumerate(events) if e is scheduled or
                (scheduled.get("event_id") and e.get("event_id") == scheduled.get("event_id"))), len(events))
    from seldon.core.gate_plan import clean_pass, landed_during
    window = [e for e in events[:idx] if e.get("event_type") in (_EVENT_GATE_RUN, _EVENT_FINISHED)]
    start, held_out = 0, set()          # the newest green run's place, and the landings before it that it did not hold
    for i, e in enumerate(window):
        p = e.get("payload") or {}
        if e.get("event_type") == _EVENT_GATE_RUN and p.get("call_site") == _SCHEDULED and clean_pass(p):
            start, held_out = i + 1, landed_during(e)
    not_here = landed_during(scheduled)
    landed_after: dict = {}
    charged = set()
    for i, e in enumerate(window):
        p = e.get("payload") or {}
        if e.get("event_type") == _EVENT_FINISHED and _landed(p):
            landed_after.setdefault(p.get("branch"), []).append(i)
            if (i >= start or e.get("event_id") in held_out) and e.get("event_id") not in not_here:
                charged.add(i)
    out, seen = [], set()
    for i, e in enumerate(window):
        p = e.get("payload") or {}
        if e.get("event_type") != _EVENT_GATE_RUN or p.get("call_site") not in CHANGE_CALL_SITES:
            continue
        b = p.get("budget")
        # SEL-293 (AD-034-R58 as amended): a gate that said it could not judge its change is charged with any file it
        # did not run, listed as left out or not.
        owed = bool(p.get("owed")) and p.get("tier") != "full"
        if not isinstance(b, dict) or not (b.get("left_out") or owed):
            continue
        landing = next((j for j in landed_after.get(p.get("branch"), []) if j > i), None)
        if landing not in charged:
            continue
        later = [r.get("payload") or {} for r in window[i + 1:landing] if r.get("event_type") == _EVENT_GATE_RUN]
        later = [r for r in later if r.get("branch") == p.get("branch") and r.get("call_site") in CHANGE_CALL_SITES
                 and ran_tests(r)]
        for f in failed:
            if any(r.get("tier") == "full" or f in (r.get("tests") or []) for r in later):
                continue
            missed = f in (b.get("left_out") or []) or (owed and f not in (p.get("tests") or []))
            if missed and (f, p.get("branch")) not in seen:
                seen.add((f, p.get("branch")))
                out.append({"test": f, "task_id": p.get("task_id"), "branch": p.get("branch"),
                            "change_set": p.get("change_set"), "budgeted_gate": e.get("event_id"),
                            "budget_seconds": b.get("seconds"), "scheduled_run": scheduled.get("event_id"),
                            "scheduled_commit": q.get("commit")})
    # SEL-260 (AD-034-R58 as amended): how many changes this run charged for the same file. Memon et al. 2017 (p. 6):
    # "Any of the N changelists between the P and F may have caused the breakage", and the culprit is known "for sure"
    # only when no other lies between; so a record is attributed exactly when it is its file's only candidate.
    per_file: dict = {}
    for row in out:
        per_file[row["test"]] = per_file.get(row["test"], 0) + 1
    for row in out:
        row["candidates"] = per_file[row["test"]]
        row["attributed"] = per_file[row["test"]] == 1
    return out


def escape_counts(events: list) -> dict:
    """SEL-260 (AD-034-R59 as amended): R58's escape series counted as one escape per red scheduled run and file it
    failed (12-14 wrote 14 records for two such escapes); `records` beside it, and `attributed`, the records that were
    their file's only candidate."""
    rows = [e.get("payload") or {} for e in events if e.get("event_type") == EVENT_ESCAPE]
    return {"red_runs": len({r.get("scheduled_run") for r in rows}),
            "files": len({(r.get("scheduled_run"), r.get("test")) for r in rows}),
            "records": len(rows), "attributed": sum(1 for r in rows if r.get("attributed") is True)}


def _xmr(values: list) -> dict:
    from seldon.core.stations import xmr_limits
    return xmr_limits(values)


def monitor_rows(events: list, min_points: int) -> dict:
    """ADDENDUM 01 section 3: one row per budgeted gate run (predicted gate seconds, actual, the difference, files left
    out), the difference's individuals-chart limits from its own history once `min_points` rows exist, and each row
    marked in or out of them. A row is a measurement; nothing reads it to stop anything."""
    rows = []
    for e in _budgeted_runs(events):
        q = e["payload"]
        b = q["budget"]
        pred, act = b.get("predicted_wall_s"), q.get("seconds")
        rows.append({"at": e.get("timestamp"), "gate_run": e.get("event_id"), "task_id": q.get("task_id"),
                     "call_site": q.get("call_site"), "outcome": q.get("outcome"), "binding": b.get("binding"),
                     "selected_s": b.get("selected_s"), "planned_s": b.get("planned_s"),
                     "left_out": len(b.get("left_out") or []), "predicted_wall_s": pred, "actual_wall_s": act,
                     "difference_s": (round(float(act) - float(pred), 1) if pred is not None and act is not None
                                      else None)})
    diffs = [r["difference_s"] for r in rows if r["difference_s"] is not None]
    chart = {"n": len(diffs), "drawn": len(diffs) >= min_points, "needs": min_points}
    if chart["drawn"]:
        chart.update(_xmr(diffs))
        for r in rows:
            if r["difference_s"] is not None:
                r["in_limits"] = chart["lnpl"] <= r["difference_s"] <= chart["unpl"]
    return {"rows": rows, "difference_chart": chart}


def _per_change(events: list) -> list:
    """`(time, selected_s, seconds)` per change set, its newest budgeted gate of a change: the selected test-seconds
    before the budget, and the gate's actual seconds."""
    newest: dict = {}
    for e in _budgeted_runs(events):
        q = e["payload"]
        at = _ts(e)
        if at is None:
            continue
        newest[q.get("change_set") or e.get("event_id")] = (at, float(q["budget"].get("selected_s") or 0.0),
                                                            float(q.get("seconds") or 0.0))
    return sorted(newest.values())


def reading(events: list, bcfg: dict, *, now: datetime | None = None) -> dict:
    """ADDENDUM 01 sections 1.3, 1.4 and 3, read by code on each scheduled run: the selected test-seconds per change,
    long run and recent window, each with its centre and natural process limits once `min_points` points exist; the
    budget's range read from the long run (its lower and upper natural limits, floored at 0: below the lower the budget
    binds on nearly every change, above the upper on nearly none); whether the recent centre sits inside the long run's
    limits (a move outside is recorded, it stops nothing); the monitor's difference chart; and, once the hypothesis's
    `after_merges` changes are recorded, their gate seconds beside it."""
    now = now or datetime.now(timezone.utc)
    pts = _per_change(events)
    mp = bcfg["min_points"]
    recent = [x for x in pts if (now - x[0]).total_seconds() <= bcfg["recent_window_s"]]

    def chart(xs: list) -> dict:
        vals = [x[1] for x in xs]
        out = {"n": len(vals), "drawn": len(vals) >= mp, "needs": mp}
        if out["drawn"]:
            out.update(_xmr(vals))
            out["median"] = round(statistics.median(vals), 3)
        return out

    long_c, recent_c = chart(pts), chart(recent)
    out = {"seconds": bcfg["seconds"], "recent_window_s": bcfg["recent_window_s"], "long_run": long_c,
           "recent": recent_c}
    if long_c["drawn"]:
        lo, hi = max(0.0, long_c["lnpl"]), long_c["unpl"]
        out["range"] = {"lower": round(lo, 3), "upper": round(hi, 3)}
        out["seconds_in_range"] = lo <= bcfg["seconds"] <= hi
        if recent_c["drawn"]:
            out["drift"] = {"recent_mean": recent_c["mean"],
                            "inside_long_run_limits": long_c["lnpl"] <= recent_c["mean"] <= long_c["unpl"]}
    out["monitor"] = monitor_rows(events, mp)["difference_chart"]
    out["escapes"] = escape_counts(events)
    hyp = bcfg.get("hypothesis")
    if hyp:
        gate_s = [x[2] for x in pts]
        out["hypothesis"] = dict(hyp)
        if len(gate_s) >= hyp["after_merges"]:
            got = _xmr(gate_s[-hyp["after_merges"]:])
            out["comparison"] = {"n": hyp["after_merges"], "actual": got,
                                 "centre_inside_predicted_limits": hyp["gate_s_lnpl"] <= got["mean"] <= hyp["gate_s_unpl"]}
    return out
