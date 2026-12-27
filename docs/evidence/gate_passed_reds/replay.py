"""SEL-337 step 1: the recorded budgeted gates, planned again under each rule for a file that runs because of an earlier red.

`python replay.py rows <out.jsonl> <from> <to> <primary checkout>...` writes one JSON row per budgeted gate.
`python replay.py tables <out.jsonl>` prints the markdown tables. Read-only: event stores, git objects and gate logs are
read; no checkout is touched and no test is run.

The candidates, the always-run lists and the change set are the gate's own record; the reach table and the settings are
those of the gate's commit; the history is the events written before the gate started. `fill` is written here and not
taken from `gate_budget`, so that `a` can be compared with `gate_budget.apply` of the base commit and the rule that is
shipped with `apply` as it then is (`apply_same`).

The rules. A file the change edited or deleted, and one of main's red (R39), runs whatever it costs under all of them.
- `a`: so does every file with an earlier red (`last_failed`, `failed_within_wf`).
- `b`: not one that a run on main, or on a branch that has since landed, passed after its newest red. It comes first
  inside the budget.
- `b_own`: as `b`, but a red of the gate's own branch is answered only by a pass on that branch. Added before any result
  was read: another tree's pass says nothing about what this change broke.
- `c`: none of them; each comes first inside the budget.
- `c_own`: as `c`, but a red of the gate's own branch that no later run of that branch passed still runs whatever it
  costs. Added after the results were read, to price it; it was no candidate for the choice.
"""
import json
import subprocess
import sys
import tempfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import yaml

from seldon.core import gate_budget as GB
from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR

RED = {"last_failed", "failed_within_wf"}
RULES = ("a", "b", "b_own", "c", "c_own")
#: AD-034-R56's lists as they stood before SEL-337 (ADDENDUM 60), held here so that `a` stays `a` whatever seldon runs this.
WHATEVER_IT_COSTS = {"changed_tests", "deleted_tests", "last_failed", "main_red", "failed_within_wf"}
FIRST_IN_BUDGET = (("must_run",), ("new_named",), ("not_in_table", "new"), ("not_run_within_we",))
ALL = object()   # a passing whole run: every file


def when(raw) -> datetime:
    return datetime.fromisoformat(str(raw).replace("Z", "+00:00"))


def store(root: Path) -> list:
    path = root / ".git/seldon/events.jsonl"
    path = path if path.is_file() else root / "seldon_events.jsonl"
    out = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if '"gate_run"' in line or '"dispatch_finished"' in line:
                e = json.loads(line)
                if e.get("event_type") in ("gate_run", "dispatch_finished"):
                    out.append(e)
    return out


class Record:
    """What the record says of a file's reds and passes, as a gate that starts now could read it."""

    def __init__(self, root: Path, events: list):
        self.root, self.events, self._passed = root, events, {}

    def passed(self, e: dict):
        key = e["event_id"]
        if key not in self._passed:
            q = e["payload"]
            whole = q.get("tier") == "full" and q.get("outcome") == "pass" and GB.ran_tests(q)
            self._passed[key] = ALL if whole else GP.files_passed(e, self.root)
        return self._passed[key]

    def reading(self, f: str, past: list, branch: str | None) -> dict:
        """The newest red of `f`, who made it, and the newest pass of each kind that began after it."""
        reds = [e for e in past if e["event_type"] == "gate_run" and f in (e["payload"].get("failed_files") or [])]
        if not reds:
            return {}
        red = reds[-1]
        own = [e for e in reds if branch and e["payload"].get("branch") == branch]
        out = {"red": red, "own_red": own[-1] if own else None, "main": None, "landed": None, "other": None, "own": None}
        landings = [(i, e["payload"].get("branch")) for i, e in enumerate(past)
                    if e["event_type"] == "dispatch_finished" and GB._landed(e["payload"])]
        for i, e in enumerate(past):
            q = e["payload"]
            if e["event_type"] != "gate_run" or q.get("call_site") == "red_alone" or not q.get("started_at"):
                continue
            began = when(q["started_at"])
            if began < when(red["timestamp"]) and not (own and began >= when(own[-1]["timestamp"])):
                continue
            got = self.passed(e)
            if got is not ALL and f not in got:
                continue
            if branch and q.get("branch") == branch and own and began >= when(own[-1]["timestamp"]):
                out["own"] = e
            if began < when(red["timestamp"]):
                continue
            kind = ("main" if q["call_site"] == "scheduled" else
                    "landed" if any(j > i and b and b == q.get("branch") for j, b in landings) else "other")
            out[kind] = e
        return out


