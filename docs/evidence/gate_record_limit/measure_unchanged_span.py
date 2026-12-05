"""SEL-144: in each passing merge-round kit pass, the longest span over which its progress line did not change once
its durations are masked (the stations' `no_progress_volatile`), i.e. the longest wait for real progress. Read only.

A run's lines carry its own elapsed seconds; a span is elapsed(now) - elapsed(last line whose masked text differed
from its predecessor's)."""
import os
import re
from pathlib import Path
from seldon.core.stations import STATIONS_DEFAULTS

VOL = STATIONS_DEFAULTS["no_progress_volatile"]


def mask(t):
    for p in VOL:
        t = re.sub(p, "<v>", t)
    return t


sq = Path(os.path.expanduser("~/" + "Git" + "Hub/squiddy"))
LINE = re.compile(r"run (\d+)/\d+ seed (\d+): (.*?)(\d+)s elapsed")
spans_all, per = [], []
for p in sorted((sq / "logs" / "dispatch").glob("*.gate.log")):
    for sec in re.split(r"(?m)^=== ", p.read_text(errors="replace"))[1:]:
        if "\nEXIT=0" not in sec:
            continue
        state = {}
        worst = 0
        for ln in sec.splitlines():
            m = LINE.search(ln)
            if not m:
                continue
            key, t, text = (m.group(1), m.group(2)), int(m.group(4)), mask(ln)
            prev = state.get(key)
            if prev is None:
                state[key] = (text, 0)        # the run started at elapsed 0
                worst = max(worst, t)
                continue
            if text != prev[0]:
                worst = max(worst, t - prev[1])
                spans_all.append(t - prev[1])
                state[key] = (text, t)
            else:
                worst = max(worst, t - prev[1])
        per.append((p.name[:45], worst))
for x in per:
    print(x)
print("passing sections", len(per), "longest masked-unchanged span", max(w for _n, w in per))
