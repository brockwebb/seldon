"""The longest time nothing moved in a scaffold project while a supervisor was at work in it.

    python still.py <basetemp> <out.jsonl> <file that ends the watch>

Run beside a test run that was given `--basetemp <basetemp>`. Once a second it reads each project as the scaffold's
`wait_until` does (`_moved`), and it writes a project's longest still stretch whenever that grows, with the load then.
"""
import json
import os
import sys
import time
from pathlib import Path

from tests.dispatch_scaffold import LEASE_DIR, _moved, lease_readings

base, out, end = map(Path, sys.argv[1:4])
seen: dict = {}
longest: dict = {}
while not end.exists():
    for p in base.glob("*/*/proj"):
        if not (p / LEASE_DIR).is_dir():
            continue
        try:
            busy = any(x["alive"] for x in lease_readings(p).values()) or any((p / LEASE_DIR).glob("*.removing"))
            now, state = time.monotonic(), _moved(p)
        except OSError:
            continue                    # a file went between the listing and the reading
        if not busy or seen.get(p, (None,))[0] != state:
            seen[p] = (state, now)
            continue
        still = now - seen[p][1]
        if still > longest.get(p, 5):
            longest[p] = still
            with out.open("a") as fh:
                fh.write(json.dumps({"test": p.parent.name, "still_s": round(still, 1), "load": round(os.getloadavg()[0]),
                                     "last": max(state, key=lambda f: f[2])[0].split("/proj/")[-1]}) + "\n")
    time.sleep(1)
