"""Shared readers for the SEL-157 after-action scripts. Read only: nothing here writes outside this folder.

Every script in this folder imports this module, reads the four repositories' records where they lie, and prints
to stdout; the saved output sits beside the script as `<script>.out.txt`.

The window is the task's: 2026-12-01T00:00Z to 2026-12-06T07:00Z. Times are UTC throughout (EST = UTC-5).
"""
from __future__ import annotations

import json
import re
import statistics
import subprocess
from datetime import datetime, timezone
from pathlib import Path

GITHUB = Path("/Users/brock/GitHub")
REPOS = ["seldon", "factory", "squiddy", "critical-thinking-ai"]
WINDOW_START = "2026-12-01T00:00:00Z"
WINDOW_END = "2026-12-06T07:00:00Z"
# His stop of all four lines: the stop files' mtime, 2026-12-05 21:42 EST.
OPERATOR_STOP = "2026-12-06T02:42:00Z"


def store_path(repo: str) -> Path:
    """Seldon's store left its working tree at the cut-over (AD-040); the other three still track theirs."""
    root = GITHUB / repo
    moved = root / ".git" / "seldon" / "events.jsonl"
    return moved if moved.exists() else root / "seldon_events.jsonl"


def read_events(repo: str) -> tuple[list[dict], int]:
    """Every parseable event of a repository's store, oldest first, and the count of lines that did not parse."""
    out, bad = [], 0
    with open(store_path(repo)) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                bad += 1
                continue
            # A few of seldon's oldest lines (before 2026-04) carry no timestamp; they sort first and fall
            # outside every window.
            e["timestamp"] = e.get("timestamp") or ""
            out.append(e)
    out.sort(key=lambda e: e.get("timestamp") or "")
    return out, bad


def ts(s: str | None) -> datetime | None:
    if not s:
        return None
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def hours(a: str | None, b: str | None) -> float | None:
    ta, tb = ts(a), ts(b)
    if ta is None or tb is None:
        return None
    return (tb - ta).total_seconds() / 3600.0


def in_window(s: str | None) -> bool:
    return bool(s) and WINDOW_START <= s < WINDOW_END


def code_of(name: str | None, source_file: str | None = None) -> str:
    """A task's code (FAC-294, OODA-329, SEL-157, CTAI-078, SQ-199, REVIEW-014, DIAG-002 ...) or 'filing'/'other'."""
    for text in (source_file or "", name or ""):
        m = re.search(r"\b([A-Z]{2,10}-\d+[A-Z]?\d*)\b", text)
        if m:
            return m.group(1)
    low = f"{name or ''} {source_file or ''}".lower()
    if "filing" in low:
        return "filing"
    if "return" in low:
        return "return"
    return "other"


def kind_of(code: str, name: str = "", source_file: str = "") -> str:
    """Kind of task, from its code and name: check-in, review, diagnosis, return, filing answer, build."""
    low = f"{name} {source_file}".lower()
    if code.startswith("OODA-"):
        return "check-in"
    if code.startswith("REVIEW-"):
        return "review"
    if code.startswith("DIAG-") or "diagnos" in low:
        return "diagnosis"
    if code in ("filing",) or low.startswith("filing from") or "_filing_from_" in low:
        return "filing (not a session)"
    if code == "return" or "_return_" in low or low.startswith("return"):
        return "return"
    if re.search(r"open filings|filings? .*answered|answers? filing", low):
        return "filing answers"
    return "build"


class Repo:
    """One repository's tasks, launches, finishes and gates, read once from its event store."""

    def __init__(self, repo: str):
        self.repo = repo
        self.root = GITHUB / repo
        self.events, self.unparsed = read_events(repo)
        self.tasks: dict[str, dict] = {}
        self.launches: list[dict] = []
        self.finishes: list[dict] = []
        self.by_type: dict[str, list[dict]] = {}
        for e in self.events:
            t, p = e.get("event_type"), e.get("payload") or {}
            self.by_type.setdefault(t, []).append(e)
            if t == "artifact_created" and p.get("artifact_type") == "ResearchTask":
                pr = p.get("properties") or {}
                self.tasks[p["artifact_id"]] = {
                    "id": p["artifact_id"], "name": pr.get("name") or pr.get("description") or "",
                    "description": pr.get("description") or "", "source_file": pr.get("source_file") or "",
                    "created": e["timestamp"], "actor": e.get("actor"), "states": [(e["timestamp"], p.get("to_state"))],
                    "launches": [], "finishes": [],
                }
            elif t == "artifact_updated" and p.get("artifact_id") in self.tasks:
                pr = p.get("properties") or p.get("changes") or {}
                if isinstance(pr, dict) and pr.get("source_file") and not self.tasks[p["artifact_id"]]["source_file"]:
                    self.tasks[p["artifact_id"]]["source_file"] = pr["source_file"]
            elif t == "artifact_state_changed" and p.get("artifact_id") in self.tasks:
                self.tasks[p["artifact_id"]]["states"].append((e["timestamp"], p.get("to_state")))
            elif t == "dispatch_launched" and p.get("task_id") in self.tasks:
                self.tasks[p["task_id"]]["launches"].append(e)
                self.launches.append(e)
            elif t == "dispatch_finished" and p.get("task_id") in self.tasks:
                self.tasks[p["task_id"]]["finishes"].append(e)
                self.finishes.append(e)
        for tk in self.tasks.values():
            tk["code"] = code_of(tk["name"], tk["source_file"])
            tk["kind"] = kind_of(tk["code"], tk["name"], tk["source_file"])

    def task_text(self, tk: dict) -> str | None:
        """The task file's text from the primary checkout, or None when the file is not there."""
        if not tk["source_file"]:
            return None
        p = self.root / tk["source_file"]
        try:
            return p.read_text(errors="replace")
        except OSError:
            return None

    def first_merge(self, tk: dict) -> str | None:
        """When the task's work first reached main: its first finish with outcome merged."""
        for f in tk["finishes"]:
            if (f["payload"].get("outcome") or "") in ("merged", "breaker_tripped_merged", "regated_merged"):
                return f["timestamp"]
        for f in tk["finishes"]:
            if "merged" in (f["payload"].get("outcome") or "") and "not" not in f["payload"].get("outcome"):
                return f["timestamp"]
        return None

    def last_state(self, tk: dict, at: str | None = None) -> str | None:
        st = None
        for when, s in tk["states"]:
            if at is None or when <= at:
                st = s
        return st


def git(repo: str, *args: str) -> str:
    """A read-only git command in a repository's primary checkout."""
    allowed = {"log", "show", "rev-list", "rev-parse", "diff", "ls-tree", "cat-file", "merge-base", "reflog", "for-each-ref"}
    if args[0] not in allowed:
        raise ValueError(f"not a read-only git verb: {args[0]}")
    r = subprocess.run(["git", "-C", str(GITHUB / repo), *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} in {repo}: {r.stderr.strip()[:300]}")
    return r.stdout


def dist(xs: list[float]) -> str:
    """n, median, 80th percentile and max of a list of hours, as one string; says so when the list is empty."""
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return "n=0"
    p80 = xs[min(len(xs) - 1, int(0.8 * len(xs)))]
    return f"n={len(xs)} median={statistics.median(xs):.2f} p80={p80:.2f} max={xs[-1]:.2f} sum={sum(xs):.1f}"


def short(s: str, n: int = 70) -> str:
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= n else s[: n - 1] + "…"