def fill(why: dict, candidates: list, costs, seconds: float, seed: str, last: set, demoted: set) -> set:
    """R56's order, with `demoted` first inside the budget."""
    if round(costs.total(candidates), 3) <= seconds:
        return set(candidates)
    must = {f for f, rs in why.items()
            if set(rs) & (WHATEVER_IT_COSTS - (RED if f in demoted else set()))}
    chosen, used = set(must), costs.total(must)
    classes = [{f for f, rs in why.items() if set(rs) & set(keys)} for keys in FIRST_IN_BUDGET]
    for cls in [demoted] + classes + [set(candidates) - last, last]:
        for f in GB._order(sorted(cls - chosen), seed):
            if used + costs(f) <= seconds:
                chosen.add(f)
                used += costs(f)
    return chosen or {min(candidates, key=lambda x: (costs(x), x))}


def short(e: dict | None) -> str | None:
    if e is None:
        return None
    q = e["payload"]
    return f"{e['timestamp'][:19]} {q.get('call_site')} {q.get('branch') or 'main'} {e['event_id'][:8]}"


def rows(root: Path, lo: str, hi: str):
    def git(*a) -> bytes:
        return subprocess.run(["git", "-C", str(root), *a], capture_output=True, check=True).stdout

    events, tables = store(root), {}
    rec = Record(root, events)
    for i, e in enumerate(events):
        q = e["payload"]
        b = q.get("budget")
        if e["event_type"] != "gate_run" or not lo <= e["timestamp"] < hi or not isinstance(b, dict):
            continue
        row = {"repo": root.name, "at": e["timestamp"][:19], "gate": e["event_id"], "site": q["call_site"],
               "branch": q.get("branch"), "outcome": q["outcome"], "seconds": b["seconds"], "planned_s": b["planned_s"],
               "binding": b["binding"], "gate_seconds": q.get("seconds")}
        if not b["binding"]:
            yield row
            continue
        try:
            block = yaml.safe_load(git("show", f"{q['commit']}:seldon.yaml"))["dispatch"]
            cfg = GP.load_gate_config(block.get("gate"), block.get("gate_command"), record_full=True)
            table, cmap = None, cfg.get("coverage_map")
            if isinstance(cmap, dict):
                try:
                    blob = git("rev-parse", "--verify", "-q", f"{q['commit']}:{cmap['table']}").decode().strip()
                except subprocess.CalledProcessError:
                    blob = None         # declared before it was first recorded
                if blob and blob not in tables:
                    with tempfile.TemporaryDirectory() as d:
                        (Path(d) / "t.json.gz").write_bytes(git("cat-file", "blob", blob))
                        tables[blob] = GR.read_table(Path(d) / "t.json.gz")
                table = tables.get(blob)
        except (subprocess.CalledProcessError, GP.GateConfigError, GR.ReachTableError, KeyError, TypeError) as exc:
            yield {**row, "unread": f"{type(exc).__name__}: {str(exc)[:160]}"}
            continue
        started = q["started_at"]
        past = [x for x in events[:i] if x["timestamp"] < started]
        runs = [x for x in past if x["event_type"] == "gate_run"]
        candidates = sorted(set(q["tests"]) | set(b["left_out"]))
        costs = GB.costs_of(candidates, table, runs, root, cfg["file_cost_s"])
        changed = (git("diff", "--name-only", f"{q['fork']}...{q['commit']}").decode().split() if q.get("fork") else [])
        bcfg = {**cfg["budget"], **{k: b[k] for k in ("seconds", "failure_window_s", "execution_window_s")}}
        p = {"tests": candidates, "always": dict(q["always"]), "changed": changed, "change_set": q["change_set"],
             "branch": q.get("branch")}
        kw = {"primary": root, "record": past} if "primary" in GB.apply.__code__.co_varnames else {}
        again = GB.apply(p, table, runs, bcfg, costs=costs, now=when(started), **kw)
        why, seed = again["always"], q["change_set"]
        last = set(q["always"].get(GB.REFUSED_UNCONNECTED) or [])
        red = sorted(f for f, rs in why.items() if set(rs) & RED and not set(rs) & (WHATEVER_IT_COSTS - RED))
        read = {f: rec.reading(f, past, q.get("branch")) for f in red}
        answered = {f for f in red if read[f].get("main") or read[f].get("landed")}
        own_open = {f for f in red if read[f].get("own_red") and not read[f].get("own")}
        demoted = {"a": set(), "b": answered, "b_own": answered - own_open, "c": set(red),
                   "c_own": set(red) - own_open}
        ran, failed = set(q["tests"]), set(q.get("failed_files") or [])
        plans = {r: fill(why, candidates, costs, bcfg["seconds"], seed, last, demoted[r]) for r in RULES}
        row.update({
            "as_recorded": plans["a"] == ran,
            "apply_same": [r for r in RULES if plans[r] == set(p["tests"])],
            "plan_s": {r: round(costs.total(plans[r]), 1) for r in RULES},
            "other_s": round(costs.total({f for f, rs in why.items() if set(rs) & (WHATEVER_IT_COSTS - RED)}), 1),
            "failed": sorted(failed),
            "failed_left_out": {r: sorted((failed & ran) - plans[r]) for r in RULES},
            "reds": [{"file": f, "cost": round(costs(f), 1), "why": sorted(set(why[f]) & RED), "ran": f in ran,
                      "failed_here": f in failed, "newest_red": short(read[f].get("red")),
                      "same_branch": bool(read[f].get("own_red")),
                      **{k: short(read[f].get(k)) for k in ("main", "landed", "other", "own")},
                      "runs_under": [r for r in RULES if f in plans[r]]} for f in red]})
        yield row


