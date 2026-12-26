#!/usr/bin/env python3
"""SEL-314: which step of a pass takes the time, from the `step` rows of a repository's lock journal.

    python docs/evidence/pass_step_times/read_steps.py <lock_journal.jsonl> [--from <ISO time>] [--first N] [--each]

Read-only, standard library only. For a repository the journal is `<repository>/.seldon/lock_journal.jsonl`.

A launching pass is a `pass_lease` hold with a `claim` step and, after it, a `worktree_wait` or a `session`. For each: the
time from the lease to the end of its first claim, by step, and the largest step's share of it. Then the median share
over those passes (all, or the first N), which is the number SEL-314 names: above 50 % its hypothesis holds, and with no
step above 30 % it is refuted. Then, for every hold with step rows, how far their sum is from the recorded `held_s`.
With --each, every hold's steps, largest first.
"""
import argparse
import json
import statistics
from collections import Counter, defaultdict


def by_step(rows: list) -> Counter:
    out: Counter = Counter()
    for r in rows:
        out[r["step"]] += r["seconds"]
    return out


def line(steps: Counter) -> str:
    return ", ".join(f"{k} {v:.1f}" for k, v in steps.most_common() if v >= 0.05)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("journal")
    ap.add_argument("--from", dest="since", default="")
    ap.add_argument("--first", type=int)
    ap.add_argument("--each", action="store_true")
    a = ap.parse_args()
    holds: dict = defaultdict(list)
    with open(a.journal, encoding="utf-8") as fh:
        for text in fh:
            r = json.loads(text)
            holds[r.get("request_id")].append(r)
    shares, gaps, tops = [], [], Counter()
    for rows in holds.values():
        end = next((i for i, r in enumerate(rows) if r["event"] == "released"), None)
        steps = [r for r in rows[:end] if r["event"] == "step"]
        if not steps or rows[0]["at"] < a.since:
            continue
        head = f"{rows[0]['at'][:19]}Z {rows[0]['lock']}"
        if end is not None:
            held = rows[end]["held_s"]
            gaps.append((abs(held - sum(r["seconds"] for r in steps)), held))
            if a.each:
                print(f"{head}: held {held:.1f} s, steps {sum(r['seconds'] for r in steps):.1f} s in {len(steps)} rows: "
                      f"{line(by_step(steps))}")
                late = [r for r in rows[end:] if r["event"] == "step"]
                if late:
                    print(f"    after the release: {line(by_step(late))}")
        names = [r["step"] for r in steps]
        if rows[0]["lock"] == "pass_lease" and "claim" in names:
            at = names.index("claim")
            if {"worktree_wait", "session"} & set(names[at:]) and (a.first is None or len(shares) < a.first):
                got = by_step(steps[:at + 1])
                total = sum(got.values())
                top, seconds = got.most_common(1)[0]
                shares.append(seconds / total)
                tops[top] += 1
                print(f"{head}: lease to claim {total:.1f} s, largest {top} {seconds:.1f} s ({seconds / total:.0%}); "
                      f"{line(got)}")
    if shares:
        print(f"{len(shares)} launching pass(es): the largest step's share of the lease-to-claim time, median "
              f"{statistics.median(shares):.0%}, from {min(shares):.0%} to {max(shares):.0%}; largest in: {dict(tops)}")
    else:
        print("no launching pass with step rows")
    if gaps:
        out = sum(g > max(0.05 * h, 1.0) for g, h in gaps)
        print(f"{len(gaps)} hold(s): steps and held_s differ by {max(g for g, _ in gaps):.3f} s at most; "
              f"{out} outside 5 % or 1 s")


if __name__ == "__main__":
    main()
