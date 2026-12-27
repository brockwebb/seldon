"""SEL-333 replay: the changed `release.holds` over every merge seldon's dispatcher recorded since AD-037-R37.

Reads the event store and git; writes nothing but stdout. Run from the checkout whose `seldon/release.py` is tested:
    PYTHONPATH=. python docs/evidence/release_named_by_its_package_commit/replay.py <primary checkout> [<since> [<neighbours>]]
`replay.txt` is the run with 10 neighbours (3 to 4 minutes on a busy machine); the default of 3 is the quick repeat.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from seldon import release as REL
from seldon.commands.dispatch import _MERGED_OUTCOMES
from seldon.core import dispatch as D
from seldon.core.events import read_events

SINCE = "2026-12-13"        # the day SEL-236 merged AD-037-R37
NEIGHBOURS = 3              # releases either side of each merge compared with the separate walk
WORKERS = 6                 # merges read at once; each is a few short read-only git calls
EPISODES = ("SEL-319", "SEL-320", "SEL-325")


def walk_says_held(repo, needed, sha):
    """The task's wording, by a different walk: no commit in <sha>..<needed> touches a package path."""
    r = subprocess.run(["git", "-C", str(repo), "rev-list", "--full-history", "--no-merges", f"{sha}..{needed}", "--",
                        *REL.PACKAGE_PATHS], capture_output=True, text=True, check=True)
    return not r.stdout.strip()


def one_merge(repo, merge, built, promoted, near):
    """Every question asked of one merge; the counts and the wrong answers."""
    ts, src, commit = merge
    out = {"own": 0, "older": 0, "older_asked": 0, "pairs": 0, "held": 0, "wrong": [], "episodes": []}
    named = REL.newest_package_commit(repo, commit)
    if REL.holds(repo, commit, named):
        out["own"] = 1
    else:
        out["wrong"].append(f"own release refused: {src} {commit[:12]} {named[:12]}")
    before = REL.newest_package_commit(repo, f"{named}~1")
    if before:
        out["older_asked"] = 1
        if REL.holds(repo, commit, before):
            out["wrong"].append(f"older release held: {src} {commit[:12]} {before[:12]}")
        else:
            out["older"] = 1
    for sha in [s for t, s in built if t <= ts][-near:] + [s for t, s in built if t > ts][:near]:
        got = REL.holds(repo, commit, sha)
        out["pairs"] += 1
        out["held"] += got
        if got != walk_says_held(repo, commit, sha):
            out["wrong"].append(f"disagrees with the walk: {src} {commit[:12]} on {sha[:12]}: holds={got}")
    for ref in EPISODES:
        if f"_{ref}_" in src:
            t, sha = next((t, s) for t, s in promoted if t > ts)
            out["episodes"].append(
                f"{ref}: merge {commit[:12]} at {ts[:19]}, next promoted {sha[:12]} at {t[:19]}, "
                f"holds={REL.holds(repo, commit, sha)}, plain ancestry={REL.holds(repo, commit, sha, live=True)}")
    return out


def main():
    repo = Path(sys.argv[1])
    since = sys.argv[2] if len(sys.argv) > 2 else SINCE
    near = int(sys.argv[3]) if len(sys.argv) > 3 else NEIGHBOURS
    print(f"seldon.release read from {Path(REL.__file__).resolve()}")
    events = [e for e in read_events(repo) if str(e.get("timestamp") or "") >= since]
    built = [(e["timestamp"], e["payload"]["sha"]) for e in events if e.get("event_type") == "release_built"]
    promoted = [(e["timestamp"], e["payload"]["to"]) for e in events if e.get("event_type") == "release_promoted"]
    merges = []
    for e in events:
        p = e.get("payload") or {}
        commit = (p.get("merge") or {}).get("commit")
        if e.get("event_type") == D.EVENT_FINISHED and p.get("outcome") in _MERGED_OUTCOMES and commit:
            merges.append((e["timestamp"], str(p.get("source_file") or ""), commit))
    with ThreadPoolExecutor(WORKERS) as pool:
        rows = list(pool.map(lambda m: one_merge(repo, m, built, promoted, near), merges))
    own, older, older_asked, pairs, held_pairs = (sum(r[k] for r in rows)
                                                  for k in ("own", "older", "older_asked", "pairs", "held"))
    wrong = [w for r in rows for w in r["wrong"]]
    for r in rows:
        for line in r["episodes"]:
            print(line)
    print(f"merges read since {since}: {len(merges)}; releases built: {len(built)}")
    print(f"the release named at the merge holds it: {own} of {len(merges)}")
    print(f"the release one package commit older is refused: {older} of {older_asked}")
    print(f"merge and release pairs compared with the separate walk: {pairs} ({held_pairs} held); disagreements and "
          f"wrong answers: {len(wrong)}")
    print("\n".join(wrong))
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
