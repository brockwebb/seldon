"""SEL-215 Part A step 3, zero tokens: replay the study's rule over each time-bound red in seldon's gate records.

Read-only. Input: the JSON lines `runs.py` wrote (one per test case of each `gate_run` JUnit since 2026-12-01),
`ceilings_by_test.json` (step 2) and the hand-classed list below. Output: markdown on stdout, and a JSON summary
beside this script's parent (`replay_summary.json`).

Which reds are replayed. A red (JUnit `failure` or `error`) is **time-bound** when its message names a bound in
seconds or a wait that ran out (TIMING below), or when DIAG-006 / DIAG-008 classed that red T from a record
(CLASSED_T below, each with its source). A gate with more than MASS_RED failed tests is a broken tree, not a slow
hour (one gate, f3515640's of 2026-12-04T19:43, failed 70 tests with `IndexError` and record-reconcile asserts); its
reds are listed and not replayed. A red is in scope only if the same test passed in some other gate whose tree held
the same test file (git blob at the two gates' commits equal: "an unchanged tree" for the test); a same-`tree` pair
is counted beside it.

The rule replayed (the study's, as AD-034 ADDENDUM 23 adopted it):
  - Berndt, Baltes and Bach 2024, Eq. (4): the timeout lies in [mean(T), 2 * max(T)] over the test's earlier
    passing executions; the optimum inside it needs a cost per rerun and a breakage probability the record does not
    hold, so the replay takes the interval's top, 2 * max, which AD-034-R50 adopted as its point to stop.
  - AD-034-R50's sample rule: only passing runs are samples, in time order, earlier than the red.
  - R50's look (RFC 6298: SRTT + 4 RTTVAR, alpha 1/8, beta 1/4) is shown beside it.
A red "ran inside" the computed ceiling when its recorded seconds are at or below it. The red's seconds are a lower
bound on what that run would have needed (the test stopped itself at its own ceiling), so "inside" is necessary for
the run to have passed under the computed ceiling, not sufficient; "outside" means it would have failed under it too.

    python docs/evidence/test_ceilings/tools/replay.py <runs.jsonl> <ceilings_by_test.json> <unused, kept for the call form>
"""
import json
import re
import statistics
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

MASS_RED = 10
TIMING = re.compile(r"not settled after|timed out|timeout|TimeoutExpired|could not take .* in \d|after \d+(\.\d+)? ?s\b"
                    r"|deadline|ceiling", re.I)
# reds classed T by DIAG-006 (docs/evidence/diag006/mechanism.txt rows T) from a record, whose own message does not
# name the bound: (file, test, task8) -> source
CLASSED_T = {
    ("test_dispatch_parallel.py", "test_a_supervisor_killed_alone_has_its_orphaned_session_terminated", "9b2e3ae0"):
        "DIAG-008 README section 5 (the session not yet terminated when the test read the finish)",
    ("test_sel175_the_scheduled_run_re_records_the_reach_table.py", "test_the_wall_ceiling_starts_no_new_unit_and_keeps_the_rows", "21c38a01"):
        "DIAG-008 README section 5 (a 0.1 s wall ceiling passed before the first unit started)",
    ("test_sel175_the_scheduled_run_re_records_the_reach_table.py", "test_the_wall_ceiling_starts_no_new_unit_and_keeps_the_rows", "048c8757"):
        "DIAG-008 README section 5 (SEL-191's Stop gate; the same 0.1 s ceiling)",
    ("test_sel054_identity_and_controls.py", "test_every_installed_limit_refuses_its_planted_request", "e51134eb"):
        "DIAG-006 mechanism row 50 (DIAG-008 README lines 167 to 173)",
    ("test_sel054_identity_and_controls.py", "test_every_installed_limit_refuses_its_planted_request", "0c6c975e"):
        "same test, second red, same message as row 50 (not in DIAG-006's window)",
    ("test_sel149_a_filing_leaves_no_registered_uncommitted_file.py", "test_a_commit_that_meets_the_lock_past_its_bound_leaves_the_file_untracked_never_staged", "a5e1a91c"):
        "SEL-154's RESULT (a 0.8 s Timer against two 0.4 s waits; DIAG-006 row 42)",
    ("test_sel149_a_filing_leaves_no_registered_uncommitted_file.py", "test_a_commit_that_meets_the_lock_past_its_bound_leaves_the_file_untracked_never_staged", "fcf6659d"):
        "SEL-154's RESULT (DIAG-006 row 43)",
}


