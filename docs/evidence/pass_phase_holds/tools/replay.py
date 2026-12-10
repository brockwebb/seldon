"""SEL-218 evidence tool: each of a consumer's passes refused naming seldon in phase `pass`, beside what seldon's pass
was doing at that moment.

Read-only. Usage:

    python docs/evidence/pass_phase_holds/tools/replay.py <consumer checkout> <seldon checkout> <day YYYY-MM-DD>

For each `dispatch_refused` record of reason `environment_in_flight` in the consumer's store that names seldon in
phase `pass` on that day: the read time (the record's timestamp), seldon's holder and its acquisition, the hold's
release from seldon's `lock_journal.jsonl`, and seldon's records from the acquisition to the release, with the read
time marked. The last record before the read and the first after it bound the stretch the read fell in. Records a
Desktop or a session wrote meanwhile (actor `cc`, `governed_sync`) are counted, not listed.
"""
import json
import sys
from collections import Counter
from pathlib import Path

from seldon.core.events import read_events

#: Records seldon's pass itself writes; the others in a window are another hand's (a Desktop's `seldon cc register`).
PASS_ACTORS = ("dispatcher",)


def main() -> int:
    consumer, seldon, day = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    journal = [json.loads(x) for x in (seldon / ".seldon" / "lock_journal.jsonl").read_text().splitlines() if x.strip()]
    released = {(r["holder"], r["request_id"]): r for r in journal if r.get("event") == "released"}
    acquired = {(r["holder"], r["at"][:19]): r for r in journal
                if r.get("event") == "acquired" and r.get("lock") == "pass_lease"}
    sel = [e for e in read_events(seldon) if (e.get("timestamp") or "")[:10] == day]
    n = 0
    for e in read_events(consumer):
        p = e.get("payload") or {}
        if e.get("event_type") != "dispatch_refused" or p.get("reason") != "environment_in_flight":
            continue
        if not (e.get("timestamp") or "").startswith(day):
            continue
        h = (p.get("held") or {}).get("seldon")
        if not h or h.get("phase") != "pass":
            continue
        n += 1
        t = e["timestamp"]
        acq = acquired.get((h["holder"], h["acquired_at"][:19]))
        rel = released.get((h["holder"], acq["request_id"])) if acq else None
        end = rel["at"] if rel else "9999"
        print(f"\n## {n}. read {t[11:19]}Z, holder {h['holder'].rsplit(':', 1)[-1]}, acquired "
              f"{h['acquired_at'][11:19]}Z, released {end[11:19]}Z"
              + (f" (held {rel['held_s']:.0f} s)" if rel else " (release not in the journal)"))
        marked, others = False, Counter()
        for x in sel:
            ts = x["timestamp"]
            if not (h["acquired_at"] <= ts <= end):
                continue
            if not marked and ts > t:
                print(f"   {t[11:19]} <<< the consumer read the lease here")
                marked = True
            if x.get("actor") not in PASS_ACTORS:
                others[x.get("actor")] += 1
                continue
            q = x.get("payload") or {}
            what = q.get("source_file") or q.get("sha") or q.get("task_id") or q.get("artifact_id") or ""
            extra = q.get("repository") or q.get("outcome") or q.get("to_state") or ""
            print(f"   {ts[11:19]} {x['event_type']} {str(what)[:80]} {extra}")
        if not marked:
            print(f"   {t[11:19]} <<< the consumer read the lease here")
        if others:
            print(f"   (records by other hands in the hold: {dict(others)})")
    print(f"\n{n} refusals naming seldon in phase pass on {day}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
