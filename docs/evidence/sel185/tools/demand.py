"""SEL-185 Part A step 4: how often a pushed lesson would have applied, counted from the record. No model call.

    python docs/evidence/sel185/tools/demand.py --repos-root ~/GitHub --factory ~/GitHub/factory \
        --since 2026-11-24 --until 2026-12-08 --history-since 2026-11-10 --out docs/evidence/sel185/demand.json

Read-only. Reads, for each repository of factory's `portfolio.repositories`:

* the event store's `dispatch_launched` records (the dispatched sessions), and each launch's stream-json log;
* from each log: the files the session edited (Edit, Write, MultiEdit, NotebookEdit), its Bash calls, and its failed
  tool calls (`tool_result` with `is_error`);
* the records that could carry a lesson about a file, each with the time it entered the record:
  RESULT files (`cc_tasks/*RESULT*.md`, time = the commit that added it), the same RESULTs' lesson sections only
  (headings matching LESSON_HEADING), decision records (the register, time = the record's date), and Claude Code's
  auto-memory notes for that repository (`~/.claude/projects/-Users-brock-GitHub-<repo>/memory/*.md`, time = the
  note's `modified:` stamp, which is never earlier than its creation, so the count is conservative);
* factory's `state/failure_classes.json`, for repeats of a failure class already on record.

**What "would have applied" means here (the operationalization, stated so it can be argued with).**

* File moment: a session edited a file whose exact repository-relative path appears in a record that entered the
  record before the launch and is not the task's own. A file named by more than SPECIFIC_MAX records says nothing
  (it is the hub everybody names; RECALL-001's `selection.max_tasks_per_file` = 12 is the same cut); only files
  named by 1..SPECIFIC_MAX records count as `specific`. Exact path only, no basename match. Noise paths (RECALL-001's
  `selection.noise_paths`) are excluded. This is an upper bound on relevance: a mention is not a lesson.
* Failure moment: a failed tool call whose error signature (first line, lower case, paths, digits and hex masked)
  was seen in an earlier session's log of a different task, since `--history-since`. That is a known error re-hit.
* Failure classes: an instance in the window of a class that had an instance from a different task earlier.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import yaml

#: The same cut as RECALL-001's `recall.selection.max_tasks_per_file` in seldon.yaml (a file changed by more tasks
#: says nothing); read from the config at run time, this is only the fallback name for the report.
SPECIFIC_KEY = "recall.selection.max_tasks_per_file"
EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
#: A RESULT section whose heading says it holds a lesson. Chosen by reading the headings RESULTs use; stated so a
#: reader can widen or narrow it.
LESSON_HEADING = re.compile(r"(?i)lesson|trap|wrong|surpris|gotcha|pitfall|friction|dogfood|caveat|correction|"
                            r"mistake|learn|departure")
HEADING = re.compile(r"^#{2,4}\s+(.*)$", re.MULTILINE)
CODE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}_([A-Z][A-Z0-9]*-\d+[A-Z0-9]*)_")


SESSION_ATTRIBUTABLE = re.compile(r"check_unrunnable|stop_gate_unpassed|session_failed|uncommitted_changes|"
                                  r"lane_wrote_outside|return_unfiled|dirty_tree:task_or_design_write|classifier_breaker")
#: The worktree isolation guard's and the session guard's refusals (the CLI's and seldon's tool gate).
GUARD_SIG = re.compile(r"this session is isolated in the worktree|pretooluse:bash hook error: guard:")


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True).stdout


def utc(stamp: str) -> str:
    """Any stamp the sources use, as `YYYY-MM-DDTHH:MM:SS` UTC, so stamps compare as strings. A bare date is read as
    the END of that day, so a record dated the launch's own day never counts as before it (conservative)."""
    from datetime import datetime, timezone

    s = (stamp or "").strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return s + "T23:59:59"
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return "9999-12-31T23:59:59"  # unreadable: never before anything
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def code_of(name: str) -> str | None:
    m = CODE_RE.match(Path(name).name)
    return m.group(1) if m else None


def lesson_text(text: str) -> str:
    """The sections of a RESULT whose heading says it holds a lesson."""
    out, cur = [], None
    for line in text.splitlines():
        m = HEADING.match(line)
        if m:
            cur = bool(LESSON_HEADING.search(m.group(1)))
            continue
        if cur:
            out.append(line)
    return "\n".join(out)


