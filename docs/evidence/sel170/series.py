"""SEL-170 ADDENDUM 02: is the record of estimate against actual a usable series, and is it fit for a control chart?

Read only, zero model calls. Run from the repository root:
    python docs/evidence/sel170/series.py > docs/evidence/sel170/series.out.txt

The record is `seldon.core.qc.spend_rows` over every registered repository (one row per `dispatch_finished`), the
same rows `seldon qc spend-points --rows` prints. This script adds:

1. the series' extent: rows, earliest and latest, recorded against reconstructed, the rows with no ratio and why, and
   the launches with no finish (a session that ended without a row), per repository;
2. Wheeler's individuals and moving range (XmR) chart on ln(actual / estimate), in finish order, overall and per class
   with at least 30 rows: centre, average moving range, sigma = mR-bar / d2 (d2 = 1.128 for n = 2), natural process
   limits centre +- 3 sigma as multiples of the estimate, the points outside them, and where 10 times the estimate
   sits in sigma units (Wheeler and Chambers, Understanding Statistical Process Control; Shewhart 1931, the source
   SEL-158 ADDENDUM 01 names);
3. every row past 10 times its estimate, with its finish's stop.
"""
from __future__ import annotations

import json
import math
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from seldon.config import load_project_config  # noqa: E402
from seldon.core import events as EV  # noqa: E402
from seldon.core import qc as Q  # noqa: E402

D2 = 1.128          # the bias constant of the moving range of two (Wheeler and Chambers, table A.2)
KILL = 10


def xmr(values: list) -> dict:
    if len(values) < 2:
        return {"n": len(values)}
    centre = sum(values) / len(values)
    mrs = [abs(b - a) for a, b in zip(values, values[1:])]
    mr_bar = sum(mrs) / len(mrs)
    sigma = mr_bar / D2
    ucl, lcl = centre + 3 * sigma, centre - 3 * sigma
    return {"n": len(values), "centre_mult": round(math.exp(centre), 4), "mr_bar": round(mr_bar, 4),
            "sigma_log": round(sigma, 4), "ucl_mult": round(math.exp(ucl), 4), "lcl_mult": round(math.exp(lcl), 4),
            "above_ucl": sum(1 for v in values if v > ucl), "below_lcl": sum(1 for v in values if v < lcl),
            "kill_10_in_sigma": round((math.log(KILL) - centre) / sigma, 2) if sigma else None,
            "mr_ucl_log": round(3.268 * mr_bar, 4)}


def main() -> None:
    project = Path(os.environ.get("SELDON_PRIMARY_CHECKOUT") or ROOT)
    config = load_project_config(ROOT)
    repos = Q.spend_repositories(project, config)
    rec = Q.spend_rows(repos)
    rows = rec["rows"]
    print(f"repositories: {sorted(repos)}; unread: {rec['unread']}")
    print(f"rows: {len(rows)}; earliest {rows[0]['finished_at'] if rows else None}; latest "
          f"{rows[-1]['finished_at'] if rows else None}")
    print(f"by source: {dict(Counter(r['source'] for r in rows))}")
    print(f"by repository: {dict(Counter(r['repository'] for r in rows))}")
    why = Counter(Q._excluded_why(r) or 'has a ratio' for r in rows)
    print(f"no ratio, by why: {{{', '.join(f'{k}: {v}' for k, v in sorted(why.items()))}}}")
    print("launches with no finish (a session that ended without a row), per repository:")
    for name in sorted(repos):
        try:
            events = EV.read_events_uncached(repos[name])
        except Exception as exc:                                    # noqa: BLE001 - printed
            print(f"  {name}: unread ({exc})")
            continue
        fin = {(e.get("payload") or {}).get("child_session_id") for e in events
               if e.get("event_type") == "dispatch_finished"}
        launched = [(e.get("payload") or {}) for e in events if e.get("event_type") == "dispatch_launched"]
        missing = [p for p in launched if p.get("child_session_id") not in fin]
        kinds = Counter()
        later = {}
        for e in events:
            p = e.get("payload") or {}
            if e.get("event_type") in ("dispatch_lease_reaped", "dispatch_released_unfinished", "dispatch_holder_gone"):
                later[p.get("task_id")] = e.get("event_type")
        for p in missing:
            kinds[later.get(p.get("task_id"), "no finish record (in flight, or the holder ended without one)")] += 1
        print(f"  {name}: {len(launched)} launches, {len(missing)} with no finish: {dict(kinds)}")
    used = [r for r in rows if not Q._excluded_why(r)]
    print()
    print("XmR on ln(actual/estimate), finish order (multiples of the estimate):")
    print(f"  overall {json.dumps(xmr([math.log(r['ratio']) for r in used]))}")
    by = {}
    for r in used:
        by.setdefault(r.get("class") or "unclassed", []).append(math.log(r["ratio"]))
    for c, vals in sorted(by.items()):
        if len(vals) >= Q.SPEND_POINTS_MIN_CLASS_N:
            print(f"  {c} {json.dumps(xmr(vals))}")
    print()
    print(f"rows past {KILL} times their estimate:")
    for r in used:
        if r["ratio"] > KILL:
            events = EV.read_events_uncached(repos[r["repository"]])
            fin = next((e.get("payload") or {} for e in events if e.get("event_type") == "dispatch_finished"
                        and (e.get("payload") or {}).get("child_session_id") == r["child_session_id"]), {})
            print(f"  {r['repository']} {r['source_file']} estimate {r['estimate']} actual {r['actual']} ratio "
                  f"{r['ratio']} outcome {r['outcome']} hard_stop {(fin.get('hard_stop') or {}).get('reasons')} "
                  f"finished {r['finished_at']} source {r['source']}")
    print()
    print("the ten largest ratios:")
    for r in sorted(used, key=lambda r: -r["ratio"])[:10]:
        print(f"  {r['ratio']:>8} {r['repository']} {r['source_file']} outcome {r['outcome']} ({r['source']})")


if __name__ == "__main__":
    main()