def rto(samples):
    srtt = rttvar = None
    for r in samples:
        if srtt is None:
            srtt, rttvar = r, r / 2
        else:
            rttvar = 0.75 * rttvar + 0.25 * abs(srtt - r)
            srtt = 0.875 * srtt + 0.125 * r
    return max(1.0, srtt + 4 * rttvar) if srtt is not None else None


_blob_cache = {}


def blob(primary, commit, path):
    key = (commit, path)
    if key not in _blob_cache:
        r = subprocess.run(["git", "rev-parse", "--verify", "-q", f"{commit}:tests/{path}"],
                           capture_output=True, text=True, timeout=30)
        _blob_cache[key] = r.stdout.strip() or None
    return _blob_cache[key]


def main() -> int:
    runs_path, ceil_path, primary = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    carried = {}
    for k, vs in json.loads(ceil_path.read_text()).items():
        nums = [float(v) for v in vs if re.fullmatch(r"[0-9.]+", v)]
        carried[k] = (max(nums) if nums else None, vs)
    by_test = defaultdict(list)
    gate_reds = defaultdict(int)
    for line in runs_path.open(encoding="utf-8"):
        r = json.loads(line)
        if r["outcome"] == "skipped":
            continue
        base = r["test"].split("[")[0]
        r["key"] = f"{r['file']}::{r['test']}"
        r["base"] = f"{r['file']}::{base}"
        by_test[r["key"]].append(r)
        if r["outcome"] != "pass":
            gate_reds[r["run_id"]] += 1

    rows, mass, other_reds = [], [], []
    for key, rs in by_test.items():
        rs.sort(key=lambda x: x["ts"])
        for i, r in enumerate(rs):
            if r["outcome"] == "pass":
                continue
            t_name = r["test"].split("[")[0]
            hand = CLASSED_T.get((r["file"], t_name, r["task"]))
            timing = bool(TIMING.search(r["message"])) or hand is not None
            if gate_reds[r["run_id"]] > MASS_RED:
                mass.append(r)
                continue
            if not timing:
                other_reds.append(r)
                continue
            red_blob = blob(primary, r["commit"], r["file"]) if r.get("commit") else None
            greens = [g for g in rs if g["outcome"] == "pass"]
            same_file = [g for g in greens if g.get("commit") and red_blob and blob(primary, g["commit"], g["file"]) == red_blob]
            same_tree = [g for g in greens if g.get("tree") and g["tree"] == r.get("tree")]
            before = [g["seconds"] for g in rs[:i] if g["outcome"] == "pass"]
            stop = 2 * max(before) if before else None
            look = rto(before)
            cap = carried.get(r["base"], (None, []))
            rows.append({
                "key": key, "ts": r["ts"][:16], "task": r["task"], "tier": r["tier"], "red_s": r["seconds"],
                "load1": (r.get("load1_start"), r.get("load1_end"), r.get("cpu_count")),
                "n_before": len(before), "median_before": statistics.median(before) if before else None,
                "max_before": max(before) if before else None, "look": look, "stop": stop,
                "inside": (r["seconds"] <= stop) if stop else None,
                "green_same_file": len(same_file), "green_same_tree": len(same_tree),
                "all_greens": len(greens), "carried": cap[0], "carried_all": cap[1],
                "basis": hand or ("message: " + TIMING.search(r["message"]).group(0)),
                "message": r["message"][:140].replace("\n", " ").replace("|", "/"),
            })

    in_scope = [x for x in rows if x["green_same_file"] > 0]
    print("# Replay: the study's ceiling against each time-bound red in seldon's gate records since 2026-12-01\n")
    print("Generated by `docs/evidence/test_ceilings/tools/replay.py` over `runs.py`'s extract (zero tokens). Method and "
          "the rule replayed are in the script's docstring; the summary is in `replay_summary.json`.\n")
    print(f"- test runs read: {sum(len(v) for v in by_test.values())} (skipped runs left out), tests: {len(by_test)}")
    print(f"- reds in gates with more than {MASS_RED} reds (a broken tree; not replayed): {len(mass)} in "
          f"{len({m['run_id'] for m in mass})} gate(s)")
    print(f"- other reds whose message names no bound and no record classes T (not replayed): {len(other_reds)}")
    print(f"- time-bound reds: {len(rows)}; with a green of the same test file in another gate (in scope): "
          f"{len(in_scope)}; of those, with a green on the very same tree: {sum(1 for x in in_scope if x['green_same_tree'])}\n")
    print("| test | red at (task) | tier | load1 start/end of cpus | carried ceiling (s) | greens before: n, median, max (s) | RFC 6298 look (s) | study's ceiling 2 x max (s) | red ran (s) | inside? | greens same file / tree / all | basis |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    f = lambda v: "-" if v is None else f"{v:.1f}"
    for x in sorted(rows, key=lambda x: x["ts"]):
        l1 = x["load1"]
        print(f"| `{x['key'][:110]}` | {x['ts']} ({x['task']}) | {x['tier']} | {f(l1[0])}/{f(l1[1])} of {l1[2]} | "
              f"{', '.join(x['carried_all']) if x['carried_all'] else '-'} | {x['n_before']}, {f(x['median_before'])}, "
              f"{f(x['max_before'])} | {f(x['look'])} | {f(x['stop'])} | {x['red_s']:.1f} | "
              f"{'-' if x['inside'] is None else ('yes' if x['inside'] else 'NO')} | {x['green_same_file']} / "
              f"{x['green_same_tree']} / {x['all_greens']} | {x['basis'][:90]} |")
    decided = [x for x in in_scope if x["inside"] is not None]
    inside = sum(1 for x in decided if x["inside"])
    print(f"\n**Found:** of {len(in_scope)} in-scope time-bound reds, {len(decided)} had earlier greens to compute from; "
          f"{inside} ran inside the study's ceiling ({(inside / len(decided) * 100 if decided else 0):.0f} %).\n")

    # Refutation 2: computed ceiling against the carried one, over every test that carries one and has greens.
    ratios = []
    for base, (cap, vs) in carried.items():
        if not cap:
            continue
        g = [r["seconds"] for k, rs in by_test.items() for r in rs
             if r["base"] == base and r["outcome"] == "pass"]
        if not g:
            continue
        ratios.append((base, len(g), max(g), 2 * max(g), cap, 2 * max(g) / cap if cap else None))
    over5 = [x for x in ratios if x[5] is not None and x[5] > 5]
    print("## The computed ceiling against the ceiling each test carries now\n")
    print(f"Tests that carry a numeric ceiling and have greens on record: {len(ratios)}. Computed (2 x the longest "
          f"green, whole test) over five times the largest ceiling it carries: {len(over5)} "
          f"({(len(over5) / len(ratios) * 100 if ratios else 0):.0f} %). The two are not the same quantity: the "
          "record holds a test's whole seconds, the carried ceiling bounds one wait inside it, so the computed one is "
          "an upper bound on what a per-wait ceiling computed the same way would be.\n")
    print("| test | greens | longest green (s) | 2 x longest (s) | largest carried (s) | ratio |")
    print("|---|---|---|---|---|---|")
    for x in sorted(ratios, key=lambda x: -(x[5] or 0)):
        print(f"| `{x[0][:110]}` | {x[1]} | {x[2]:.1f} | {x[3]:.1f} | {x[4]:g} | {x[5]:.2f} |")
    summary = {"rows": rows, "in_scope": len(in_scope), "decided": len(decided), "inside": inside,
               "ratios_n": len(ratios), "ratios_over5": len(over5), "mass_reds": len(mass),
               "other_reds": [(r["key"], r["ts"][:16], r["task"], r["message"][:120]) for r in other_reds]}
    (Path(__file__).resolve().parent.parent / "replay_summary.json").write_text(json.dumps(summary, indent=1, default=str))
    print("\n## Reds not replayed\n")
    print("Reds whose message names no bound and that no record classes T:\n")
    for r in sorted(other_reds, key=lambda r: r["ts"]):
        print(f"- {r['ts'][:16]} ({r['task']}, {r['tier']}) `{r['key'][:110]}`: {r['message'][:120].replace(chr(10), ' ')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