def tables(path: Path) -> None:
    data = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    by = defaultdict(list)
    for r in data:
        by[r["repo"]].append(r)

    def total(rs, rule):
        return sum(r["plan_s"][rule] for r in rs)

    print("| Repository | Budgeted gates | Over what they had to choose from (binding) | Not readable | Rule (a) makes the "
          "recorded plan | Over budget under (a) | under (b) | under (c) |\n|---|---|---|---|---|---|---|---|")
    for repo, rs in by.items():
        read = [r for r in rs if "plan_s" in r]
        over = {k: sum(r["plan_s"][k] > r["seconds"] for r in read) for k in RULES}
        print(f"| {repo} | {len(rs)} | {sum(r['binding'] for r in rs)} | {sum('unread' in r for r in rs)} | "
              f"{sum(r['as_recorded'] for r in read)} of {len(read)} | {over['a']} | {over['b']} | {over['c']} |")
    print("\n| Repository | Planned test-seconds, (a) | (b) | (b), own branch's red kept | (c) | Reds of the gate left out, "
          "(b) | (b), own kept | (c) |\n|---|---|---|---|---|---|---|---|")
    for repo, rs in [*by.items(), ("all", data)]:
        read = [r for r in rs if "plan_s" in r]
        out = {k: sum(len(r["failed_left_out"][k]) for r in read) for k in RULES}
        print(f"| {repo} | " + " | ".join(f"{total(read, k):,.0f}" for k in RULES) + " | "
              + " | ".join(str(out[k]) for k in RULES[1:]) + " |")
    print("\n| Repository | Files run for an earlier red (file and gate) | Test-seconds | Passed since on main or a landed "
          "branch | Passed since only on a branch not landed | Not passed since | Failed again in the gate | of those, passed "
          "since |\n|---|---|---|---|---|---|---|---|")
    for repo, rs in [*by.items(), ("all", data)]:
        reds = [x for r in rs for x in r.get("reds") or [] if x["ran"]]
        good = [x for x in reds if x["main"] or x["landed"]]
        other = [x for x in reds if x["other"] and x not in good]
        again = [x for x in reds if x["failed_here"]]
        print(f"| {repo} | {len(reds)} | {sum(x['cost'] for x in reds):,.0f} | {len(good)} "
              f"({sum(x['cost'] for x in good):,.0f} s) | {len(other)} ({sum(x['cost'] for x in other):,.0f} s) | "
              f"{len(reds) - len(good) - len(other)} | {len(again)} | {sum(x in good for x in again)} |")
    print("\n| Gate | File | Cost | Newest red before it | Same branch's red | Passed since | Would run under |\n"
          "|---|---|---|---|---|---|---|")
    for r in data:
        for x in r.get("reds") or []:
            if x["ran"] and x["failed_here"]:
                since = x["main"] or x["landed"] or (f"not landed: {x['other']}" if x["other"] else "no")
                print(f"| {r['repo']} {r['at']} {r['site']} {r['gate'][:8]} | {x['file']} | {x['cost']:.0f} | "
                      f"{x['newest_red']} | {'yes' if x['same_branch'] else 'no'} | {since} | "
                      f"{', '.join(x['runs_under'])} |")
    for r in data:
        for k in RULES:
            for f in (r.get("failed_left_out") or {}).get(k) or []:
                print(f"left out under {k}: {r['repo']} {r['at']} {r['gate'][:8]} {r['branch']} {f}")
        if "unread" in r:
            print(f"unread: {r['repo']} {r['at']} {r['gate'][:8]} {r['unread']}")


if __name__ == "__main__":
    if sys.argv[1] == "rows":
        with Path(sys.argv[2]).open("w", encoding="utf-8") as fh:
            for repo in sys.argv[5:]:
                for one in rows(Path(repo), sys.argv[3], sys.argv[4]):
                    fh.write(json.dumps(one, sort_keys=True) + "\n")
                    fh.flush()
    else:
        tables(Path(sys.argv[2]))
