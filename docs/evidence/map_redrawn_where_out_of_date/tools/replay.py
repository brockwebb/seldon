"""SEL-297 Part A: the recordings of the reach table since 2026-12-10, replayed. No test is run and no model is called.

    PYTHONPATH=. python docs/evidence/map_redrawn_where_out_of_date/tools/replay.py <scratch dir> <repo> minutes|rows|cadence

Reads the event stores and git of seldon, factory and squiddy read-only, and works in shared clones under <scratch dir>.

For each recording on the record (`gate_reach_recorded` that started its units): which test files a rule would run
again, against the rows held from the recording before it, and what share of that recording's wall seconds they are by
the seconds in the committed table. Rules:

- `task`   the hypothesis as the task file states it: the test file changed, a function it reached changed (the
           module's import block counts as one), its last row was refused, or it is new;
- `gate`   what the merge gate itself would select for the same change (`gate_reach.select_code`, the table's readers,
           the declared `source_readers`, the importers of a changed test file), plus new and refused;
- `union`  either.

Then, for each two tables committed one after the other in one row format, the rows a rule would have kept are compared
with the rows that were recorded: the (file, function) pairs a kept row lacks, and which of those functions a later
commit changed (`touched`), up to the next committed table, or main today for the last one.
"""
import json
import subprocess
import sys
from pathlib import Path

import yaml

from seldon.core import gate_reach as GR

GITHUB = Path("/Users/brock/GitHub")
STORES = {"seldon": "seldon/.git/seldon/events.jsonl", "factory": "factory/.git/seldon/events.jsonl",
          "squiddy": "squiddy/seldon_events.jsonl"}
TABLE = "state/reach_table.json.gz"
SINCE = "2026-12-10"
#: `git log -G'ROW_FORMAT = '` and the hook's history: SEL-274 (4677ac60, 2026-12-22) made format 3.
FORMAT = {"edc2b555eda8": "2", "43dbc503340d": "2", "82ac04201892": "3", "df64e9c52664": "3"}


def checkout(clone, sha, seen):
    git(clone, "checkout", "-q", "-f", sha)
    seen["head"] = sha


def git(tree, *a, text=True):
    r = subprocess.run(["git", "-C", str(tree), *a], capture_output=True, text=text)
    if r.returncode:
        raise SystemExit(f"git {a} in {tree}: {r.stderr}")
    return r.stdout


def recordings(repo):
    out = []
    for line in (GITHUB / STORES[repo]).open(encoding="utf-8"):
        if '"gate_reach_recorded"' in line:
            e = json.loads(line)
            p = e["payload"]
            if e["event_type"] == "gate_reach_recorded" and e["timestamp"] >= SINCE and p.get("wall_s"):
                out.append({"at": e["timestamp"][:16], "commit": p["commit"], "wall_s": p["wall_s"],
                            "recorder": p["recorder"], "outcome": p["outcome"], "reason": p.get("reason") or ""})
    return out


def tables(repo, scratch):
    """Every committed table by the commit it was recorded on, oldest first."""
    out = {}
    for sha in git(GITHUB / repo, "log", "--reverse", "--format=%H", "--", TABLE).split():
        f = scratch / f"{repo}_{sha[:10]}.json.gz"
        f.write_bytes(git(GITHUB / repo, "show", f"{sha}:{TABLE}", text=False))
        t = GR.read_table(f)
        out[t.commit] = t
    return out


def units_at(clone, cmap):
    return set(GR.units_of(clone, cmap["record"]))


def config(repo, clone):
    for text in ((clone / "seldon.yaml").read_text(), (GITHUB / repo / "seldon.yaml").read_text()):
        cmap = GR.load_map_config(((yaml.safe_load(text).get("dispatch") or {}).get("gate") or {}).get("coverage_map"))
        if cmap and "record" in cmap:
            return cmap