def results_with_time(root: Path) -> list[tuple[str, str, str, str]]:
    """[(path, added_at_iso, whole_text, lesson_text)] for every tracked RESULT."""
    added: dict = {}
    cur = None
    for line in git(root, "log", "--diff-filter=A", "--format=%x1e%cI", "--name-only", "--", "cc_tasks").split("\n"):
        if line.startswith("\x1e"):
            cur = line[1:].strip()
            continue
        line = line.strip()
        if line and "RESULT" in line and line.endswith(".md"):
            added[line] = min(added.get(line, cur), cur)  # earliest add
    out = []
    for path, at in added.items():
        p = root / path
        if not p.is_file():
            continue
        text = p.read_text(errors="replace")
        out.append((path, at, text, lesson_text(text)))
    return out


def decisions_with_time(root: Path, repo: str) -> list[tuple[str, str, str]]:
    from seldon.core import decisions as dr

    cfg = yaml.safe_load((root / "seldon.yaml").read_text()) if (root / "seldon.yaml").is_file() else {}
    block = (cfg or {}).get("decisions") or {}
    reg = dr.Register(repo, root, block.get("register_dir", dr.DEFAULT_REGISTER_DIR))
    if not reg.exists():
        return []
    return [(rec.id, str(rec.get("date") or ""), rec.text()) for rec in dr.fold(reg.events()).values()]


def memory_notes(repo: str) -> list[tuple[str, str, str]]:
    d = Path.home() / ".claude" / "projects" / f"-Users-brock-GitHub-{repo}" / "memory"
    out = []
    if not d.is_dir():
        return out
    for p in sorted(d.glob("*.md")):
        if p.name == "MEMORY.md":
            continue
        text = p.read_text(errors="replace")
        m = re.search(r"modified:\s*(\S+)", text)
        out.append((f"memory:{p.name}", m.group(1) if m else "9999", text))
    return out


def rel_path(fp: str, root: Path) -> str | None:
    """Repository-relative form of a path a session edited, or None when it is outside the repository."""
    r = str(root.resolve())
    m = re.match(re.escape(r) + r"/\.claude/worktrees/[^/]+/(.+)$", fp)
    if m:
        return m.group(1)
    if fp.startswith(r + "/"):
        return fp[len(r) + 1:]
    return None


SIG_SUBS = [
    (re.compile(r"/Users/[^\s'\"]*?/\.claude/worktrees/[^/\s'\"]+"), "<wt>"),
    (re.compile(r"/(private/)?tmp/[^\s'\"]*"), "<tmp>"),
    (re.compile(r"/Users/[^\s'\"]+"), "<path>"),
    (re.compile(r"\b[0-9a-f]{7,}\b"), "<h>"),
    (re.compile(r"\d+"), "#"),
]


#: A Bash failure's first line is `Exit code N`, which says nothing about which error it was; the next line does.
EXIT_LINE = re.compile(r"(?i)^exit code \d+$")


def signature(text: str) -> str:
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    first = next((ln for ln in lines if not EXIT_LINE.match(ln)), lines[0] if lines else "")
    s = first
    for rx, rep in SIG_SUBS:  # paths are masked before lower-casing: the patterns name /Users
        s = rx.sub(rep, s)
    return s.lower()[:160]


