"""SEL-242 Part A step 5: each candidate's seconds, from this directory's recorded data only.

Inputs (all in this directory):
- `tree_state_split.jsonl`: measure_plugin.py over eleven whole-pass files at six workers (the share sample);
- `launch_split.jsonl`: the same plugin over tests/test_dispatch_launch.py alone, serial (the alone sample);
- `reach_shares.txt`: reach_share.py's seconds selected by a change to each function (gate JUnit of 2026-12-12).

Method (SEL-184's, `docs/evidence/sel184/suite_estimate.txt`): a candidate's suite saving in gate test-seconds is its
measured share of the call phase in whole-pass files, times the gate seconds of the files that reach it, less the
files whose subject it is (they keep the real code). The central figure is the median per-file share; the ratio of
sums and the per-file extremes are given beside it. Alone seconds are the gate figure over the measured gate-to-alone
ratio (`alone_means.md`).

Usage: python candidates.py <this directory>
"""
import collections
import json
import re
import statistics
import sys
from pathlib import Path

d = Path(sys.argv[1])
BRANCH_ONLY = {"_push", "_record_own_lines", "_reconcile", "_commit_shared", "_merge", "_record_journals",
               "commit_journal_append"}   # the call sites that read only tree_state(...)["branch"] (grep, this task)
# Files whose subject the candidate is: they keep the real code, so their seconds are not saved.
HOOK_SUBJECT_S = {"test_hooks": 123.5, "test_desk004r_tool_commits_what_it_writes": 36.7,
                  "test_sel052_hook_path": 13.9}  # gate seconds, files_by_import.md
STATION_SUBJECT = {"tests/test_sel043_environment_window.py", "tests/test_dispatch_premises.py"}
# Gate seconds of the station-subject files that reach `stations.inspect` (files_by_import.md): sel043 97.8,
# premises 77.6, friction001_stations_tree 14.6, first_article 1.8, andon 0.9, milestone 0.8, disp001r 0.1 = 193.6.
STATION_SUBJECT_S = 194.0
# Gate-to-alone ratios (alone_means.md mean over the 2026-12-12 gate JUnit): 2.44, 2.12, 2.05, 2.06, 1.45, 1.91.
GATE_TO_ALONE = statistics.median([97.8 / 40.03, 47.7 / 22.49, 499.0 / 243.32, 123.5 / 59.98, 35.8 / 24.62,
                                   27.3 / 14.31])

reach = {}
for line in (d / "reach_shares.txt").read_text().splitlines():
    m = re.match(r"before: a change to (\S+):(\S+) selects (\d+) files, (\d+) s", line)
    if m:
        reach[f"{m[1]}:{m[2]}"] = float(m[4])


def load(name):
    rows = [json.loads(x) for x in (d / name).read_text().splitlines() if x.strip()]
    per_file = collections.defaultdict(lambda: collections.defaultdict(float))
    for r in rows:
        f = per_file[r["file"]]
        f["call"] += r["call_s"]
        for k, v in r["stats"].items():
            f[k] += v["s"]
            f[k + "#n"] += v["n"]
    return per_file


def status_part(f):
    """The `git status` half of the branch-only tree_state calls: their time times status / (status + rev-parse)."""
    br = sum(v for k, v in f.items() if k.startswith("tree_state:") and not k.endswith("#n")
             and k.split(":")[-1] in BRANCH_ONLY)
    st = f["gitcmd:status"] / max(f["gitcmd:status#n"], 1)
    rp = f["gitcmd:rev-parse"] / max(f["gitcmd:rev-parse#n"], 1)
    return br * st / (st + rp) if st + rp else 0.0


def checkin_standin(f):
    """The check-in's in-pass time a stand-in could answer: all of it but `run_check` (the Part's declared check
    command, which no in-process stand-in can run) and `parts_in_merge` (the Parts the scenario declares)."""
    return f["checkin"] - f["checkin:run_check"] - f["checkin:parts_in_merge"]


sample = load("tree_state_split.jsonl")
alone = load("launch_split.jsonl")
out = []


def report(name, fn, reach_s, exclude=()):
    shares = {f: fn(v) / v["call"] for f, v in sample.items() if v["call"] and f not in exclude}
    tot = sum(fn(v) for f, v in sample.items() if f not in exclude)
    call = sum(v["call"] for f, v in sample.items() if f not in exclude)
    med = statistics.median(shares.values())
    lo, hi = min(shares.values()), max(shares.values())
    a = sum(fn(v) for v in alone.values())
    out.append(f"## {name}\n")
    out.append(f"- share of the call phase, per file (six workers): median {med:.2%}, ratio of sums {tot / call:.2%}"
               f" ({tot:.2f} of {call:.1f} s), range {lo:.2%} to {hi:.2%}")
    out.append(f"- reach net of subject files: {reach_s:.0f} gate s")
    out.append(f"- suite estimate, gate test-seconds: {med * reach_s:.0f} (median), {tot / call * reach_s:.0f} "
               f"(ratio of sums), {lo * reach_s:.0f} to {hi * reach_s:.0f} (extremes)")
    out.append(f"- alone estimate (gate / {GATE_TO_ALONE:.2f}): {med * reach_s / GATE_TO_ALONE:.0f} to "
               f"{tot / call * reach_s / GATE_TO_ALONE:.0f} s")
    out.append(f"- measured alone in tests/test_dispatch_launch.py, serial: {a:.2f} s of "
               f"{sum(v['call'] for v in alone.values()):.2f} call-seconds\n")


report("ensure_installed (port: hooks)", lambda f: f["ensure_installed"],
       reach["seldon/core/hooks.py:ensure_installed"] - sum(HOOK_SUBJECT_S.values()))
report("discarded git status at the branch-only tree_state sites (port: workspace)", status_part,
       reach["seldon/commands/dispatch.py:_dispatch_once"])
report("check-in stations in passes, stand-in-able part (port: stations)", checkin_standin,
       reach["seldon/core/stations.py:inspect"] - STATION_SUBJECT_S, exclude=STATION_SUBJECT)
report("release in passes (port: release)", lambda f: f["release"],
       reach["seldon/commands/dispatch.py:_release_step"])
out.append("Release in passes: its time is `_config_readable_again`'s `config_path`, the pass's first ask of the git "
           "common directory (25 ms; stub_launch_cprofile.txt and the callees in prediction.md); the next "
           "`config_path` asks it if this one does not (SEL-192's per-pass memo), so a stand-in moves it, it saves "
           "about 0.002 s a pass.")
print("\n".join(out))
