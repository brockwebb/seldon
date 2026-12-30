"""SEL-370 step 5: the search before and after `recall.repositories`, read only.

    PYTHONPATH=. python docs/evidence/recall_repositories/replay.py > docs/evidence/recall_repositories/replay.json
    ... replay.py factory,seldon none > docs/evidence/recall_repositories/replay_control.json

BEFORE is the base commit's own seldon/core/recall.py on each project's own settings; the two AFTERs are this
branch's, with the list of three (seldon.yaml) and with every registered repository. The records are read once, then
a worker per project replays its last 20 registrations, each against what had landed by its registration. The served
arm (squiddy's) is off on every side: its index cannot be put back to a past day. No store, log or ledger is written.
"""
import functools
import importlib.util
import json
import multiprocessing as mp
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

import yaml

from seldon.core import recall as R
from seldon.core import recall_audit as RA
from seldon.core import record_recall as RR
from seldon.core.events import read_events

BASE = "e24bf0f6"
#: Whose last tasks are replayed, and from where the questions are asked: two comma lists on the command line.
PROJECTS = (sys.argv[1] if len(sys.argv) > 1 else "icsp_notebook,squiddy,critical-thinking-ai").split(",")
ASKERS = (sys.argv[2] if len(sys.argv) > 2 else "icsp_notebook,squiddy").split(",")
ASKERS = [a for a in ASKERS if a != "none"]
LAST = 20
SHARED = yaml.safe_load(Path("seldon.yaml").read_text())
THREE = SHARED["recall"]["repositories"]
#: FAC-735's three questions as its log holds them (it worded each differently), asked of `seldon recall --query`.
QUESTIONS = {
    "asked from icsp_notebook": "predicted against actual cost of model calls feeds back into the estimate",
    "asked from squiddy": "after a paid step predicted against actual is written where the next estimate reads it",
    "asked from factory": "estimates compared with actuals of token cost over time to improve estimates",
}
LOOP = re.compile(r"^factory:(F-047$|.*_FAC-61_)")


def base_module():
    src = subprocess.run(["git", "show", f"{BASE}:seldon/core/recall.py"], capture_output=True, text=True, check=True)
    path = Path(tempfile.mkdtemp()) / "recall_base.py"
    path.write_text(src.stdout)
    spec = importlib.util.spec_from_file_location("recall_base", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["recall_base"] = mod
    spec.loader.exec_module(mod)
    return mod


OLD = base_module()
_tok, _cnt = {}, {}
_tokens = R.tokens


def tokens(text):
    if text not in _tok:
        _tok[text] = _tokens(text)
    return _tok[text]


def counter(x=None):
    if x is None:
        return Counter()
    if id(x) not in _cnt:
        _cnt[id(x)] = Counter(x)
    return _cnt[id(x)]


for m in (R, OLD):                     # caches only: every value is what the module would compute
    m.tokens, m.Counter = tokens, counter
    m.citing_share = functools.lru_cache(None)(m.citing_share)


def config_of(root, listed):
    cfg = yaml.safe_load((root / "seldon.yaml").read_text())
    block = {k: v for k, v in R.resolve_block(cfg["recall"], root).items() if k != "repositories"}
    return {**cfg, "recall": {**block, **({"repositories": listed} if listed else {})}}


def sides(name):
    """`(root, {side: config}, {side: repositories}, {side: candidates})` for one project."""
    root = KNOWN[name]
    lists = {"before": None, "three": THREE, "all": {n: str(p) for n, p in KNOWN.items()}}
    cfg = {k: config_of(root, v) for k, v in lists.items()}
    repos = {k: R.repositories(root, c) for k, c in cfg.items()}
    assert repos["before"] == OLD.repositories(root, cfg["before"])
    place = {str(p): n for n, p in KNOWN.items()}
    return root, cfg, repos, {k: [c for p in r.values() for c in POOL[place[str(p)]]] for k, r in repos.items()}


MOD = {"before": OLD, "three": R, "all": R}


def tasks(name):
    root, cfg, repos, pool = sides(name)
    out = {"project": name, "reads": {k: list(v) for k, v in repos.items()}, "tasks": []}
    events = read_events(root)
    used = {e["payload"]["task_id"]: e["payload"].get("used") or [] for e in events
            if e["event_type"] == "recall_used"}
    seen, last = set(), []
    for e in reversed([e for e in events if e["event_type"] == "recall_listed"]):
        p = e["payload"]
        f = root / p["source_file"]
        if p["task_id"] in seen or not f.is_file():
            continue
        seen.add(p["task_id"])
        last.append((e["timestamp"], p, f))
        if len(last) == LAST:
            break
    for ts, p, f in last:
        text, when = f.read_text(), RA._epoch(ts)
        row = {"task": f.stem, "used": used.get(p["task_id"]), "recorded": [h["id"] for h in p["hits"]]}
        for k in cfg:
            then = [c for c in pool[k] if LANDED.get(c.id, 0.0) <= when]
            r = MOD[k].recall(root, cfg[k], text, task_stem=f.stem, task_id=p["task_id"], use_served=False,
                              as_of=ts[:10], pool=then)
            row[k] = [[h.id, h.why] for h in r.hits]
        out["tasks"].append(row)
    return out


def question(job):
    """One of FAC-735's questions from one project: `seldon recall --query`, and the registration search on the same
    words as a task's title. The record tier is not SEL-370's to change and answers alike on every side: read once."""
    name, q = job
    root, cfg, _repos, pool = sides(name)
    text, out = QUESTIONS[q], []
    tool = RR.pa.Internal(RR.pa.settings(root, cfg["before"]), RR.pa.TIER_RECORD)
    tool.search = functools.lru_cache(None)(tool.search)
    for k in cfg:
        ids = [l.id for l in RR.for_query(root, cfg[k], text, log=False, record_tool=tool, pool=pool[k]).lines]
        rid = [h.id for h in MOD[k].recall(root, cfg[k], f"# {text}\n", use_served=False, pool=pool[k]).hits]
        out.append({"from": name, "question": q, "side": k,
                    "recall_command": ids, "loop_at": [i + 1 for i, x in enumerate(ids) if LOOP.match(x)],
                    "registration": rid, "loop_at_registration": [i + 1 for i, x in enumerate(rid) if LOOP.match(x)]})
    return out


if __name__ == "__main__":
    t0 = time.time()
    KNOWN = RA.registered_repositories(Path.cwd(), SHARED)
    s = R.settings(SHARED, Path.cwd())
    POOL, LANDED, notes = {}, {}, []
    for name, root in KNOWN.items():
        own = next(iter(R.repositories(root, yaml.safe_load((root / "seldon.yaml").read_text()) or {})))
        POOL[name] = R.candidates({own: root}, s, notes)
        res = [c for c in POOL[name] if c.kind == "result"]
        times = RA.landed_times(root, [c.path for c in res])
        LANDED.update({c.id: times[c.path] for c in res})
    for cs in POOL.values():
        for c in cs:
            counter(tokens(c.text + "\n" + c.headline))
    print(f"read in {time.time() - t0:.0f} s", file=sys.stderr)
    with mp.get_context("fork").Pool(4) as p:            # four, not nine: the machine runs other sessions
        rows = p.map_async(tasks, PROJECTS, chunksize=1)
        asked = p.map(question, [(n, q) for n in ASKERS for q in QUESTIONS], chunksize=1)
        rows = rows.get()
    print(f"done in {time.time() - t0:.0f} s", file=sys.stderr)
    print(json.dumps({"base": BASE, "list": THREE, "notes": notes, "questions": sum(asked, []), "projects": rows}, indent=1))