def parse_log(path: Path) -> dict:
    edits, bash, calls, fails = [], 0, 0, []
    names = {}
    with open(path, errors="replace") as f:
        for ln in f:
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            msg = r.get("message") if isinstance(r.get("message"), dict) else {}
            content = msg.get("content") if isinstance(msg.get("content"), list) else []
            if r.get("type") == "assistant":
                for b in content:
                    if b.get("type") != "tool_use":
                        continue
                    calls += 1
                    names[b.get("id")] = b.get("name")
                    inp = b.get("input") or {}
                    if b.get("name") in EDIT_TOOLS:
                        fp = inp.get("file_path") or inp.get("notebook_path")
                        if fp:
                            edits.append(fp)
                    elif b.get("name") == "Bash":
                        bash += 1
            elif r.get("type") == "user":
                for b in content:
                    if b.get("type") == "tool_result" and b.get("is_error"):
                        c = b.get("content")
                        if isinstance(c, list):
                            c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict))
                        fails.append((names.get(b.get("tool_use_id"), "?"), signature(str(c))))
    return {"edits": edits, "bash": bash, "calls": calls, "fails": fails}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repos-root", required=True)
    ap.add_argument("--factory", required=True)
    ap.add_argument("--since", required=True)
    ap.add_argument("--until", required=True)
    ap.add_argument("--history-since", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    t0 = time.time()
    from seldon.core.events import read_events

    factory = Path(a.factory).expanduser()
    portfolio = yaml.safe_load((factory / "seldon.yaml").read_text())["portfolio"]["repositories"]
    seldon_cfg = yaml.safe_load((Path(__file__).resolve().parents[4] / "seldon.yaml").read_text())
    sel = seldon_cfg["recall"]["selection"]
    specific_max = int(sel["max_tasks_per_file"])
    noise = tuple(sel["noise_paths"])
    notes: list = []
    sessions: list = []
    history: list = []  # (launched_at, repo, code, signature)
    for repo, relroot in portfolio.items():
        root = (factory / relroot).resolve()
        if not (root / ".git").exists():
            notes.append(f"{repo}: no repository at {root}")
            continue
        try:
            ev = read_events(root)
        except Exception as e:  # a store that cannot be read is named, never dropped silently
            notes.append(f"{repo}: event store unreadable: {type(e).__name__}: {e}")
            continue
        launches = [e for e in ev if e.get("event_type") == "dispatch_launched"
                    and a.history_since <= utc(e.get("timestamp") or "") < a.until]
        if not launches:
            notes.append(f"{repo}: no launch in the history window")
            continue
        records = []  # (source_kind, id, at, text)
        for path, at, whole, lessons in results_with_time(root):
            records.append(("result", path, utc(at), whole))
            if lessons.strip():
                records.append(("result_lessons", path, utc(at), lessons))
        try:
            for rid, at, text in decisions_with_time(root, repo):
                records.append(("decision", rid, utc(at), text))
        except Exception as e:
            notes.append(f"{repo}: decision register unreadable: {type(e).__name__}: {e}")
        for rid, at, text in memory_notes(repo):
            records.append(("memory", rid, utc(at), text))
        for e in launches:
            p = e.get("payload") or {}
            log = p.get("log_path")
            lp = (root / log) if log else None
            if not lp or not lp.is_file():
                notes.append(f"{repo}: launch {p.get('stem')} has no log on disk")
                continue
            parsed = parse_log(lp)
            code = code_of(p.get("source_file") or p.get("stem") or "")
            at = utc(e["timestamp"])
            for tool, sig in parsed["fails"]:
                history.append((at, repo, code or p.get("stem"), tool, sig))
            if not (a.since <= at < a.until):
                continue
            edited = sorted({r for r in (rel_path(fp, root) for fp in parsed["edits"]) if r}
                            - {r for r in (rel_path(fp, root) for fp in parsed["edits"]) if r
                               and any(fnmatch.fnmatchcase(r, g) for g in noise)})
            files = {}
            for f in edited:
                by_kind = defaultdict(list)
                for kind, rid, rat, text in records:
                    if rat >= at or (code and f"_{code}_" in rid):
                        continue
                    if f in text:
                        by_kind[kind].append(rid)
                files[f] = {k: len(v) for k, v in by_kind.items()}
                files[f]["examples"] = {k: v[:3] for k, v in by_kind.items()}
            sessions.append({"repo": repo, "code": code, "stem": p.get("stem"), "launched": at,
                             "calls": parsed["calls"], "bash": parsed["bash"], "fails": parsed["fails"],
                             "edited": files})
    # failure moment: a signature seen in an earlier session of a different task
    history.sort()
    first_seen: dict = {}
    for at, repo, code, tool, sig in history:
        first_seen.setdefault(sig, []).append((at, repo, code))
    for s in sessions:
        rehit = []
        for tool, sig in s["fails"]:
            earlier = [x for x in first_seen.get(sig, []) if x[0] < s["launched"] and x[2] != s["code"]]
            if earlier and sig:
                rehit.append({"tool": tool, "sig": sig, "earlier_sessions": len({x[2] for x in earlier})})
        s["fails_rehit"] = rehit

    # failure classes
    fc = json.loads((factory / "state" / "failure_classes.json").read_text())
    rep = {"window_instances": 0, "repeat_instances": 0, "repeat_tasks": set(), "by_class": Counter()}
    for c in fc["classes"]:
        inst = sorted(c.get("instance_list") or [], key=lambda x: x["at"])
        for i, x in enumerate(inst):
            if not (a.since <= utc(x["at"]) < a.until):
                continue
            rep["window_instances"] += 1
            if any(utc(y["at"]) < utc(x["at"]) and (y["repo"], y["code"]) != (x["repo"], x["code"]) for y in inst[:i]):
                rep["repeat_instances"] += 1
                rep["repeat_tasks"].add((x["repo"], x["code"]))
                rep["by_class"][c["id"]] += 1

    def frac(n, d):
        return round(n / d, 4) if d else None

    n = len(sessions)
    summary = {"window": [a.since, a.until], "history_since": a.history_since, "sessions": n,
               "specific_max": specific_max, "noise_paths": list(noise), "lesson_heading": LESSON_HEADING.pattern,
               "by_repo": Counter(s["repo"] for s in sessions)}
    for kind in ("result", "result_lessons", "decision", "memory"):
        any_s = sum(1 for s in sessions if any(f.get(kind) for f in s["edited"].values()))
        spec_s = sum(1 for s in sessions if any(0 < f.get(kind, 0) <= specific_max for f in s["edited"].values()))
        summary[f"sessions_editing_a_file_named_by_{kind}"] = any_s
        summary[f"sessions_editing_a_specific_file_named_by_{kind}"] = spec_s
    summary["sessions_editing_any_file"] = sum(1 for s in sessions if s["edited"])
    summary["edited_files_total"] = sum(len(s["edited"]) for s in sessions)
    summary["tool_calls_total"] = sum(s["calls"] for s in sessions)
    summary["bash_calls_total"] = sum(s["bash"] for s in sessions)
    summary["failed_calls_total"] = sum(len(s["fails"]) for s in sessions)
    summary["sessions_with_a_failed_call"] = sum(1 for s in sessions if s["fails"])
    summary["failed_calls_rehit"] = sum(len(s["fails_rehit"]) for s in sessions)
    summary["sessions_with_a_rehit"] = sum(1 for s in sessions if s["fails_rehit"])
    top = Counter(r["sig"] for s in sessions for r in s["fails_rehit"])
    summary["top_rehit_signatures"] = top.most_common(15)
    summary["failure_classes"] = {"window_instances": rep["window_instances"],
                                  "repeat_instances": rep["repeat_instances"],
                                  "repeat_tasks": len(rep["repeat_tasks"]),
                                  "repeat_instances_per_100_launches": round(100 * rep["repeat_instances"] / n, 1) if n else None,
                                  "repeat_tasks_per_100_launches": round(100 * len(rep["repeat_tasks"]) / n, 1) if n else None,
                                  "by_class": rep["by_class"].most_common(20),
                                  "generated": fc.get("generated")}
    # The classes a session's own conduct can cause (its checks, its tree, its RESULT, its returns), as against the
    # dispatcher's re-gates and the spend band. Chosen by reading the class names; stated so it can be argued with.
    att = [(cid, k) for cid, k in rep["by_class"].items() if SESSION_ATTRIBUTABLE.search(cid)]
    summary["failure_classes"]["session_attributable_pattern"] = SESSION_ATTRIBUTABLE.pattern
    summary["failure_classes"]["session_attributable_repeat_instances"] = sum(k for _c, k in att)
    summary["failure_classes"]["session_attributable_repeat_instances_per_100_launches"] = (
        round(100 * sum(k for _c, k in att) / n, 1) if n else None)
    guard = [(s["code"], r) for s in sessions for r in s["fails_rehit"] if GUARD_SIG.match(r["sig"])]
    summary["guard_refusals_rehit"] = {"calls": len(guard), "sessions": len({c for c, _r in guard}),
                                       "share_of_failed_calls": frac(len(guard), summary["failed_calls_total"]),
                                       "pattern": GUARD_SIG.pattern}
    summary["shares"] = {k: frac(summary[k], n) for k in list(summary) if k.startswith("sessions_")}
    summary["notes"] = notes
    summary["wall_s"] = round(time.time() - t0, 1)
    Path(a.out).write_text(json.dumps({"summary": summary, "sessions": sessions}, indent=1, default=list))
    print(json.dumps(summary, indent=1, default=list))
    return 0


if __name__ == "__main__":
    sys.exit(main())
