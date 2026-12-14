"""SEL-253 question 3: each repository's `seldon go --brief` size over time, ESTIMATED from its event log.

No brief was ever recorded, so its past size is reconstructed. The listing that grew without bound in every
repository is "Last dispatch per task", one row per task the dispatcher ever finished; its row count on any date is
the number of distinct task ids with a `dispatch_finished` event up to that date, read from the repository's own
event log. Its row size is today's (before.md: that listing's characters / rows). Two estimates bracket the rest:

- high: every other part of the brief held at today's size (before.md total less today's dispatch listing). Other
  listings (chains, provenance) also grew, so this over-states the past and dates the crossing EARLY.
- low: only the role contract, the command reference (21,079 characters, present since PRUNE-002 on 2026-10-21; a
  shorter hand-written list before) and the project CLAUDE.md, plus the dispatch rows. This under-states the past and
  dates the crossing LATE.

The crossing is the first date the estimate exceeds `--ceiling` characters (100,000: 25,000 tokens at four
characters a token, Claude Code's default tool-response limit). Run from the seldon checkout:

    PYTHONPATH=. python docs/evidence/go_brief_bound/history.py --portfolio ../factory/seldon.yaml \
        --before docs/evidence/go_brief_bound/before.md --out docs/evidence/go_brief_bound/history.md
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import date, timedelta
from pathlib import Path

import yaml

from seldon.core.events import read_events

#: The role contract's size, characters, the same in every brief (before.md).
_ROLE = 4_336
#: The generated command reference's size, characters (before.md), in every brief since PRUNE-002.
_COMMANDS = 21_079


def _parse_before(text: str) -> dict:
    """{repo: {"total", "dispatch_chars", "dispatch_rows", "project_context"}} from before.md."""
    out: dict = {}
    for m in re.finditer(r"^\| ([\w-]+) \| ([\d,]+) \| [\d,]+ \| [\d,]+ \| [\d.]+ \|$", text, re.M):
        out[m.group(1)] = {"total": int(m.group(2).replace(",", ""))}
    for block in re.split(r"^### ", text, flags=re.M)[1:]:
        repo = block.split(" ", 1)[0]
        if repo not in out:
            continue
        d = re.search(r"^\| Last dispatch per task \| ([\d,]+) \| ([\d,]+) \|$", block, re.M)
        out[repo]["dispatch_rows"] = int(d.group(1).replace(",", "")) if d else 0
        out[repo]["dispatch_chars"] = int(d.group(2).replace(",", "")) if d else 0
        c = re.search(r"^\| ## Project Context \| ([\d,]+) \|$", block, re.M)
        out[repo]["project_context"] = int(c.group(1).replace(",", "")) if c else 0
    return out


def _finished_by_day(root: Path) -> list[tuple[date, str]]:
    """(day, task_id) of every `dispatch_finished`, oldest first."""
    rows = []
    for ev in read_events(root):
        if ev.get("event_type") == "dispatch_finished":
            tid = (ev.get("payload") or {}).get("task_id")
            ts = str(ev.get("timestamp") or "")[:10]
            if tid and ts:
                rows.append((date.fromisoformat(ts), tid))
    return sorted(rows)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--portfolio", required=True)
    ap.add_argument("--before", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ceiling", type=int, default=100_000)
    args = ap.parse_args(argv)
    portfolio_yaml = Path(args.portfolio).resolve()
    repos = yaml.safe_load(portfolio_yaml.read_text())["portfolio"]["repositories"]
    before = _parse_before(Path(args.before).read_text())
    summary = ["| Repository | First dispatch finish | Tasks finished by 2026-12-14 | Over the ceiling (high estimate) "
               "| Over the ceiling (low estimate) |", "|---|---|---|---|---|"]
    weekly: list[str] = []
    for name, rel in repos.items():
        root = (portfolio_yaml.parent / rel).resolve()
        b = before.get(name)
        if b is None:
            summary.append(f"| {name} | not in before.md | | | |")
            continue
        finishes = _finished_by_day(root)
        row = b["dispatch_chars"] / b["dispatch_rows"] if b.get("dispatch_rows") else 0.0
        other_high = b["total"] - b.get("dispatch_chars", 0)
        other_low = _ROLE + _COMMANDS + b.get("project_context", 0)
        if not finishes:
            summary.append(f"| {name} | none | 0 | {'yes, today' if b['total'] > args.ceiling else 'no'} | "
                           f"{'yes' if other_low > args.ceiling else 'no'} |")
            continue
        seen: set = set()
        by_day: dict[date, int] = {}
        for day, tid in finishes:
            seen.add(tid)
            by_day[day] = len(seen)
        crossed = {"high": None, "low": None}
        day, end, count = finishes[0][0], date(2026, 12, 14), 0
        series = []
        while day <= end:
            count = by_day.get(day, count)
            high, low = other_high + count * row, other_low + count * row
            for k, v in (("high", high), ("low", low)):
                if crossed[k] is None and v > args.ceiling:
                    crossed[k] = day
            if day.weekday() == 0 or day == end:
                series.append(f"| {day} | {count} | {high:,.0f} | {low:,.0f} |")
            day += timedelta(days=1)
        summary.append(f"| {name} | {finishes[0][0]} | {len(seen)} | {crossed['high'] or 'not crossed'} | "
                       f"{crossed['low'] or 'not crossed'} |")
        weekly += ["", f"### {name}", "", f"Dispatch row {row:,.0f} characters; other parts high {other_high:,}, "
                   f"low {other_low:,}.", "", "| Monday | Tasks finished | High estimate | Low estimate |",
                   "|---|---|---|---|", *series]
    body = ["# SEL-253: the brief's size over time, an ESTIMATE from each event log", "",
            f"By `docs/evidence/go_brief_bound/history.py`; method in its docstring. Ceiling {args.ceiling:,} "
            f"characters. Every number below is an estimate, not a measurement.", "", *summary, "",
            "## Weekly estimates", *weekly, ""]
    Path(args.out).write_text("\n".join(body))
    print("\n".join(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