def changed_set(clone, table, cmap, units):
    """`{rule: test files}` a change from the table's commit to the clone's checkout puts out of date."""
    fork = table.commit
    names = git(clone, "diff", "--name-only", "--no-renames", "-z", fork).split("\0")
    paths = [p for p in names if p and p != TABLE]
    is_unit = lambda p: p in units or p in table.units
    task, gate, cache, state = set(), set(), {}, {}
    before = GR._blobs(clone, fork)
    for p in paths:
        if is_unit(p):
            task.add(p)
            gate.add(p)
            gate |= set(GR.importers_of(clone, p, units, cache)[0]) | GR.source_readers_of(p, cmap)
        elif table.is_code(p):
            for q in GR.changed_lines(clone, fork, p)["quals"]:
                task |= table.by_func.get((p, q), set())
            gate |= GR.select_code(clone, fork, p, table, cmap, state)["tests"]
        else:
            here = (clone / p).is_file()
            read = set(table.reads.get(p, set()))
            if not here or p not in before:
                for d in GR._listed_dirs(clone, table, p, state):
                    read |= table.lists.get(d, set())
            gate |= read | GR.source_readers_of(p, cmap)
    return {"task": task, "gate": gate, "union": task | gate}


def cadence(repo, clone, tabs, recs, secs, seen):
    """What the fallback costs: the whole map every so many days, and between two the test files the map does not hold,
    those changed since their row was made and nothing else (`own`)."""
    before = [t for c, t in tabs.items() if not any(r["commit"] == c for r in recs)][-1:]
    steps, prev = [], None
    for r in recs:
        checkout(clone, r["commit"], seen)
        units = GR.units_of(clone, config(repo, clone)["record"])
        blobs = GR._blobs(clone, r["commit"])
        old = prev or (GR._blobs(clone, before[0].commit) if before else {})
        own = [u for u in units if old.get(u) != blobs[u]]
        cost = lambda us: sum(secs.get(u, 30.0) for u in us)
        steps.append({"t": GR._commit_time(clone, r["commit"]), "format": FORMAT[r["recorder"]], "wall": r["wall_s"] / 60,
                      "own": len(own), "own_min": r["wall_s"] / 60 * cost(own) / cost(units)})
        prev = blobs
    start = (GR._commit_time(clone, before[0].commit), FORMAT[before[0].recorder]) if before else (0, None)
    for days in (0, 2, 3, 5, 7):
        for voids in (True, False):
            whole, fmt = start
            minutes = drawn = 0
            for s in steps:
                if s["t"] - whole >= days * 86400 or (voids and s["format"] != fmt):
                    whole, minutes, drawn = s["t"], minutes + s["wall"], drawn + 1
                else:
                    minutes += s["own_min"]
                fmt = s["format"]
            print(json.dumps({"kind": "cadence", "repo": repo, "days": days, "format_change_voids": voids,
                              "recordings": len(steps), "whole": drawn, "min": round(minutes),
                              "wall_min": round(sum(s["wall"] for s in steps)),
                              "own_files": [s["own"] for s in steps], "own_min": [round(s["own_min"], 1) for s in steps]}))


