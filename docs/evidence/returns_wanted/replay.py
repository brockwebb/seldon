"""SEL-284 Part A step 4: replay AD-036-R65 over factory's table of returns (DIAG-033), read only.

    python docs/evidence/returns_wanted/replay.py <returns.jsonl> > docs/evidence/returns_wanted/replay.md

A return in the table waited on a consumer-local task when `local_predecessors` is not empty. Under R65 such a wait
exists only when the answering section names the task, and the table's `cited_in_body` says whether the return's text
(the section, verbatim) does. The producer wait (AD-036-R35) is unchanged and is not in the 136.

`held_by_local_predecessor_h` is the hours a return stood ready (registered, producer finished) while its predecessor was
open, as DIAG-033 measured it. It is not all saved: every consumer's dispatcher runs one build task at a time, oldest
first, so part of that time was a queue the return would have stood in anyway. The table cannot split the two."""
import json
import sys
from statistics import median

rows = [json.loads(x) for x in open(sys.argv[1], encoding="utf-8") if x.strip()]
named = [r for r in rows if r["local_predecessors"]]
cited = [r for r in named if any(p["cited_in_body"] for p in r["local_predecessors"])]
gone = [r for r in named if r not in cited]
held = [r for r in gone if r["held_by_local_predecessor_h"]]
hours = [r["held_by_local_predecessor_h"] for r in held]
closed = [r for r in rows if r["nothing_to_build"]]
both = [r for r in gone if r["nothing_to_build"]]

print("# Replay of AD-036-R65 over the 175 returns of factory's DIAG-033\n")
print("Made by `docs/evidence/returns_wanted/replay.py` from factory's `docs/evidence/diag033/returns.jsonl`, read only.\n")
print("| | returns |\n|---|---|")
print(f"| in the table | {len(rows)} |")
print(f"| written `After:` a task of the consumer's | {len(named)} |")
print(f"| of those, the return's text never names that task (the filing's 136) | {len(gone)} |")
print(f"| **waits of those that would not have been written** | **{len(gone)}** |")
# Zero by construction: the rule writes a consumer-local wait only from the section's own `**After:**`, and none had one.
print(f"| **waits of those that would still have been written** | **0** |")
print(f"| waits on a task the text does name | {len(cited)} |\n")
print(f"Of the {len(gone)}, {len(held)} stood ready while the named task was open: {sum(hours):,.0f} hours in all, median "
      f"{median(hours):.1f}, {sum(h > 24 for h in hours)} over 24 hours and {sum(h > 72 for h in hours)} over 72.\n")
print("The hours are an upper bound on what the rule saves. A consumer runs one build task at a time, oldest first, so a "
      "return with no `After:` still stands in line behind older work that can run. What it no longer waits behind is a "
      "task that cannot.\n")
#: What each of the six says of the task it names, read by hand from the return files.
READ = {"HB-92": "builds on what HB-91 left, so the order was real; written by hand, not by `seldon cc return`",
        "HB-218": "corrects advice HB-217 gave; can run without it",
        "ICSP-037": "names ICSP-019 as an example of a session",
        "CTAI-017": "says CTAI-016 already answered another filing",
        "CTAI-033": "answers filings CTAI-032 left open; both squiddy tasks had landed",
        "FAC-433": "names FAC-415 as an example of a premise; this wait is the fault SEL-258 fixed"}
print(f"The {len(cited)} whose text names the task would carry no wait either, unless the answering session writes it as "
      "`**After:**`. Read by hand, one needed the order:\n")
print("| repository | return | names | held, hours | what the text says of it |\n|---|---|---|---|---|")
for r in cited:
    print(f"| {r['repo']} | {r['token']} | {', '.join(p['token'] for p in r['local_predecessors'] if p['cited_in_body'])} "
          f"| {r['held_by_local_predecessor_h'] or 0:.1f} | {READ[r['token']]} |")
print("\n## The longest that would not have waited\n\n| repository | return | behind | hours |\n|---|---|---|---|")
for r in sorted(held, key=lambda x: -x["held_by_local_predecessor_h"])[:10]:
    print(f"| {r['repo']} | {r['token']} | {', '.join(p['token'][:40] for p in r['local_predecessors'])} "
          f"| {r['held_by_local_predecessor_h']:.1f} |")
print(f"\n## The reply header\n\nNo filing in the table carries `**Reply wanted:**`, which is new, so its effect cannot be "
      f"replayed. {len(closed)} of the {len(rows)} returns were closed at filing by `**Nothing to build:**`"
      f"{f' ({len(both)} of them are among the {len(gone)})' if both else ''}.")
