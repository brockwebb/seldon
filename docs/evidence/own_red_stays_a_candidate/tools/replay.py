#!/usr/bin/env python3
"""SEL-391 step 5: the recorded gates of changes, planned again with and without the branch's own unanswered reds.

    PYTHONPATH=$(pwd -P) python docs/evidence/own_red_stays_a_candidate/tools/replay.py <repos root> <until>

`<until>` is an ISO time in UTC. Read only and zero tokens: it reads each repository's event store, git objects and gate
logs, runs no test and prints markdown. Per gate, with the records written before the gate started:

- `own`: `gate_plan.own_reds` of the branch, those that exist in the gate's commit;
- `gained`: those of a scoped gate that were no candidate (`tests` and the budget's `left_out` of its own record);
- the plan made twice by `gate_budget.apply` from the gate's own candidates, table, settings and history: once as they
  are and once with `own`. A gate without a budget runs all its candidates.
- `silent`: a gate that passed and did not run a file of `own`.

A task-id key (every branch of the task) is read beside the branch key. A run after Amendment 72.1 landed also
prints the records that carry `always.own_red`, which is the reading ADDENDUM 72 section 6 asks for."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import yaml

from seldon.core import gate_budget as GB
from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR
from seldon.core.events import read_events

REPOS = ("seldon", "factory", "squiddy", "arnold", "critical-thinking-ai")
NOT_A_CHANGE = (GP.CALL_SITE_SCHEDULED, GP.CALL_SITE_RED_ALONE)


def git(root: Path, *a) -> bytes:
    return subprocess.run(["git", "-C", str(root), *a], capture_output=True, check=True).stdout


class Settings:
    """The gate's settings and reach table at one commit, the tables kept by blob."""

    def __init__(self, root: Path):
        self.root, self.tables = root, {}

    def at(self, commit: str) -> tuple:
        block = yaml.safe_load(git(self.root, "show", f"{commit}:seldon.yaml"))["dispatch"]
        cfg = GP.load_gate_config(block.get("gate"), block.get("gate_command"), record_full=True)
        cmap = cfg.get("coverage_map")
        if not isinstance(cmap, dict):
            return cfg, None
        try:
            blob = git(self.root, "rev-parse", "--verify", "-q", f"{commit}:{cmap['table']}").decode().strip()
        except subprocess.CalledProcessError:
            return cfg, None
        if blob not in self.tables:
            with tempfile.TemporaryDirectory() as d:
                (Path(d) / "t.json.gz").write_bytes(git(self.root, "cat-file", "blob", blob))
                self.tables[blob] = GR.read_table(Path(d) / "t.json.gz")
        return cfg, self.tables[blob]


def plans(root: Path, settings: Settings, q: dict, past: list, own: list) -> dict:
    """`{old, new, old_s, new_s, cost}`: the files each plan runs and their test-seconds."""
    b = q.get("budget")
    candidates = sorted(set(q.get("tests") or []) | set((b or {}).get("left_out") or []))
    cfg, table = settings.at(q["commit"])
    both = sorted(set(candidates) | set(own))
    costs = GB.costs_of(both, table, past, root, cfg["file_cost_s"])
    out = {"cost": {f: costs(f) for f in own}}
    changed = git(root, "diff", "--name-only", f"{q['fork']}...{q['commit']}").decode().split() if q.get("fork") else []
    for name, files, extra in (("old", candidates, {}), ("new", both, {GP.OWN_RED: own})):
        if isinstance(b, dict):
            p = {"tests": list(files), "always": {**q["always"], **extra}, "changed": changed,
                 "change_set": q["change_set"]}
            keys = {k: b[k] for k in ("seconds", "failure_window_s", "execution_window_s")}
            GB.apply(p, table, past, {**cfg["budget"], **keys}, costs=costs,
                     now=GP._ts({"timestamp": q["started_at"]}))
            files = p["tests"]
        out[name], out[f"{name}_s"] = set(files), costs.total(files)
    return out


