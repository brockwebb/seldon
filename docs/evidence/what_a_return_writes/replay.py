"""SEL-347 Part A step 2, read-only: what a blanket "every return writes these paths" line would have held apart.

  python docs/evidence/what_a_return_writes/replay.py --repo ~/GitHub/critical-thinking-ai

Reads the repository's event store and task files; writes nothing but stdout. No model, no network, no graph.

- A return is a task file with a Returns header. One closed at filing never launches and holds nobody, so only returns
  that launched are judged. "By default" means its Touches is the writer's own `docs/evidence/<token>/`.
- It wrote the graph when a merged finish's `undeclared_writes` holds a file under GRAPH (for a return whose own Touches
  names the graph, when the commits of its merge do).
- A pair is a default return and another task that names a path under GRAPH in its Touches and is not exclusive (an
  exclusive task runs alone whatever a return says). The pair "would have waited" when one was running while the other was
  open and waited on nothing local: the moment a second lane could start it beside the first. The book had one lane
  until 2026-12-25, so before that day this is what two lanes would have met, not what happened.
- Two default returns make a pair too, because the line would be on both.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from seldon.core import dispatch as D  # noqa: E402
from seldon.core import returns as RT  # noqa: E402
from seldon.core.numbering import file_token  # noqa: E402

GRAPH = "graphs/critical-thinking-evidence/"


def when(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def graph_files(repo, finish):
    """Graph files of the commits a merged finish landed: base..commit, the commits the branch itself made."""
    m = finish.get("merge") or {}
    if not (m.get("commit") and finish.get("base")):
        return []
    out = subprocess.run(["git", "log", "--name-only", "--format=", f"{finish['base']}..{m['commit']}", "--", GRAPH],
                         cwd=repo, capture_output=True, text=True, check=True).stdout
    return sorted({f for f in out.splitlines() if f})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", required=True, type=Path)
    ap.add_argument("--since", default="2026-12-18T00:00:00Z")
    a = ap.parse_args()
    since, tasks, created = when(a.since), {}, {}
    for line in open(a.repo / "seldon_events.jsonl", encoding="utf-8"):
        e = json.loads(line)
        p = e.get("payload") or {}
        if e["event_type"] == "artifact_created":
            props = p.get("properties") or p
            if props.get("source_file"):
                created.setdefault(props["source_file"], when(e["timestamp"]))
        elif e["event_type"] in ("dispatch_launched", "dispatch_finished"):
            t = tasks.setdefault(p["source_file"], {"runs": [], "undeclared": [], "finish": None})
            if e["event_type"] == "dispatch_launched":
                t["runs"].append([when(e["timestamp"]), None])
            else:
                if t["runs"] and t["runs"][-1][1] is None:
                    t["runs"][-1][1] = when(e["timestamp"])
                t["undeclared"] += (p.get("merge") or {}).get("undeclared_writes") or []
                if p.get("outcome") == "merged":
                    t["finish"] = p
    rows, filed, unknown = {}, 0, []
    now = datetime.now(since.tzinfo)
    for f in sorted((a.repo / "cc_tasks").glob("*.md")):
        rel = f"cc_tasks/{f.name}"
        text = f.read_text(encoding="utf-8", errors="replace")
        is_return = RT.returns_value(text) is not None
        if is_return and created.get(rel, since - timedelta(1)) >= since:
            filed += 1
        t = tasks.get(rel)
        if not t or not t["runs"] or (t["runs"][-1][1] or now) < since:
            continue
        h = D.parse_concurrency_headers(text)
        c = D.parse_concurrency(h["Exclusive"], h["Touches"], {})
        tok = str(file_token(rel) or f.stem)
        default = is_return and c["paths"] == [RT.default_touches(tok)]
        named = any(D.globs_may_overlap(x, GRAPH + "**") for x in c["paths"])
        wrote = [w for w in t["undeclared"] if w.startswith(GRAPH)]
        if not wrote and t["finish"] and named:
            wrote = graph_files(a.repo, t["finish"])
        if is_return and not t["finish"]:
            unknown.append(tok)
        if rel not in created:
            print(f"no artifact_created row for {tok}; its first launch stands for its filing")
        rows[rel] = {"tok": tok, "return": is_return, "default": default, "named": named, "exclusive": c["exclusive"],
                     "wrote": len(set(wrote)), "runs": [(s, e or now) for s, e in t["runs"]],
                     "open": created.get(rel, t["runs"][0][0]), "merged": bool(t["finish"]),
                     "after": D._header_value(text, D.HEADER_AFTER) or ""}
    ran = [r for r in rows.values() if r["return"]]
    print(f"returns registered since {a.since}: {filed}; returns that ran since then: {len(ran)} "
          f"({len(unknown)} with no merged finish: {', '.join(unknown) or 'none'})")
    print("\n| Return | Touches | Graph files written |\n|---|---|---|")
    for r in sorted(ran, key=lambda r: r["runs"][0][0]):
        kind = "exclusive" if r["exclusive"] else "default" if r["default"] else \
            "its section's, names the graph" if r["named"] else "its section's, no graph path"
        print(f"| {r['tok']} | {kind} | {r['wrote']} |")
    d = [r for r in ran if r["default"]]
    print(f"\ndefault Touches: {len(d)}; wrote the graph: {sum(1 for r in d if r['wrote'])}; "
          f"did not: {sum(1 for r in d if not r['wrote'])}")

    def waits(x, y):
        """Seconds x was running while y was open, had not finished, and named no wait on x."""
        if x["tok"] in y["after"]:
            return 0
        first = y["runs"][0][0]
        return sum(max(0, (min(e, first) - max(s, y["open"])).total_seconds()) for s, e in x["runs"] if e >= since)

    others = [r for r in rows.values() if not r["exclusive"] and (r["default"] or r["named"])]
    print("\n| Default return | Other writer | Return wrote the graph | Other wrote the graph | Minutes |\n|---|---|---|---|---|")
    needed = idle = 0
    idle_min = needed_min = 0.0
    seen = set()
    for r in d:
        for o in others:
            key = frozenset((r["tok"], o["tok"]))
            if o is r or key in seen:
                continue
            seen.add(key)
            mins = (waits(r, o) + waits(o, r)) / 60
            if mins < 1:
                continue
            both = bool(r["wrote"]) and bool(o["wrote"])
            needed, idle = needed + both, idle + (not both)
            needed_min, idle_min = needed_min + mins * both, idle_min + mins * (not both)
            print(f"| {r['tok']} | {o['tok']} | {'yes' if r['wrote'] else 'no'} | {'yes' if o['wrote'] else 'no'} | "
                  f"{mins:.0f} |")
    print(f"\npairs that would have waited: {needed + idle}; both wrote the graph (the wait was needed): {needed}, "
          f"{needed_min / 60:.1f} h; one or neither did (waited for nothing): {idle}, {idle_min / 60:.1f} h")


if __name__ == "__main__":
    main()
