"""SEL-334 replay: the changed streak reader over the three `Needs seldon` holds of 2026-12-26.

Reads seldon's, squiddy's and factory's event stores, the two pass logs and git; writes nothing but stdout. At every logged
pass between the task's registration and its launch, c20 is asked again over the events recorded
by then, and the streak is advanced as `_stuck` advances it (threshold 3). Each episode is run under both containment
tests: the one of that day (plain ancestry) and SEL-333's, on main now.
    PYTHONPATH=. python docs/evidence/held_for_a_release_is_waiting/replay.py <directory that holds the three checkouts>
"""
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from seldon import release as REL
from seldon.commands import dispatch as S
from seldon.core import dispatch as D
from seldon.core.events import read_events

THRESHOLD = 3
WORKERS = 3                 # episodes read at once: each loads two event stores and makes short git calls
SEL333 = REL.lacking
#: (repository, its pass log, task, registered, launched, when it rang) from factory docs/evidence/diag046/episodes.md
EPISODES = (("squiddy", "logs/squiddy_dispatch.log", "SQ-285", "2026-12-26T13:39:02", "2026-12-26T14:38:20", "13:54:09"),
            ("factory", "logs/seldon_dispatch.log", "FAC-678", "2026-12-26T18:06:38", "2026-12-26T20:11:07", "18:22:43"),
            ("squiddy", "logs/squiddy_dispatch.log", "SQ-288", "2026-12-26T20:11:45", "2026-12-26T22:13:35", "20:25:43"))


def ancestry(checkout, needed, sha, live=False):
    """The containment test as it stood on 2026-12-26."""
    return SEL333(checkout, needed, sha, live=True)


def passes(log: Path, start: str, end: str) -> list:
    """Every fire in the window. One the log ends as `refused: environment_in_flight` had already counted its streak: all
    three passes SQ-288 rang on (20:11, 20:19 and 20:25) ended that way."""
    fires = re.findall(r"^=== (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)Z \|", log.read_text(encoding="utf-8", errors="replace"), re.M)
    return [f for f in fires if start <= f <= end]


def runs(repo: Path, seldon: list, own: list, at: str) -> str:
    """The release the repository's pass ran at `at`: its own link's (from its trials' moves), else `current`."""
    if REL.readable_consumer_release(REL.home(), repo) is not None:
        moves = [e for e in own if e["event_type"] == REL.EVENT_RELEASE_PINNED]
        before = [e for e in moves if e["timestamp"] <= at]
        return before[-1]["payload"]["to"] if before else moves[0]["payload"]["from"]
    return [e for e in seldon if e["event_type"] == REL.EVENT_RELEASE_PROMOTED and e["timestamp"] <= at][-1]["payload"]["to"]


def one(job: tuple) -> str:
    """One episode under one containment test, as text: one line for each run of passes that read the same."""
    root, (repo_name, log, task, start, end, rang), old = job
    REL.lacking = ancestry if old else SEL333
    repo, source = root / repo_name, root / "seldon"
    seldon_all, own_all = ([e for e in read_events(p) if e.get("timestamp")] for p in (source, repo))
    rel = next(f for f in sorted((repo / "cc_tasks").glob(f"*_{task}_*.md"))
               if "_RESULT" not in f.name and "_ADDENDUM" not in f.name).relative_to(repo)
    out, state, last = [f"{repo_name} {task}: rang at {rang} on the day"], {}, None
    for at in passes(repo / log, start, end):
        sha = runs(repo, seldon_all, own_all, at)
        row = {"task_id": task, "candidate": True, "source_file": str(rel), "eligible": True, "failed": [], "criteria": {}}
        S.release_holds_change(repo, [row], seldon_events=[e for e in seldon_all if e["timestamp"] <= at],
                               own_events=[e for e in own_all if e["timestamp"] <= at],
                               release={"sha": sha, "root": "", "source": str(source), "live": False})
        refused = {k: {"criterion": v["criterion"]} for k, v in S._stuck_refusals([row]).items()}
        state, alarms = D.advance_stuck(state, refused, THRESHOLD, at)
        c20 = row["criteria"]["c20"]
        if c20["ok"]:
            said = "c20 ok: it launches"
        elif c20.get("waits_for"):
            said = f"waits for {'; '.join(c20['waits_for'])}"
        else:
            said = f"counted{' (unread: ' + c20['wait_unread'] + ')' if c20.get('wait_unread') else ''}"
        if alarms:
            said += f"  ** RINGS, pass {state[task]['passes']} of its streak **"
        if (sha, said) != last:
            out.append(f"  from {at[11:]} on {sha[:8]}: {said}")
        last = (sha, said)
    return "\n".join(out)


def main():
    root = Path(sys.argv[1])
    jobs = [(root, ep, old) for old in (True, False) for ep in EPISODES]
    with ProcessPoolExecutor(WORKERS) as pool:
        said = list(pool.map(one, jobs))
    print("## Containment: the test of 2026-12-26 (plain ancestry)", *said[:len(EPISODES)], sep="\n")
    print("\n## Containment: SEL-333's test", *said[len(EPISODES):], sep="\n")


if __name__ == "__main__":
    main()