def replay(arg: tuple) -> dict:
    root, until = Path(arg[0]), arg[1]
    events = [e for e in read_events(root) if e.get("event_type") == GP.EVENT_GATE_RUN and e.get("timestamp")
              and e["timestamp"] < until]
    settings, passed, reading = Settings(root), {}, GP.files_passed

    def once(e: dict, primary: Path) -> set:
        if e["event_id"] not in passed:
            passed[e["event_id"]] = reading(e, primary)
        return passed[e["event_id"]]
    GP.files_passed = once
    out = {"repo": root.name, "gates": 0, "scoped": 0, "after_own_red": 0, "rows": [], "unread": [], "by_task": 0,
           "recorded": []}
    for e in events:
        q = e["payload"]
        if q.get("call_site") in NOT_A_CHANGE:
            continue
        out["gates"] += 1
        if (q.get("always") or {}).get(GP.OWN_RED):
            out["recorded"].append((e, q["always"][GP.OWN_RED]))
        if q.get("tier") != GP.TIER_SCOPED:
            continue
        out["scoped"] += 1
        began = q.get("started_at") or e["timestamp"]
        past = [x for x in events if x["timestamp"] < began]
        own = GP.own_reds(past, q.get("branch"), root)
        family = {x["payload"].get("branch") for x in past if q.get("task_id")
                  and x["payload"].get("task_id") == q["task_id"]} - {q.get("branch"), None}
        others = {f for name in family for f in GP.own_reds(past, name, root)} - set(own)
        if not own and not others:
            continue
        try:
            tree = set(git(root, "ls-tree", "-r", "--name-only", "-z", q["commit"]).decode("utf-8", "replace").split("\0"))
            own = [f for f in own if f in tree]
            candidates = set(q.get("tests") or []) | set((q.get("budget") or {}).get("left_out") or [])
            out["by_task"] += bool((others & tree) - candidates)
            if not own:
                continue
            out["after_own_red"] += 1
            two = plans(root, settings, q, past, own)
        except (subprocess.CalledProcessError, GP.GateConfigError, GR.ReachTableError, GB.BudgetConfigError, KeyError,
                TypeError) as exc:
            out["unread"].append((e, f"{type(exc).__name__}: {str(exc)[:120]}"))
            continue
        ran = set(q.get("tests") or [])
        out["rows"].append({"e": e, "own": own, "gained": [f for f in own if f not in candidates],
                            "silent": [f for f in own if f not in ran] if q["outcome"] == GP.OUTCOME_PASS else [],
                            **two})
    return out


def names(files) -> str:
    return ", ".join(f"`{f}`" for f in sorted(files)) or "none"


def main(root: str, until: str) -> None:
    with ProcessPoolExecutor() as pool:
        got = list(pool.map(replay, [(str(Path(root) / r), until) for r in REPOS]))
    print(f"Records before {until}.\n")
    print("| Repository | Gates of changes | Scoped | Planned with an own red open | Plans that gain a candidate | "
          "Test-seconds of those files | Plans that change | Test-seconds planned, before to after | Passed without "
          "running an own red | of those, would now run it |\n|---|" + "---:|" * 9)
    for g in got:
        rows = g["rows"]
        gain = [r for r in rows if r["gained"]]
        moved = [r for r in rows if r["old"] != r["new"]]
        silent = [r for r in rows if r["silent"]]
        fixed = [r for r in silent if set(r["silent"]) <= r["new"]]
        print(f"| {g['repo']} | {g['gates']} | {g['scoped']} | {g['after_own_red']} | {len(gain)} | "
              f"{sum(r['cost'][f] for r in gain for f in r['gained']):,.0f} | {len(moved)} | "
              f"{sum(r['old_s'] for r in moved):,.0f} to {sum(r['new_s'] for r in moved):,.0f} | {len(silent)} | "
              f"{len(fixed)} |")
    print("\n| Gate | Task | Outcome | Own red that was no candidate, or that a passing gate did not run | Seconds | Was | "
          "Would now run |\n|---|---|---|---|---:|---|---|")
    for g in got:
        for r in g["rows"]:
            q = r["e"]["payload"]
            for f in sorted(set(r["gained"]) | set(r["silent"]) | (set(r["own"]) & (r["new"] - r["old"]))):
                was = "no candidate" if f in r["gained"] else ("left out" if f not in (q.get("tests") or []) else "run")
                print(f"| {g['repo']} {r['e']['timestamp'][:19]} {q['call_site']} {r['e']['event_id'][:8]} | "
                      f"{(q.get('task_id') or '-')[:8]} | {q['outcome']} | `{f}` | {r['cost'][f]:.0f} | {was} | "
                      f"{'yes' if f in r['new'] else 'no'} |")
    print("\nPlans that a task-id key would have given a file the branch key does not: "
          + ", ".join(f"{g['repo']} {g['by_task']}" for g in got) + ".")
    for g in got:
        for e, why in g["unread"]:
            print(f"\nNot planned again: {g['repo']} {e['timestamp'][:19]} {e['event_id'][:8]}: {why}")
        for e, files in g["recorded"]:
            q = e["payload"]
            print(f"\nRecorded: {g['repo']} {e['timestamp'][:19]} {q['call_site']} {e['event_id'][:8]} {q['outcome']}: "
                  f"{names(files)}; failed {names(set(files) & set(q.get('failed_files') or []))}; "
                  f"not run {names(set(files) - set(q.get('tests') or []))}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
