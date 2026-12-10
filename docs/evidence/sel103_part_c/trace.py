"""SEL-222 Part A: trace each replay-check MISMATCH of seldon's store to before or after its cut-over.

Read-only. Inputs (all committed beside this file or named by the cut-over's own output):
  - replay_check_now_verbose.txt: `seldon events replay-check --project-dir . --verbose`, today, on the
    common-dir store against the live graph;
  - replay_check_cut_over_store_verbose.txt: the same command on a temporary project whose store is the blob the
    cut-over sealed first (refs/seldon/events 40d0364d, blob dcd8ec08, 18262 lines), against the same live graph;
  - the store (`<git common dir>/seldon/events.jsonl`) and the ref, read only;
  - the live graph `seldon-seldon-self`, read only (MATCH ... RETURN; no write is issued).

Run from the worktree root:
  python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- python docs/evidence/sel103_part_c/trace.py
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
NOW = HERE / "replay_check_now_verbose.txt"
BEFORE = HERE / "replay_check_cut_over_store_verbose.txt"
#: The cut-over's first seal, from docs/evidence/sel103/cut_over_output.txt.
CUT_OVER_SEAL = "40d0364d567b5cbd0ec59224f26de4990ae30080"
CUT_OVER_LINES = 18262
CUT_OVER_AT = "2026-12-03T04:53:22Z"
DATABASE = "seldon-seldon-self"

ITEM_RES = {
    "live_only_artifact": re.compile(r"live-only artifact (\S+) \((\w+), state=(\S+)\)"),
    "replay_only_artifact": re.compile(r"replay-only artifact (\S+) \((\w+)\)"),
    "state": re.compile(r"state (\S+) \((\w+)\): live='([^']*)' replayed='([^']*)'"),
    "live_only_edge": re.compile(r"live-only edge (\S+) -\[(\w+)\]-> (\S+) x(\d+)"),
}


def items(path: Path) -> dict:
    out = {k: set() for k in ITEM_RES}
    for line in path.read_text().splitlines():
        for kind, rx in ITEM_RES.items():
            m = rx.search(line)
            if m:
                out[kind].add(m.groups())
    return out


def git(*args: str, binary: bool = False):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=not binary).stdout


def main() -> int:
    common = Path(git("rev-parse", "--git-common-dir").strip())
    store_path = common / "seldon" / "events.jsonl"
    store = store_path.read_bytes()
    seal_blob = git("cat-file", "blob", f"{CUT_OVER_SEAL}:seldon_events.jsonl", binary=True)
    head_ref = git("rev-parse", "refs/seldon/events").strip()
    head_blob = git("cat-file", "blob", f"{head_ref}:seldon_events.jsonl", binary=True)
    first_ref = git("rev-list", "--max-parents=0", "refs/seldon/events").strip()
    n_seals = int(git("rev-list", "--count", "refs/seldon/events").strip())

    print("## 1. The store against the cut-over's seal")
    print(f"store {store_path}: {store.count(b'\n')} lines, {len(store)} bytes")
    print(f"ref root commit {first_ref[:8]} (cut-over seal {CUT_OVER_SEAL[:8]}): "
          f"{'same' if first_ref == CUT_OVER_SEAL else 'DIFFERENT'}; {n_seals} seal commits on the ref")
    print(f"cut-over seal blob: {seal_blob.count(b'\n')} lines, {len(seal_blob)} bytes")
    print(f"ref head {head_ref[:8]} blob is an append to the cut-over seal: {head_blob.startswith(seal_blob)}")
    print(f"store on disk is an append to the ref head blob: {store.startswith(head_blob)}")

    lines = [ln for ln in store.split(b"\n") if ln.strip()]
    evs = [json.loads(ln) for ln in lines]
    texts = [ln.decode() for ln in lines]
    ids = Counter(e.get("event_id") for e in evs if e.get("event_id"))
    dup = {i: c for i, c in ids.items() if c > 1}
    before_ids = {e.get("event_id") for e in evs[:CUT_OVER_LINES] if e.get("event_id")}
    dup_after = [i for i in dup if any(e.get("event_id") == i for e in evs[CUT_OVER_LINES:])]
    tail = evs[CUT_OVER_LINES:]
    tail_reused = [e["event_id"] for e in tail if e.get("event_id") in before_ids]
    ts = [e.get("timestamp") for e in tail]
    inversions = sum(1 for a, b in zip(ts, ts[1:]) if a and b and b < a)
    pre_window = ts_all = [e.get("timestamp") for e in evs[CUT_OVER_LINES - len(tail):CUT_OVER_LINES]]
    pre_inversions = sum(1 for a, b in zip(ts_all, ts_all[1:]) if a and b and b < a)
    early = [e.get("timestamp") for e in tail if e.get("timestamp") and e["timestamp"] < CUT_OVER_AT]
    print(f"events: {len(evs)}; after the cut-over (line > {CUT_OVER_LINES}): {len(tail)}")
    print(f"duplicate event ids in the whole store: {len(dup)}; of them with a copy after the cut-over: {len(dup_after)}")
    print(f"tail events reusing an id from before the cut-over: {len(tail_reused)}")
    print(f"tail timestamps out of order with the line before: {inversions}; tail events stamped before the "
          f"cut-over: {len(early)} {early[:3]}")
    print(f"the same count over the {len(tail)} lines before the cut-over (baseline): {pre_inversions}")

    now, before = items(NOW), items(BEFORE)
    print("\n## 2. Today's MISMATCH items against the same comparison on the cut-over's store")

    def touching(aid: str):
        hits = [(n + 1, evs[n]) for n, raw in enumerate(texts) if aid in raw]
        pre = [h for h in hits if h[0] <= CUT_OVER_LINES]
        post = [h for h in hits if h[0] > CUT_OVER_LINES]
        return pre, post

    from seldon.config import get_neo4j_driver, load_project_config

    driver = get_neo4j_driver(load_project_config(Path.cwd()))
    with driver.session(database=DATABASE) as s:
        def node(aid):
            r = s.run("MATCH (n:Artifact {artifact_id:$a}) RETURN n.created_at AS c, n.updated_at AS u, "
                      "n.name AS name", a=aid).single()
            return dict(r) if r else None

        def edge(a, rel, b):
            r = s.run(f"MATCH (x:Artifact {{artifact_id:$a}})-[r:`{rel}`]->(y:Artifact {{artifact_id:$b}}) "
                      "RETURN collect(properties(r)) AS ps", a=a, b=b).single()
            return r["ps"] if r else []

        verdicts = Counter()
        for kind in ITEM_RES:
            print(f"\n### {kind}: {len(now[kind])} today, {len(now[kind] & before[kind])} identical in the "
                  f"cut-over-store run")
            for it in sorted(now[kind]):
                in_before = it in before[kind]
                aids = [it[0]] if kind != "live_only_edge" else [it[0], it[2]]
                post_events = []
                for a in aids:
                    pre, post = touching(a)
                    post_events += [(n, e.get("event_type"), e.get("timestamp")) for n, e in post]
                if kind == "live_only_edge":
                    copies = edge(it[0], it[1], it[2])
                    stamp = {"live copies": len(copies),
                             "created_at": sorted(str(c.get("created_at")) for c in copies)}
                    rel_post = [(n + 1, evs[n].get("event_type"), evs[n].get("timestamp"))
                                for n, raw in enumerate(texts)
                                if n >= CUT_OVER_LINES and it[0] in raw and it[2] in raw]
                    follows = (not in_before) or bool(rel_post)
                    print(f"- {it[0][:8]} -[{it[1]}]-> {it[2][:8]}: in cut-over-store run {in_before}; "
                          f"edge props {stamp}; post-cut-over events naming both ends {rel_post[:3]}")
                else:
                    nd = node(it[0])
                    follows = (not in_before) or bool(post_events)
                    print(f"- {it} : in cut-over-store run {in_before}; live node {nd}; post-cut-over events "
                          f"{post_events[:4]}")
                verdicts[(kind, "follows" if follows else "present before")] += 1
    driver.close()
    print("\n## 3. Verdict counts")
    for k, v in sorted(verdicts.items()):
        print(f"{k[0]}: {k[1]} {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
