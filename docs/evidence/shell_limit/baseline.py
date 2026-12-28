#!/usr/bin/env python3
"""SEL-353: the numbers to watch, by CLI version and repository. Read-only.

    baseline.py <factory counts.json> <repos root>

From factory's `count.py` output: the sessions with a timed-out shell call and those with a second one. From each
session's log: its length, launch to its last timed record. Run it again on a new `counts.json` after the release;
compare on one CLI version only, or seldon (limit set) with the repositories where it is not, at the same time.
"""
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sel351"))
from reread import HEADER, _launches  # noqa: E402

STAMP = re.compile(r'"timestamp":\s?"(\d{4}-[^"]+Z)"')


def seconds(text: str) -> float:
    return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()


def lengths(job):
    path, launches = job
    child, last, out = None, None, {}
    with open(path, errors="replace") as fh:
        for ln in fh:
            if m := HEADER.match(ln):
                before = [x for x in launches if x[0] <= m.group(1)]
                child = before[-1] if before else None
            elif child and ln.startswith("{") and (last := STAMP.findall(ln[-1500:])):
                out[child[1]] = seconds(last[-1]) - seconds(child[0])
    return out


def main() -> None:
    counts, root = sys.argv[1:3]
    sessions = json.loads(Path(counts).read_text())["sessions"]
    jobs = {}
    for repo in sorted({s["repo"] for s in sessions}):
        for ln in _launches(Path(root) / repo):
            jobs.setdefault(str(Path(root) / repo / ln["log"]), set()).add((ln["at"], ln["child"]))
    want = {s["child"] for s in sessions}
    jobs = [(p, sorted(v)) for p, v in jobs.items() if any(c in want for _t, c in v) and Path(p).is_file()]
    length = {}
    with ProcessPoolExecutor(4) as pool:
        for got in pool.map(lengths, jobs, chunksize=8):
            length.update(got)
    print("cli\trepositories\tsessions\twith a timeout\twith a second\tshare second\tmedian length, minutes (sessions read)")
    for cli in sorted({s["cli"] or "none" for s in sessions}) + ["all"]:
        for name, keep in (("seldon", lambda r: r == "seldon"), ("others", lambda r: r != "seldon")):
            mine = [s for s in sessions if (cli == "all" or (s["cli"] or "none") == cli) and keep(s["repo"])]
            hit = [s for s in mine if s["timeouts"]]
            two = [s for s in hit if len(s["timeouts"]) > 1]
            ts = [length[s["child"]] / 60 for s in mine if s["child"] in length]
            print(f"{cli}\t{name}\t{len(mine)}\t{len(hit)}\t{len(two)}\t"
                  f"{f'{100 * len(two) / len(hit):.0f}%' if hit else '-'}\t"
                  f"{f'{median(ts):.0f}' if ts else '-'} ({len(ts)})")


if __name__ == "__main__":
    main()