def main(scratch, only, part):
    """`only` a repository, `part` `minutes`, `rows` or `cadence`: each its own clone, so they can run side by side."""
    scratch = scratch / f"{only}_{part}"
    scratch.mkdir(parents=True, exist_ok=True)
    seen, plain = {}, GR.changed_lines       # asked twice of each path, by both rules

    def once(tree, fork, path):
        key = (seen["head"], fork, path)
        if key not in seen:
            seen[key] = plain(tree, fork, path)
        return seen[key]
    GR.changed_lines = once
    for repo in [only]:
        clone = scratch / repo
        if not clone.exists():
            subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(GITHUB / repo), str(clone)], check=True)
        tabs = tables(repo, scratch)
        order = list(tabs)
        recs = recordings(repo)
        secs = {}
        for t in tabs.values():
            secs.update(t.seconds)
        if part == "cadence":
            cadence(repo, clone, tabs, recs, secs, seen)
            continue
        # ---- minutes: the chain of recordings, each lost one taken as it lands today (SEL-289)
        held, fmt, refused = None, None, set()
        for i, t in tabs.items():
            if not any(r["commit"] == i for r in recs):
                held, fmt = t, FORMAT[t.recorder]     # the newest table before the first recording of the window
                continue
            break
        for r in recs if part == "minutes" else []:
            checkout(clone, r["commit"], seen)
            cmap = config(repo, clone)
            units = units_at(clone, cmap)
            cost = lambda us: sum(secs.get(u, 30.0) for u in us)
            f = FORMAT[r["recorder"]]
            row = {"kind": "recording", "repo": repo, "at": r["at"], "commit": r["commit"][:10], "units": len(units),
                   "wall_min": round(r["wall_s"] / 60, 1), "saved": r["outcome"] == "recorded", "format": f,
                   "recorder": r["recorder"]}
            rules = {k: units for k in ("task", "gate", "union")}
            if held is not None and f == fmt:
                new = units - set(held.units)
                rules = {k: (v | new | refused) & units for k, v in changed_set(clone, held, cmap, units).items()}
            for k, v in rules.items():
                row[k] = {"run": len(v), "min": round(r["wall_s"] / 60 * cost(v) / cost(units), 1)}
            print(json.dumps(row), flush=True)
            if r["commit"] in tabs:
                held, refused = tabs[r["commit"]], set()
            elif held is not None:
                # The rows of a lost recording are gone. Those before it stand in for them, at its commit; a test file
                # they do not hold is run again at each recording, so the count here is too high and never too low.
                held = GR.Table({"commit": r["commit"], "recorder": r["recorder"], "copies": held.copies,
                                 "code_roots": held.code_roots, "test_roots": held.test_roots, "units": held.units}, "")
            fmt = f
        # ---- kept rows against recorded rows
        for a, b in zip(order, order[1:]) if part == "rows" else []:
            A, B = tabs[a], tabs[b]
            if FORMAT[A.recorder] != FORMAT[B.recorder]:
                print(json.dumps({"kind": "pair", "repo": repo, "from": a[:10], "to": b[:10], "skipped": "row format"}))
                continue
            checkout(clone, b, seen)
            cmap = config(repo, clone)
            rules = changed_set(clone, A, cmap, set(B.units))
            later = order[order.index(b) + 1] if b != order[-1] else git(GITHUB / repo, "rev-parse", "main").strip()
            checkout(clone, later, seen)
            touched = {}
            for p in git(clone, "diff", "--name-only", "--no-renames", "-z", b).split("\0"):
                if p and B.is_code(p) and p not in B.units:
                    touched[p] = GR.changed_lines(clone, b, p)["quals"]
            for k, v in rules.items():
                kept = [u for u in B.units if u in A.units and u not in v]
                lacks, extra, hit = {}, 0, []
                for u in kept:
                    ra, rb = A.units[u]["reach"], B.units[u]["reach"]
                    miss = [(f, q) for f, qs in rb.items() for q in set(qs) - set(ra.get(f) or [])]
                    extra += sum(len(set(qs) - set(rb.get(f) or [])) for f, qs in ra.items())
                    if miss:
                        lacks[u] = miss
                    hit += [[u, f, q] for f, q in miss if q in touched.get(f, ())]
                print(json.dumps({"kind": "pair", "repo": repo, "from": a[:10], "to": b[:10], "until": later[:10],
                                  "rule": k, "units": len(B.units), "kept": len(kept),
                                  "rows_that_differ": len(lacks), "pairs_lacked": sum(map(len, lacks.values())),
                                  "pairs_extra": extra, "touched": hit,
                                  "lacked": {u: [f"{f}:{q}" for f, q in sorted(m)][:12] for u, m in lacks.items()}}),
                      flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), *sys.argv[2:])
