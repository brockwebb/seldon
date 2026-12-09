"""SEL-207 step 1: classify every lopsided run of a SEL-159 ``diag`` round (``min(granted) <= 1``).

    python docs/evidence/sel207/summarize_diag.py RUNS.jsonl

Barging: the starved reserver first asked for the lock before the other's last grant, i.e. while the other was still
taking and re-taking it. Start race: it first asked after the other's last grant (there was nothing left to contend
for). Times are seconds after ``go``.
"""
import json
import statistics as st
import sys

recs = [json.loads(ln) for ln in open(sys.argv[1]) if ln.strip()]
loads = [r["load1"] for r in recs]
print(f"runs {len(recs)} reds(old assertion) {sum(r['red'] for r in recs)} "
      f"load1 min {min(loads)} median {st.median(loads)} max {max(loads)}")
print(f"every total 30: {all(sum(r['granted']) == 30 for r in recs)}")
rows = {"barging": [], "start race": []}
for r in recs:
    lo = r["granted"].index(min(r["granted"]))
    hi = 1 - lo
    if r["granted"][lo] > 1:
        continue
    kind = "barging" if r["first_ask"][lo] < r["last_grant"][hi] else "start race"
    rows[kind].append(r)
    print(f"{kind:10} {r['granted']} load1 {r['load1']}: starved asked at {r['first_ask'][lo]:.3f}, "
          f"other granted {r['first_grant'][hi]:.3f}..{r['last_grant'][hi]:.3f}, "
          f"starved's last ask {r['last_ask'][lo]:.3f}")
for kind, rs in rows.items():
    print(f"{kind}: {len(rs)} (of which granted 0: {sum(min(r['granted']) == 0 for r in rs)})")
margin = sorted(min(r["last_ask"]) - max(r["first_ask"]) for r in recs)
print(f"asking-window overlap, min(last_ask) - max(first_ask): min {margin[0]:.3f} "
      f"p1 {margin[len(margin) // 100]:.3f} median {margin[len(margin) // 2]:.3f}; "
      f"runs not overlapping: {sum(m <= 0 for m in margin)}")
