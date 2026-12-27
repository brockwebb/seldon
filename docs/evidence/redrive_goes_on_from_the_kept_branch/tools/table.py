"""SEL-344: the replay's table, from `rows.json` (count.py) and `replay_rows.json` (replay.py). `python table.py`"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
rows = {r["block_event"]: r for r in json.loads((HERE / "rows.json").read_text(encoding="utf-8"))}
print("| # | Repo | Block | Class | Tokens | As filed | With no addendum | Kept commits apply to main | Relaunch changed files "
      "beyond the kept ones | It ended |")
print("|---|---|---|---|---|---|---|---|---|---|")
no_session = []
for n, x in enumerate(json.loads((HERE / "replay_rows.json").read_text(encoding="utf-8")), 1):
    r = rows[x["block_event"]]
    b = r["beyond_kept"]
    size = lambda v: v if isinstance(v, int) else len(v)
    beyond = "not readable" if b is None else sum(size(v) for v in b.values())
    ended = r["outcome"] + (f" {r['outcome_reason']}" if r["outcome_reason"] else "")
    print(f"| {n} | {r['repo']} {r['task_id'][:8]} | {r['reason']} | {r['red_class'] or '-'} | {r['tokens']} | {x['filed']} | "
          f"{x['no_addendum']} | {'yes' if x['applies_to_main'] else 'no'} | {beyond} | {ended} |")
    if x["no_addendum"] == "merge" and x["applies_to_main"]:
        no_session.append((n, r["tokens"], beyond, ended))
print()
for row in no_session:
    print(row)
