"""SEL-093 Part A: the write sets dispatched tasks actually had, measured from the record.

For every `dispatch_finished` of outcome merged or merge-blocked in the window, in each configured repository:

- **merged**: the branch's own commits are `old..new` of the fast-forward the merge round made, read from the
  dispatch branch's reflog (`merge <branch>: Fast-forward`, `new` = the finish's `merge.commit`). Their changed
  paths are the task's write set exactly. Where the reflog has no such line the write set falls back to the
  finish's `undeclared_writes` (a lower bound) and the row says so.
- **merge_blocked**: the kept branch's changes from its fork with the launch base, when the branch still exists;
  otherwise only the files the block named.

`merge=union` files (from each repository's `.gitattributes`) are split off: git merges them by union and the
merge round checks them (AD-034-R7), so they never conflict. Every other path is the task's **own** when no other
task in the window wrote it, else **shared**.

From those it reports: the shared paths ranked by how many tasks wrote them; for each pair of attempts in one
repository whose pending windows overlapped (ready to finish), whether the declared headers (`Exclusive`,
`Touches`, as the launch's c10 recorded them) and the measured write sets say they conflict; the merge blocks
against the write sets merged while each blocked attempt ran; the `precedes` edges filed in the window against
their endpoints' measured writes; and how much of each write set three proposals would have covered (the declared
Touches, the task's own-name paths, and the directories earlier tasks of its kind wrote).

Zero tokens and no network. Read-only outside this repository (event stores, reflogs, `git diff --name-only`,
`git merge-base`, `git rev-parse`). Settings: `scripts/sel093_write_sets.toml`. Runs in seconds, so it is not a
Section 15 loop (no model, network or minutes of compute); a rerun with the recorded `end` reproduces the output.

Usage: python scripts/sel093_write_sets.py [--config scripts/sel093_write_sets.toml]
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import subprocess
import sys
import tomllib
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from seldon.core import dispatch as D

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "scripts" / "sel093_write_sets.toml"
AFTER_HEADER_TEXT = "**After:**"


# ------------------------------------------------------------------------------------------------ small helpers

def parse_ts(s: str) -> datetime:
    """An event timestamp (ISO 8601, `Z` or offset) as an aware UTC datetime."""
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def fmt(dt: datetime | None) -> str:
    return dt.strftime("%Y-%m-%dT%H:%MZ") if dt else "-"


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def pct(a: int, b: int) -> str:
    return f"{100 * a / b:.0f}%" if b else "-"


def union_patterns(repo: Path) -> list[str]:
    """`merge=union` patterns from the repository's `.gitattributes` (AD-034-R7: that attribute is the only list)."""
    f = repo / ".gitattributes"
    if not f.exists():
        return []
    out = []
    for line in f.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if "merge=union" in parts[1:]:
            out.append(parts[0])
    return out


def is_union(path: str, patterns: list[str]) -> bool:
    """gitattributes matching: a pattern with a slash is anchored at the root, one without matches a basename."""
    for p in patterns:
        if "/" in p.strip("/"):
            if fnmatch.fnmatch(path, p.lstrip("/")):
                return True
        elif fnmatch.fnmatch(path.rsplit("/", 1)[-1], p):
            return True
    return False


def rollup(path: str, depth: int) -> str:
    parts = path.split("/")
    return "/".join(parts[:depth]) if len(parts) > depth else (parts[0] if len(parts) > 1 else "./" + path)


def label_of(stem: str, cfg: dict) -> tuple[str, str]:
    """`(label, kind)` from a task file stem."""
    m = re.match(cfg["labels"]["label_regex"], stem)
    if m:
        label = m.group("label")
        return label, label.split("-", 1)[0]
    kind = "filing" if cfg["labels"]["filing_marker"] in stem else "other"
    return stem[11:60], kind


def own_tokens(label: str, stem: str) -> list[str]:
    """Spellings of the task's name that its own paths carry (`docs/evidence/sel093/`, `scripts/sel093_...`,
    `cc_tasks/<stem>...`, `logs/fac140/`). The label's trailing revision letters are dropped (`CTAI-033R2` writes
    `docs/evidence/ctai033/`)."""
    base = re.sub(r"(R\d*)$", "", label)
    toks = {stem.lower(), base.lower(), base.lower().replace("-", ""), base.lower().replace("-", "_")}
    return [t for t in toks if len(t) >= 5]


def is_own_name(path: str, toks: list[str]) -> bool:
    low = path.lower()
    return any(t in low for t in toks)


# ------------------------------------------------------------------------------------------------ reading

def read_store(repo: Path, store: str) -> dict:
    """Everything the measurement needs from one event store, in one pass."""
    created, names = {}, {}
    launches, finishes, precedes, removed = {}, [], [], set()
    with open(repo / store, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError as exc:
                # A torn line is reported, never silently skipped (Section 4); the store's own verify owns it.
                print(f"WARN {repo.name}:{store}:{n}: unparsable line skipped ({exc})", file=sys.stderr)
                continue
            t, p = e.get("event_type"), e.get("payload") or {}
            ts = e.get("timestamp")
            if t == "artifact_created" and p.get("artifact_type") == "ResearchTask":
                created[p["artifact_id"]] = parse_ts(ts)
                names[p["artifact_id"]] = (p.get("properties") or {}).get("source_file")
            elif t == "dispatch_launched":
                launches[p.get("child_session_id")] = (parse_ts(ts), p)
            elif t == "dispatch_finished":
                finishes.append((parse_ts(ts), p))
            elif t == "link_created" and str(p.get("rel_type", "")).lower() == "precedes":
                precedes.append((parse_ts(ts), p.get("from_id"), p.get("to_id"),
                                 str((p.get("properties") or {}).get("reason") or "")))
            elif t == "link_removed" and str(p.get("rel_type", "")).lower() == "precedes":
                removed.add((p.get("from_id"), p.get("to_id")))
    return {"created": created, "names": names, "launches": launches, "finishes": finishes,
            "precedes": precedes, "removed": removed}


def writer_class(msg: str, cfg: dict) -> str:
    """Who moved main, from the reflog message: a task's merge round, the dispatcher's own journal and register
    commits, a Desktop commit, a task-file registration, or anything else (a hand commit, a script's commit)."""
    if msg.startswith("merge ") and "Fast-forward" in msg:
        return "task_merge"
    if not msg.startswith("commit"):
        return "other"
    word = msg.partition(": ")[2].split(":", 1)[0].strip().lower()
    for cls, words in cfg["writers"].items():
        if word in words:
            return cls
    return "other"


def read_reflog(repo: Path, rel: str, cfg: dict) -> list[dict]:
    """Every move of the dispatch branch, oldest first: `{old, new, ts, msg, cls, branch}`."""
    f = repo / rel
    out = []
    if not f.exists():
        return out
    for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
        head, _, msg = line.partition("\t")
        parts = head.split()
        if len(parts) < 4:
            continue
        cls = writer_class(msg, cfg)
        branch = msg[len("merge "):].split(":", 1)[0] if cls == "task_merge" else None
        out.append({"old": parts[0], "new": parts[1], "ts": datetime.fromtimestamp(int(parts[-2]), timezone.utc),
                    "msg": msg[:120], "cls": cls, "branch": branch})
    return out


_DIFF_CACHE: dict = {}


def diff_names(repo: Path, a: str, b: str) -> list[str] | None:
    key = (str(repo), a, b)
    if key not in _DIFF_CACHE:
        r = git(repo, "diff", "--name-only", "--no-renames", a, b)
        _DIFF_CACHE[key] = r.stdout.split() if r.returncode == 0 else None
    return _DIFF_CACHE[key]


def measured_writes(repo: Path, fin: dict, ff: dict) -> tuple[list[str], str, str | None]:
    """The finish's write set, how it was read, and the main commit it forked at (None when unknown)."""
    merge = fin.get("merge") or {}
    if fin.get("outcome") == "merged":
        new = merge.get("commit")
        old = ff.get(new) if new else None
        if old:
            names = diff_names(repo, old, new)
            if names is not None:
                return names, "reflog_fast_forward", old
        return list(merge.get("undeclared_writes") or []), "undeclared_writes_only", None
    branch, base = fin.get("branch"), fin.get("base")
    if branch and base and git(repo, "rev-parse", "--verify", "-q", f"refs/heads/{branch}").returncode == 0:
        fork = git(repo, "merge-base", base, f"refs/heads/{branch}").stdout.strip()
        if fork:
            names = diff_names(repo, fork, f"refs/heads/{branch}")
            if names is not None:
                return names, "kept_branch_diff", fork
    return list(merge.get("files") or []), "blocked_files_only", base


def attribute_block(repo: Path, a: dict, entries: list, label_by_branch: dict, stop: str | None = None) -> list:
    """Who wrote each named file on main between the branch's fork and the block (or the move to `stop`): one
    row per (writer, file). A task merge names the task; any other move names its writer class and message."""
    named = set(a["blocked_files"])
    if not named or not a.get("fork"):
        return []
    idx = next((i for i, e in enumerate(entries) if e["new"] == a["fork"]), None)
    if idx is None:
        return [{"writer": "fork not on main's reflog", "cls": "unknown", "file": f} for f in sorted(named)]
    out = []
    for e in entries[idx + 1:]:
        if e["ts"] > a["finish"]:
            break
        hit = named & set(diff_names(repo, e["old"], e["new"]) or [])
        for f in sorted(hit):
            who = label_by_branch.get(e["branch"], e["branch"]) if e["cls"] == "task_merge" else e["msg"][:70]
            out.append({"writer": who, "cls": e["cls"], "file": f})
        if stop and e["new"] == stop:
            break
    return out


def main_writers(repo: Path, entries: list, begin: datetime, end: datetime, unions: list) -> dict:
    """Every move of main in the window by writer class: how many, and the non-union paths each class wrote."""
    by_cls = defaultdict(lambda: {"moves": 0, "paths": Counter()})
    for e in entries:
        if not (begin <= e["ts"] <= end):
            continue
        names = diff_names(repo, e["old"], e["new"]) or []
        row = by_cls[e["cls"]]
        row["moves"] += 1
        row["paths"].update(n for n in names if not is_union(n, unions))
    return by_cls


# ------------------------------------------------------------------------------------------------ measuring

def collect(cfg: dict, begin: datetime, end: datetime) -> dict:
    root = Path(cfg["repos"]["root"]).expanduser()
    counted = set(cfg["outcomes"]["counted"])
    attempts, edges, sources, mains = [], [], Counter(), {}
    for name in cfg["repos"]["names"]:
        repo = root / name
        if not (repo / cfg["repos"]["store"]).exists():
            raise SystemExit(f"FATAL: {repo / cfg['repos']['store']} does not exist (repos.root/names in the config)")
        st = read_store(repo, cfg["repos"]["store"])
        entries = read_reflog(repo, cfg["repos"]["reflog"], cfg)
        if not entries:
            raise SystemExit(f"FATAL: {repo / cfg['repos']['reflog']} is missing or empty; the write sets of merged "
                             "finishes are read from it")
        ff = {e["new"]: e["old"] for e in entries if e["cls"] == "task_merge"}
        unions = union_patterns(repo)
        by_task = defaultdict(list)
        for ts, p in st["finishes"]:
            by_task[p.get("task_id")].append(ts)
        label_by_branch = {}
        for ts, p in sorted(st["finishes"], key=lambda x: x[0]):
            stem = Path(p.get("source_file") or "").stem
            label, kind = label_of(stem, cfg)
            if p.get("branch"):
                label_by_branch[p["branch"]] = label
            if not (begin <= ts <= end) or p.get("outcome") not in counted:
                continue
            launch = st["launches"].get(p.get("child_session_id"))
            launch_ts, lp = launch if launch else (None, {})
            prev = [t for t in by_task[p.get("task_id")] if launch_ts and t < launch_ts]
            ready = max(prev) if prev else st["created"].get(p.get("task_id")) or launch_ts
            c10 = ((lp.get("criteria") or {}).get("c10")) or {}
            writes, source, fork = measured_writes(repo, p, ff)
            sources[(name, source)] += 1
            merge = p.get("merge") or {}
            tip = merge.get("commit") if source == "reflog_fast_forward" else (
                git(repo, "rev-parse", f"refs/heads/{p.get('branch')}").stdout.strip()
                if source == "kept_branch_diff" else None)
            attempts.append({
                "repo": name, "task_id": p.get("task_id"), "label": label, "kind": kind, "stem": stem,
                "branch": p.get("branch"), "fork": fork, "tip": tip, "repo_dir": str(repo),
                "ready": ready, "launch": launch_ts, "finish": ts, "outcome": p.get("outcome"),
                "reason": merge.get("reason"), "blocked_files": list(merge.get("files") or []),
                "declared": bool(c10.get("declared")), "exclusive": bool(c10.get("exclusive", True)),
                "touches_paths": list(c10.get("paths") or []), "touches_resources": list(c10.get("resources") or []),
                "undeclared": list(merge.get("undeclared_writes") or []),
                "writes": sorted(w for w in writes if not is_union(w, unions)),
                "union_writes": sorted(w for w in writes if is_union(w, unions)),
                "source": source, "own_tokens": own_tokens(label, stem), "base": p.get("base"),
                "mentioned": mentioned_globs(repo, stem),
            })
        for a in attempts:
            if a["repo"] != name:
                continue
            if a["outcome"] == "merge_blocked":
                a["block_writers"] = attribute_block(repo, a, entries, label_by_branch)
            elif a["source"] == "reflog_fast_forward" and a["base"] and a["fork"] != a["base"]:
                # Main moved between the launch and the fast-forward, and the branch was rebased over it cleanly
                # (it merged): the paths of its own that main changed meanwhile, and who changed them.
                moved = set(diff_names(repo, a["base"], a["fork"]) or []) & set(a["writes"])
                a["rebased_over"] = attribute_block(repo, {**a, "blocked_files": sorted(moved), "fork": a["base"]},
                                                    entries, label_by_branch, stop=a["fork"])
        mains[name] = main_writers(repo, entries, begin, end, unions)
        live = [(ts, f, t, r) for ts, f, t, r in st["precedes"] if begin <= ts <= end]
        for ts, f, t, r in live:
            edges.append({"repo": name, "ts": ts, "from": f, "to": t, "reason": r,
                          "removed": (f, t) in st["removed"]})
    return {"attempts": attempts, "edges": edges, "sources": sources, "mains": mains}


def classify_paths(attempts: list) -> dict:
    """Per repository: path -> the task ids that wrote it in the window."""
    writers = defaultdict(lambda: defaultdict(set))
    for a in attempts:
        for w in a["writes"]:
            writers[a["repo"]][w].add(a["task_id"])
    return writers


def task_writes(attempts: list) -> dict:
    out = defaultdict(set)
    for a in attempts:
        out[(a["repo"], a["task_id"])] |= set(a["writes"])
    return out


def declared_conflict(a: dict, b: dict) -> bool:
    """The planner's rule as the launches recorded it (AD-034-R2): an exclusive task conflicts with everything;
    two non-exclusive tasks conflict when their Touches may overlap. No repository declares `dispatch.resources`,
    so resource names compare by name only."""
    if a["exclusive"] or b["exclusive"]:
        return True
    if set(a["touches_resources"]) & set(b["touches_resources"]):
        return True
    return any(D.globs_may_overlap(x, y) for x in a["touches_paths"] for y in b["touches_paths"])


#: The proposals SEL-093 Part B asks about, each a set of path globs and literal paths a task could carry before it
#: runs. `touches`: its declared `Touches` alone (DN-012's option D, which ignores `Exclusive`). `kind_dirs`: plus the
#: directories earlier tasks of its kind wrote. `kind_files`: plus the files earlier tasks of its kind wrote. Own-name
#: paths are never part of a conflict proposal: they carry the task's own name, so no other task proposes them.
VARIANTS = ("touches", "mentioned", "kind_dirs", "kind_files", "hot_mentioned", "hot_kind")

#: Path-like tokens in a task file: backticked spans, and bare tokens with a slash.
_BACKTICK_RE = re.compile(r"`([^`\s]{2,200})`")
_BARE_PATH_RE = re.compile(r"(?<![\w/~.:-])((?:[A-Za-z0-9_.*-]+/)+[A-Za-z0-9_.*-]*)")
_LINE_SUFFIX_RE = re.compile(r":\d+(?:-\d+)?$")


def mentioned_globs(repo: Path, stem: str) -> list[str]:
    """Paths the task file and its addenda name, as globs: what a registration could propose from the text alone.
    A token with a slash is a path or a directory (a trailing `/`, or an existing directory, means everything under
    it); a bare file name with an extension matches that name in any directory. URLs, other repositories' absolute
    paths and tokens with no slash and no extension are dropped."""
    files = [repo / "cc_tasks" / f"{stem}.md", *sorted((repo / "cc_tasks").glob(f"{stem}_ADDENDUM*.md"))]
    text = "\n".join(f.read_text(encoding="utf-8", errors="replace") for f in files if f.exists())
    toks = set(_BACKTICK_RE.findall(text)) | set(_BARE_PATH_RE.findall(text))
    prefix = str(repo) + "/"
    out = set()
    for t in toks:
        t = _LINE_SUFFIX_RE.sub("", t.strip().strip(".,;:()[]'\""))
        if t.startswith(prefix):
            t = t[len(prefix):]
        if not t or "://" in t or t.startswith(("/", "~", "$", "-", "..")) or " " in t:
            continue
        if "/" not in t:
            if "." in t[1:] and not t.endswith("."):
                out.add("*/" + t)
                out.add(t)
            continue
        if t.endswith("/") or "*" in t:
            out.add(t)
        elif (repo / t).is_dir():
            out.add(t + "/")
        else:
            out.add(t)
    return sorted(out)


def proposals(attempts: list, depth: int, hot_min: int) -> None:
    """For each attempt, from earlier finished attempts in its repository (finished before it launched): what
    those of its kind wrote, as directories and as files (own-name paths excluded), and the repository's hot files,
    those `hot_min` or more distinct earlier tasks wrote (the candidates for named shared resources)."""
    by_repo = defaultdict(list)
    for a in attempts:
        by_repo[a["repo"]].append(a)
    for rows in by_repo.values():
        rows.sort(key=lambda a: a["launch"] or a["finish"])
        for a in rows:
            files, hot_kind, count = set(), set(), defaultdict(set)
            for b in rows:
                if b is a or b["task_id"] == a["task_id"] or not (a["launch"] and b["finish"] < a["launch"]):
                    continue
                for w in b["writes"]:
                    count[w].add(b["task_id"])
                if b["kind"] == a["kind"]:
                    files |= {w for w in b["writes"] if not is_own_name(w, b["own_tokens"])}
            hot = {w for w, ts in count.items() if len(ts) >= hot_min}
            a["kind_files"] = sorted(files)
            # A rollup is a directory (`seldon/core`, `scripts`) or a root file (`./README.md`, matched literally).
            a["kind_dirs"] = sorted({d[2:] if d.startswith("./") else d + "/" for d in (rollup(f, depth) for f in files)})
            named = list(a["touches_paths"]) + a["mentioned"]
            a["hot_mentioned"] = {h for h in hot if covered(h, named)}
            a["hot_kind"] = hot & files
        for a in rows:
            a["proposal"] = {
                "hot_mentioned": ([], a["hot_mentioned"]),
                "hot_kind": ([], a["hot_kind"]),
                "touches": (list(a["touches_paths"]), set()),
                "mentioned": (list(a["touches_paths"]) + a["mentioned"], set()),
                "kind_dirs": (list(a["touches_paths"]) + a["kind_dirs"], set()),
                "kind_files": (list(a["touches_paths"]), set(a["kind_files"])),
            }


def covered(path: str, globs: list[str]) -> bool:
    return any(D.globs_may_overlap(g, path) for g in globs)


def is_own(a: dict, w: str) -> bool:
    return is_own_name(w, a["own_tokens"]) or w.startswith("cc_tasks/" + a["stem"])


def coverage(a: dict, shared: set) -> dict:
    """How much of the measured (non-union) write set, and of its shared part, each proposal covers (own-name
    paths counted as covered in every variant but `touches`)."""
    ws = a["writes"]
    out = {"n": len(ws), "n_shared": sum(1 for w in ws if w in shared)}
    for v in VARIANTS:
        globs, lits = a["proposal"][v]
        hit = [w for w in ws if w in lits or covered(w, globs) or (v != "touches" and is_own(a, w))]
        out[v] = len(hit)
        out[v + "_shared"] = sum(1 for w in hit if w in shared)
    out["touches_own"] = sum(1 for w in ws if is_own(a, w) or covered(w, a["touches_paths"]))
    return out


def proposal_conflict(pa: tuple, pb: tuple) -> bool:
    ga, la = pa
    gb, lb = pb
    if la & lb:
        return True
    if any(D.globs_may_overlap(x, y) for x in ga for y in gb):
        return True
    return any(covered(x, gb) for x in la) or any(covered(y, ga) for y in lb)


def overlapping_windows(a: dict, b: dict, start_key: str) -> bool:
    sa, sb = a[start_key], b[start_key]
    if not (sa and sb):
        return False
    return sa < b["finish"] and sb < a["finish"]


def pairs(attempts: list, edge_set: set) -> list:
    """Attempt pairs in one repository that were pending together (ready..finish overlap), with what the
    declarations, the measured writes and each proposal say about them."""
    by_repo = defaultdict(list)
    for a in attempts:
        by_repo[a["repo"]].append(a)
    rows = []
    for repo, xs in by_repo.items():
        for i in range(len(xs)):
            for j in range(i + 1, len(xs)):
                a, b = xs[i], xs[j]
                if a["task_id"] == b["task_id"] or not overlapping_windows(a, b, "ready"):
                    continue
                shared = sorted(set(a["writes"]) & set(b["writes"]))
                hv = hunk_verdicts(a, b, shared) if shared else {}
                rows.append({
                    "_hv": hv,
                    "textual":("conflict" if "conflict" in hv.values() else "unknown" if "unknown" in hv.values()
                                else "clean") if hv else None,
                    "conflict_files": sorted(f for f, v in hv.items() if v == "conflict"),
                    "file_verdicts": Counter(hv.values()),
                    "repo": repo, "a": a["label"], "b": b["label"], "_a": a, "_b": b,
                    "ran_together": overlapping_windows(a, b, "launch"),
                    "ordered": (a["task_id"], b["task_id"]) in edge_set or (b["task_id"], a["task_id"]) in edge_set,
                    "declared_conflict": declared_conflict(a, b),
                    "measured_overlap": bool(shared), "shared_paths": shared[:20], "n_shared": len(shared),
                    "proposal_conflict": {v: proposal_conflict(a["proposal"][v], b["proposal"][v]) for v in VARIANTS},
                    "measured_complete": a["source"] in ("reflog_fast_forward", "kept_branch_diff")
                    and b["source"] in ("reflog_fast_forward", "kept_branch_diff"),
                })
    return rows


def blocks_against_overlap(attempts: list) -> list:
    """Each merge block: the files it named, who wrote them on main between the branch's fork and the block, and
    which tasks merged while it ran wrote any file the branch wrote."""
    out = []
    for a in attempts:
        if a["outcome"] != "merge_blocked":
            continue
        merged_meanwhile = [b for b in attempts if b["repo"] == a["repo"] and b["outcome"] == "merged"
                            and b["task_id"] != a["task_id"] and a["launch"] and a["launch"] < b["finish"] <= a["finish"]]
        wrote_overlap = sorted({b["label"] for b in merged_meanwhile if set(a["writes"]) & set(b["writes"])})
        out.append({"repo": a["repo"], "label": a["label"], "reason": a["reason"], "n_files": len(a["blocked_files"]),
                    "files": sorted(a["blocked_files"])[:8], "writers": a.get("block_writers") or [],
                    "merged_meanwhile_with_overlapping_writes": wrote_overlap,
                    "declared_exclusive": a["exclusive"]})
    return out


# ------------------------------------------------------------------------------------------------ hunks

_HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", re.M)
_BLOB_CACHE: dict = {}
_INF = float("inf")


def blobs(repo: Path, commit: str, files: list[str]) -> dict:
    """`{path: blob sha}` at a commit for the paths that exist there (one `git ls-tree` per commit and path set)."""
    key = (str(repo), commit, tuple(files))
    if key not in _BLOB_CACHE:
        r = git(repo, "ls-tree", commit, "--", *files)
        out = {}
        for line in r.stdout.splitlines():
            meta, _, path = line.partition("\t")
            parts = meta.split()
            if len(parts) == 3 and parts[1] == "blob":
                out[path] = parts[2]
        _BLOB_CACHE[key] = out
    return _BLOB_CACHE[key]


def ranges(repo: Path, x: str | None, y: str | None) -> tuple[list, list]:
    """The changed line ranges of blob x -> blob y, on the old side and on the new side, as closed intervals; an
    insertion on the old side (or a deletion on the new) is a half-line point between two lines."""
    if x is None and y is None:
        return [], []
    if x is None:
        return [(0.5, 0.5)], [(1, _INF)]
    if y is None:
        return [(1, _INF)], [(0.5, 0.5)]
    r = git(repo, "diff", "-U0", "--no-color", x, y)
    old, new = [], []
    for m in _HUNK_RE.finditer(r.stdout):
        a, b = int(m.group(1)), int(m.group(2) or 1)
        c, d = int(m.group(3)), int(m.group(4) or 1)
        old.append((a + 0.5, a + 0.5) if b == 0 else (a, a + b - 1))
        new.append((c + 0.5, c + 0.5) if d == 0 else (c, c + d - 1))
    return old, new


def touching(ra: list, rb: list) -> bool:
    """git's three-way merge conflicts where two sides' changes overlap or abut; changes with an unchanged line
    between them merge. Conservative at the edges (a one-line gap between two insertion points counts as touching)."""
    return any(x0 <= y1 + 1 and y0 <= x1 + 1 for x0, x1 in ra for y0, y1 in rb)


def hunk_verdicts(a: dict, b: dict, files: list[str]) -> dict:
    """For each common path of two attempts, whether their changes would have merged textually had they run side by
    side: `clean`, `conflict`, or `unknown` when no shared coordinate system exists (a third writer changed the file
    between them). Read-only: `git ls-tree` and `git diff -U0` on blobs."""
    if not (a.get("fork") and a.get("tip") and b.get("fork") and b.get("tip")):
        return {f: "unknown" for f in files}
    repo = Path(a["repo_dir"])
    a0, a1 = blobs(repo, a["fork"], files), blobs(repo, a["tip"], files)
    b0, b1 = blobs(repo, b["fork"], files), blobs(repo, b["tip"], files)
    out = {}
    for f in files:
        xa0, xa1, xb0, xb1 = a0.get(f), a1.get(f), b0.get(f), b1.get(f)
        if xa0 == xb0 and xa1 == xb1:
            out[f] = "clean"            # the same change on both sides merges as one
        elif xa0 == xb0:                # side by side from one before-image
            out[f] = "conflict" if touching(ranges(repo, xa0, xa1)[0], ranges(repo, xb0, xb1)[0]) else "clean"
        elif xa1 == xb0 and xa1 is not None:   # A landed, B started from A's after-image
            out[f] = "conflict" if touching(ranges(repo, xa0, xa1)[1], ranges(repo, xb0, xb1)[0]) else "clean"
        elif xb1 == xa0 and xb1 is not None:
            out[f] = "conflict" if touching(ranges(repo, xb0, xb1)[1], ranges(repo, xa0, xa1)[0]) else "clean"
        else:
            out[f] = "unknown"
    return out


# ------------------------------------------------------------------------------------------------ rules

#: `(repository, path)` of the JSON-lines files main's history in the window only appended to (set by `build` from
#: `ledger_stats`): the class AD-034-R7 merges by union once `.gitattributes` names it.
_APPEND_ONLY: set = set()


def ledger_stats(cfg: dict, prs: list, begin: datetime, end: datetime) -> dict:
    """For every `.jsonl` file a pair conflicted on: commits, lines added and lines deleted on the dispatch branch
    in the window (`git log --numstat`, read only)."""
    root = Path(cfg["repos"]["root"]).expanduser()
    out = {}
    for p in prs:
        for f, v in p["_hv"].items():
            if v != "conflict" or not f.endswith(".jsonl") or (p["repo"], f) in out:
                continue
            log = git(root / p["repo"], "log", "--numstat", "--format=%H", f"--since={begin.isoformat()}",
                      f"--until={end.isoformat()}", cfg["repos"]["branch"], "--", f).stdout
            s = {"commits": 0, "added": 0, "deleted": 0}
            for line in log.splitlines():
                parts = line.split("\t")
                if len(parts) == 3 and parts[0].isdigit():
                    s["commits"] += 1
                    s["added"] += int(parts[0])
                    s["deleted"] += int(parts[1])
            out[(p["repo"], f)] = s
    return out


def is_ledger(repo: str, path: str) -> bool:
    return (repo, path) in _APPEND_ONLY


def textual_after_union(p: dict) -> str | None:
    """The pair's textual verdict once every append-only `.jsonl` file merges by union: its conflicts drop out."""
    hv = {f: v for f, v in p["_hv"].items() if not is_ledger(p["repo"], f)}
    if not hv:
        return None if not p["_hv"] else "clean"
    vals = set(hv.values())
    return "conflict" if "conflict" in vals else "unknown" if "unknown" in vals else "clean"


def resources_from(pairs_: list, res_min: int) -> dict:
    """Per repository, the non-ledger files at least `res_min` conflicting pairs conflicted on."""
    n = Counter((p["repo"], f) for p in pairs_ for f, v in p["_hv"].items()
                if v == "conflict" and not is_ledger(p["repo"], f))
    out = defaultdict(set)
    for (r, f), k in n.items():
        if k >= res_min:
            out[r].add(f)
    return out


def predicted(a: dict, res: dict) -> set:
    """The named resources a task is predicted to write before it runs: those earlier tasks of its kind wrote, or
    its task file (or Touches) names."""
    named = list(a["touches_paths"]) + a["mentioned"]
    kind = set(a["kind_files"])
    return {r for r in res.get(a["repo"], set()) if r in kind or covered(r, named)}


def resource_rules(cfg: dict, atts: list, prs: list, begin: datetime, end: datetime) -> dict:
    """Each launch rule judged by what it would let run together that conflicts, once `.jsonl` ledgers merge by
    union: over the whole window, and on a holdout (resources named from the first half, judged on pairs both of
    whose attempts launched in the second)."""
    res_min = cfg["report"]["resource_min_pairs"]
    mid = begin + (end - begin) / 2
    un = [p for p in prs if not p["ordered"] and p["measured_complete"]]
    first = [p for p in un if max(p["_a"]["finish"], p["_b"]["finish"]) < mid]
    second = [p for p in un if p["_a"]["launch"] and p["_b"]["launch"] and min(p["_a"]["launch"], p["_b"]["launch"]) >= mid]
    r_all, r_first = resources_from(un, res_min), resources_from(first, res_min)

    def rule_set(res):
        cache = {}

        def held(p):
            for k in ("_a", "_b"):
                if id(p[k]) not in cache:
                    cache[id(p[k])] = predicted(p[k], res)
            return bool(cache[id(p["_a"])] & cache[id(p["_b"])])
        return held

    rules = {
        "planner as declared (Exclusive, Touches)": lambda p: p["declared_conflict"],
        "touches only": lambda p: p["proposal_conflict"]["touches"],
        "kind_files": lambda p: p["proposal_conflict"]["kind_files"],
        "hot_kind": lambda p: p["proposal_conflict"]["hot_kind"],
        "none (every pair runs; the merge round decides)": lambda p: False,
    }

    def judge(xs, rule):
        held = [p for p in xs if rule(p)]
        run = [p for p in xs if not rule(p)]
        return {"pairs": len(xs), "held": len(held), "held_disjoint": sum(not p["measured_overlap"] for p in held),
                "run_conflict": sum(textual_after_union(p) == "conflict" for p in run),
                "run_unknown": sum(textual_after_union(p) == "unknown" for p in run)}

    whole = {k: judge(un, r) for k, r in rules.items()}
    whole["named resources (in-sample), predicted by kind or text"] = judge(un, rule_set(r_all))
    hold = {k: judge(second, r) for k, r in rules.items()}
    hold["named resources (from the first half), predicted by kind or text"] = judge(second, rule_set(r_first))
    raw_conf = sum(p["textual"] == "conflict" for p in un)
    after_conf = sum(textual_after_union(p) == "conflict" for p in un)
    return {"mid": mid, "whole": whole, "holdout": hold, "r_all": {r: sorted(v) for r, v in r_all.items()},
            "r_first": {r: sorted(v) for r, v in r_first.items()}, "raw_conflicts": raw_conf,
            "after_union_conflicts": after_conf, "res_min": res_min, "n_first": len(first), "n_second": len(second)}


# ------------------------------------------------------------------------------------------------ reporting

def build(cfg: dict, begin: datetime, end: datetime) -> dict:
    data = collect(cfg, begin, end)
    atts = data["attempts"]
    depth = cfg["report"]["rollup_depth"]
    writers = classify_paths(atts)
    tw = task_writes(atts)
    proposals(atts, depth, cfg["report"]["hot_min_tasks"])
    for a in atts:
        shared = {w for w in a["writes"] if len(writers[a["repo"]][w]) > 1}
        a["n_own"], a["n_shared"] = len(a["writes"]) - len(shared), len(shared)
        a["coverage"] = coverage(a, shared)
    edge_set = {(e["from"], e["to"]) for e in data["edges"] if not e["removed"]}
    prs = pairs(atts, edge_set)
    lstats = ledger_stats(cfg, prs, begin, end)
    _APPEND_ONLY.clear()
    _APPEND_ONLY.update(k for k, s in lstats.items() if s["deleted"] == 0)
    rules = resource_rules(cfg, atts, prs, begin, end)
    blocks = blocks_against_overlap(atts)
    # Edges against measured writes.
    label_by = {(a["repo"], a["task_id"]): a["label"] for a in atts}
    edge_rows = []
    for e in data["edges"]:
        fa, ta = (e["repo"], e["from"]), (e["repo"], e["to"])
        measured = fa in tw and ta in tw
        edge_rows.append({"repo": e["repo"], "from": label_by.get(fa, e["from"][:8]), "to": label_by.get(ta, e["to"][:8]),
                          "after_header_only": AFTER_HEADER_TEXT in e["reason"] and len(e["reason"]) < 120,
                          "measured": measured,
                          "same_paths": sorted(tw[fa] & tw[ta])[:10] if measured else None,
                          "removed": e["removed"]})
    return {"data": data, "attempts": atts, "writers": writers, "pairs": prs, "blocks": blocks, "edges": edge_rows,
            "rules": rules, "ledger_stats": lstats}


def render(cfg: dict, res: dict, begin: datetime, end: datetime, argv: list[str]) -> str:
    atts, writers, prs, blocks, edges = res["attempts"], res["writers"], res["pairs"], res["blocks"], res["edges"]
    repos = cfg["repos"]["names"]
    depth = cfg["report"]["rollup_depth"]
    L = []
    w = L.append
    w("# SEL-093 Part A: the write sets dispatched tasks actually had, measured")
    w("")
    w(f"Written by `scripts/sel093_write_sets.py` (settings `scripts/sel093_write_sets.toml`), zero tokens, from each "
      f"repository's `{cfg['repos']['store']}`, its dispatch branch's reflog and read-only `git diff --name-only`. "
      f"Window {fmt(begin)} to {fmt(end)} ({cfg['window']['days']} days; rerun with `[window] end = "
      f"\"{end.isoformat()}\"` to reproduce). Command: `{' '.join(argv)}`. The full rows are in "
      f"`{Path(cfg['report']['json']).name}` beside this file.")
    w("")
    w("**How a write set is read.** A merged finish: the paths changed by `old..new` of the fast-forward its merge "
      "round made (the reflog line `merge <branch>: Fast-forward` whose `new` is the finish's `merge.commit`), which "
      "is exactly the branch's own commits. A merge-blocked finish: the kept branch's diff from its fork with the "
      "launch base, while the branch exists; else only the files the block named. `merge=union` files (each "
      "repository's `.gitattributes`) are counted apart: git merges them by union and AD-034-R7 checks them, so they "
      "never conflict. A path is a task's **own** when no other task in the window wrote it, else **shared**.")
    w("")
    # 1. coverage of the measurement
    w("## 1. What was measured")
    w("")
    w("| repository | finishes | merged | merge_blocked | tasks | read from reflog | from kept branch | lower bound only | paths written (non-union) | own | shared | union-file writes |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|")
    tot = Counter()
    for r in repos:
        xs = [a for a in atts if a["repo"] == r]
        src = Counter(a["source"] for a in xs)
        paths = set().union(*[set(a["writes"]) for a in xs]) if xs else set()
        own = sum(1 for p in paths if len(writers[r][p]) == 1)
        row = {"f": len(xs), "m": sum(a["outcome"] == "merged" for a in xs),
               "b": sum(a["outcome"] == "merge_blocked" for a in xs), "t": len({a["task_id"] for a in xs}),
               "rf": src["reflog_fast_forward"], "kb": src["kept_branch_diff"],
               "lb": src["undeclared_writes_only"] + src["blocked_files_only"], "p": len(paths), "o": own,
               "s": len(paths) - own, "u": sum(len(a["union_writes"]) for a in xs)}
        tot.update(row)
        w(f"| {r} | {row['f']} | {row['m']} | {row['b']} | {row['t']} | {row['rf']} | {row['kb']} | {row['lb']} | "
          f"{row['p']} | {row['o']} | {row['s']} | {row['u']} |")
    w(f"| all | {tot['f']} | {tot['m']} | {tot['b']} | {tot['t']} | {tot['rf']} | {tot['kb']} | {tot['lb']} | "
      f"{tot['p']} | {tot['o']} | {tot['s']} | {tot['u']} |")
    w("")
    # declared vs measured
    ne = [a for a in atts if not a["exclusive"]]
    ne_miss = [a for a in ne if a["undeclared"]]
    w(f"Declared: {sum(a['exclusive'] for a in atts)} of {len(atts)} finishes launched `Exclusive: yes` "
      f"(or with no header, which means yes). Of the {len(ne)} that declared `Exclusive: no`, {len(ne_miss)} "
      f"({pct(len(ne_miss), len(ne))}) wrote outside their `Touches` (`undeclared_writes` non-empty).")
    w("")
    # 2. shared paths ranked
    w("## 2. Shared paths, ranked by how many tasks wrote them")
    w("")
    w(f"Directories at depth {depth}: a task counts once per directory if it wrote any shared path under it.")
    w("")
    w("| repository | directory | tasks writing a shared path under it | of them merged | shared paths under it |")
    w("|---|---|---|---|---|")
    drows = []
    for r in repos:
        d_tasks, d_paths = defaultdict(set), defaultdict(set)
        merged_tasks = {a["task_id"] for a in atts if a["repo"] == r and a["outcome"] == "merged"}
        for p, ts in writers[r].items():
            if len(ts) > 1:
                d = rollup(p, depth)
                d_tasks[d] |= ts
                d_paths[d].add(p)
        for d, ts in d_tasks.items():
            drows.append((len(ts), r, d, len(ts & merged_tasks), len(d_paths[d])))
    for n, r, d, m, np in sorted(drows, reverse=True)[: cfg["report"]["top_dirs"]]:
        w(f"| {r} | `{d}` | {n} | {m} | {np} |")
    w("")
    w("Single files:")
    w("")
    w("| repository | path | tasks that wrote it |")
    w("|---|---|---|")
    frows = sorted(((len(ts), r, p) for r in repos for p, ts in writers[r].items() if len(ts) > 1), reverse=True)
    for n, r, p in frows[: cfg["report"]["top_files"]]:
        w(f"| {r} | `{p}` | {n} |")
    w("")
    # 3. pairs
    w("## 3. Pairs pending together: what the declarations say and what the writes say")
    w("")
    w("A pair is two attempts of different tasks in one repository whose pending windows (ready to finish; ready is "
      "the task's creation or its previous attempt's finish) overlapped, so a scheduler with a free slot could have "
      "run them together. **Declared conflict** is the planner's rule over the launch's recorded c10 (either side "
      "exclusive, or `Touches` that may overlap; AD-034-R2). **Measured overlap** is a non-union path both wrote. "
      "Pairs joined by a `precedes` edge are counted apart.")
    w("")
    w("| repository | pairs | ordered by an edge | unordered | declared conflict | measured overlap | declared conflict, writes disjoint | declared free, writes overlap | ran together | ran together and overlapped |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    T = Counter()
    for r in repos + ["all"]:
        xs = [p for p in prs if r == "all" or p["repo"] == r]
        un = [p for p in xs if not p["ordered"]]
        row = {"n": len(xs), "o": len(xs) - len(un), "u": len(un),
               "dc": sum(p["declared_conflict"] for p in un), "mo": sum(p["measured_overlap"] for p in un),
               "fp": sum(p["declared_conflict"] and not p["measured_overlap"] for p in un),
               "fn": sum(p["measured_overlap"] and not p["declared_conflict"] for p in un),
               "rt": sum(p["ran_together"] for p in un),
               "rto": sum(p["ran_together"] and p["measured_overlap"] for p in un)}
        w(f"| {r} | {row['n']} | {row['o']} | {row['u']} | {row['dc']} ({pct(row['dc'], row['u'])}) | "
          f"{row['mo']} ({pct(row['mo'], row['u'])}) | {row['fp']} | {row['fn']} | {row['rt']} | {row['rto']} |")
        if r == "all":
            T = row
    w("")
    w(f"So of {T['u']} unordered pairs pending together, the declarations serialized {T['dc']} and the measured writes "
      f"overlap in {T['mo']}: {T['fp']} pairs were held apart that wrote no common path, and {T['fn']} pairs the "
      f"declarations let run together did write a common path.")
    w("")
    # What the overlaps are made of
    ov_paths = Counter()
    for p in prs:
        if p["measured_overlap"] and not p["ordered"]:
            for s in p["shared_paths"]:
                ov_paths[(p["repo"], rollup(s, depth))] += 1
    w("What the overlapping pairs shared (pairs per directory, first 20 shared paths of each pair):")
    w("")
    w("| repository | directory | overlapping pairs |")
    w("|---|---|---|")
    for (r, d), n in ov_paths.most_common(20):
        w(f"| {r} | `{d}` | {n} |")
    w("")
    # 4. proposals
    w("## 4. What a proposal made before launch would have covered, and what it would have serialized")
    w("")
    w("Each proposal is what a task could carry before it runs. **touches**: its declared `Touches` alone, ignoring "
      "`Exclusive` (factory DN-012's option D). **kind_dirs**: `Touches` plus the depth-"
      f"{depth} directories that earlier finished tasks of the same kind (the label's letters: SEL, FAC, CTAI, OODA) "
      "wrote in the window. **kind_files**: `Touches` plus the files those tasks wrote. **mentioned**: `Touches` plus "
      "every path the task file and its addenda name (a directory covers what is under it; a bare file name matches "
      "it in any directory). **hot_mentioned** and **hot_kind** predict only the repository's hot files, those "
      "written by at least `hot_min_tasks` distinct earlier tasks in the window: the hot files the task file names, "
      "or the hot files earlier tasks of its kind wrote; everything else is left to the merge round. Paths carrying the task's own "
      "name (`docs/evidence/<id>/`, `scripts/<id>...`, `cc_tasks/<stem>...`) count as covered in both kind variants and "
      "never take part in a conflict: no other task proposes them. Coverage is the share of written non-union paths "
      "the proposal names; **shared** coverage is the share of paths another task in the window also wrote, which is "
      "the part that can conflict.")
    w("")
    w("| repository | finishes | touches + own | " + " | ".join(VARIANTS) + " | shared paths written | "
      + " | ".join(f"{v}: shared" for v in VARIANTS) + " |")
    w("|---|---|---|" + "---|" * (2 * len(VARIANTS) + 1))
    for r in repos + ["all"]:
        xs = [a for a in atts if (r == "all" or a["repo"] == r) and a["coverage"]["n"]]
        n = sum(a["coverage"]["n"] for a in xs)
        ns = sum(a["coverage"]["n_shared"] for a in xs)
        c = {k: sum(a["coverage"][k] for a in xs) for k in
             ["touches_own"] + list(VARIANTS) + [v + "_shared" for v in VARIANTS]}
        w(f"| {r} | {len(xs)} | {pct(c['touches_own'], n)} | " + " | ".join(pct(c[v], n) for v in VARIANTS)
          + f" | {ns} | " + " | ".join(pct(c[v + '_shared'], ns) for v in VARIANTS) + " |")
    w("")
    un = [p for p in prs if not p["ordered"] and p["measured_complete"]]
    w("The same unordered pairs as section 3, each rule's verdict against the measured writes. **held apart** is "
      "the pairs the rule would serialize; **wrote nothing in common** is how many of those wrote no common path; "
      "**missed** is pairs that wrote a common path and the rule would have run together.")
    w("")
    w("| repository | pairs | measured overlap | planner as declared: held apart / wrote nothing in common / missed | "
      + " | ".join(VARIANTS) + " |")
    w("|---|---|---|---|" + "---|" * len(VARIANTS))

    def triple(xs, key):
        held = [p for p in xs if key(p)]
        return (f"{len(held)} / {sum(not p['measured_overlap'] for p in held)} / "
                f"{sum(p['measured_overlap'] and not key(p) for p in xs)}")
    for r in repos + ["all"]:
        xs = [p for p in un if r == "all" or p["repo"] == r]
        w(f"| {r} | {len(xs)} | {sum(p['measured_overlap'] for p in xs)} | "
          f"{triple(xs, lambda p: p['declared_conflict'])} | "
          + " | ".join(triple(xs, lambda p, v=v: p["proposal_conflict"][v]) for v in VARIANTS) + " |")
    w("")
    hot_min = cfg["report"]["hot_min_tasks"]
    for v in ("hot_mentioned", "hot_kind"):
        missed = [p for p in un if p["measured_overlap"] and not p["proposal_conflict"][v]]
        cold = [p for p in missed if all(len(writers[p["repo"]][s]) < hot_min for s in p["shared_paths"])]
        top = Counter(s for p in missed for s in p["shared_paths"]).most_common(5)
        w(f"- `{v}` missed {len(missed)} overlapping pairs; in {len(cold)} of them every common path was written by "
          f"fewer than {hot_min} tasks in the whole window. Most frequent common paths among the misses: "
          + (", ".join(f"`{s}` {n}" for s, n in top) or "none") + ".")
    w("")
    # 4b. textual conflicts among the overlaps
    w("### Which overlaps would have been textual conflicts")
    w("")
    w("For each overlapping pair and each common path: would the two changes have merged had the tasks run side by "
      "side? Read from the blobs at each attempt's fork and tip (`git ls-tree`, `git diff -U0`): two changes from one "
      "before-image, or one task's after-image being the other's before-image, conflict when their changed line "
      "ranges overlap or abut (git's three-way rule, read conservatively), and merge otherwise. **unknown**: a third "
      "writer changed the file between them, so no common line numbering exists.")
    w("")
    w("| repository | overlapping pairs | conflict | clean | unknown | common paths: conflict / clean / unknown |")
    w("|---|---|---|---|---|---|")
    ovp = [p for p in prs if not p["ordered"] and p["measured_overlap"]]
    for r in repos + ["all"]:
        xs = [p for p in ovp if r == "all" or p["repo"] == r]
        fv = Counter()
        for p in xs:
            fv.update(p["file_verdicts"])
        w(f"| {r} | {len(xs)} | {sum(p['textual'] == 'conflict' for p in xs)} | "
          f"{sum(p['textual'] == 'clean' for p in xs)} | {sum(p['textual'] == 'unknown' for p in xs)} | "
          f"{fv['conflict']} / {fv['clean']} / {fv['unknown']} |")
    w("")
    w("The paths that conflicted, by pairs (the measured candidates for each repository's named shared resources):")
    w("")
    w("| repository | path | pairs in conflict on it | pairs that wrote it and merged clean on it | tasks that wrote it |")
    w("|---|---|---|---|---|")
    cf, cl = Counter(), Counter()
    for p in ovp:
        for f in p["conflict_files"]:
            cf[(p["repo"], f)] += 1
    for p in ovp:
        for s in p["shared_paths"]:
            if (p["repo"], s) in cf and s not in p["conflict_files"]:
                cl[(p["repo"], s)] += 1
    for (r, f), n in cf.most_common(30):
        w(f"| {r} | `{f}` | {n} | {cl[(r, f)]} | {len(writers[r][f])} |")
    w("")
    conflict_pairs = [p for p in ovp if p["textual"] == "conflict"]
    ledger_only = [p for p in conflict_pairs if all(f.endswith(".jsonl") for f in p["conflict_files"])]
    ledgers = Counter((p["repo"], f) for p in conflict_pairs for f in p["conflict_files"] if f.endswith(".jsonl"))
    w("Each `.jsonl` file a pair conflicted on, and whether main's history in the window only appended to it "
      "(`git log --numstat` on the dispatch branch: lines added and deleted). `merge=union` is sound only for a "
      "file whose writers append; the rule table below counts only the append-only ones as merging by union.")
    w("")
    w("| repository | path | conflicting pairs | commits | lines added | lines deleted |")
    w("|---|---|---|---|---|---|")
    for (r, f), n in sorted(ledgers.items(), key=lambda x: (-x[1], x[0])):
        s = res["ledger_stats"][(r, f)]
        w(f"| {r} | `{f}` | {n} | {s['commits']} | {s['added']} | {s['deleted']} |")
    w("")
    w(f"Of the {len(conflict_pairs)} conflicting pairs, {len(ledger_only)} conflict only on `.jsonl` files that are not "
      f"`merge=union` in their repository ({len(ledgers)} files; most pairs: "
      + ", ".join(f"{r} `{f}` {n}" for (r, f), n in ledgers.most_common(5))
      + "): two appends at one end of a file conflict in git's line merge and merge by union. Over all "
      f"{sum(1 for p in prs if not p['ordered'])} unordered co-pending pairs, the conflicting share is "
      f"{pct(len(conflict_pairs), sum(1 for p in prs if not p['ordered']))} known, at most "
      f"{pct(len(conflict_pairs) + sum(p['textual'] == 'unknown' for p in ovp), sum(1 for p in prs if not p['ordered']))}"
      " with every unknown counted as a conflict.")
    w("")
    # 4c. rules judged by the conflicts they let through
    rl = res["rules"]
    w("### Each launch rule, judged by the conflicts it would let run together")
    w("")
    w(f"Once every append-only `.jsonl` ledger (the table above, no line deleted) merges by union, "
      f"{rl['raw_conflicts']} known textual conflicts among the unordered "
      f"pairs become {rl['after_union_conflicts']}. Each rule below is judged on that basis: how many pairs it holds "
      "apart, how many of those wrote nothing in common, and how many pairs it lets run together that would conflict "
      "(known) or might (unknown). A conflict let through costs a `rebase_conflict` block and a redrive (factory "
      "DN-012 section 5: a repeat attempt costs 50k to 80k tokens); a pair held apart costs waiting. **named "
      f"resources**: the non-ledger files at least {rl['res_min']} conflicting pairs conflicted on, held only between "
      "two tasks predicted to write the same one (by kind history or by the task file's text).")
    w("")
    for title, key, n in (("Whole window (resources named in-sample)", "whole", None),
                          (f"Holdout: resources named from pairs that finished before {fmt(rl['mid'])} "
                           f"({rl['n_first']} pairs), judged on pairs both launched after it", "holdout",
                           rl["n_second"])):
        w(f"**{title}.**")
        w("")
        w("| rule | pairs | held apart | held, wrote nothing in common | run together, conflict | run together, unknown |")
        w("|---|---|---|---|---|---|")
        for k, v in rl[key].items():
            w(f"| {k} | {v['pairs']} | {v['held']} ({pct(v['held'], v['pairs'])}) | {v['held_disjoint']} | "
              f"{v['run_conflict']} | {v['run_unknown']} |")
        w("")
    w("Resources named from the first half: " + "; ".join(
        f"{r}: " + ", ".join(f"`{f}`" for f in fs) for r, fs in sorted(rl["r_first"].items())) + ".")
    w("")
    w("Resources named from the whole window: " + "; ".join(
        f"{r}: " + ", ".join(f"`{f}`" for f in fs) for r, fs in sorted(rl["r_all"].items())) + ".")
    w("")
    # 5. blocks
    w("## 5. Merge blocks, and who wrote the files they named")
    w("")
    w("For each merge-blocked finish: its reason, the files the block named, and who changed those files on main "
      "between the branch's fork and the block (read from main's reflog, each move diffed): another task's merge "
      "(named by its label) or another writer class (section 6). The last column names tasks merged while it ran whose "
      "writes overlap the branch's.")
    w("")
    rc = Counter(b["reason"] for b in blocks)
    w("Reasons: " + ", ".join(f"`{k}` {v}" for k, v in rc.most_common()) + ".")
    w("")
    w("| repository | task | reason | files named | who changed a named file on main after the fork | tasks merged meanwhile with overlapping writes |")
    w("|---|---|---|---|---|---|")
    for b in sorted(blocks, key=lambda x: (x["repo"], x["label"])):
        hits = "; ".join(sorted({f"{x['writer']} ({x['cls']}): `{x['file']}`" for x in b["writers"]})[:3]) or "-"
        ov = ", ".join(b["merged_meanwhile_with_overlapping_writes"][:6]) or "-"
        w(f"| {b['repo']} | {b['label']} | `{b['reason']}` | {b['n_files']} | {hits} | {ov} |")
    w("")
    named = [b for b in blocks if b["n_files"] and b["reason"] in ("rebase_conflict", "regate_red")]
    by_cls = Counter(c for b in named for c in sorted({x["cls"] for x in b["writers"]}))
    unseen = sum(1 for b in named if not b["writers"])
    w(f"Of {len(blocks)} blocks, {len(named)} name paths main changed under the branch (rebase conflicts, re-gate "
      f"reds on overlap). Blocks whose named files main's reflog shows changed after the fork, by writer class: "
      + (", ".join(f"{k} {v}" for k, v in by_cls.most_common()) or "none")
      + f"; blocks with no such change on the reflog (the conflict was with the branch's own history or with an "
        f"untracked file): {unseen}"
      + f". The other {len(blocks) - len(named)} are not conflicts between write sets (gate reds with no path, "
      "`ungated`, a modified spec, a lane writing outside its declaration, an invalid union file, uncommitted "
      "changes).")
    w("")
    w("**The other side: overlaps that merged.** A merged finish whose launch base is not the commit it "
      "fast-forwarded from was rebased over main's moves; where main changed a path the branch also wrote, the rebase "
      "met a real file overlap and resolved it with no conflict (it merged).")
    w("")
    w("| repository | merged finishes rebased over a moved main | of them over a change to their own paths | paths | changed by (writer class: paths) |")
    w("|---|---|---|---|---|")
    tot_r = Counter()
    for r in repos + ["all"]:
        xs = [a for a in atts if (r == "all" or a["repo"] == r) and a["outcome"] == "merged"
              and a["source"] == "reflog_fast_forward" and a["base"] and a["fork"] != a["base"]]
        ov = [a for a in xs if a.get("rebased_over")]
        cls = Counter(x["cls"] for a in ov for x in a["rebased_over"])
        w(f"| {r} | {len(xs)} | {len(ov)} | {sum(len({x['file'] for x in a['rebased_over']}) for a in ov)} | "
          + (", ".join(f"{k}: {v}" for k, v in cls.most_common()) or "-") + " |")
        if r == "all":
            tot_r = {"moved": len(xs), "ov": len(ov)}
    conf = sum(1 for b in blocks if b["reason"] == "rebase_conflict")
    w("")
    w(f"So in the window {tot_r['ov']} merges rebased cleanly over another writer's change to a file they also wrote, "
      f"against {conf} rebase conflicts. With dispatch serial in four repositories and factory's second slot "
      "mostly held by exclusive tasks, the record holds too few real concurrent overlaps to estimate how often a "
      "common file becomes a textual conflict; it says only that, as dispatched, conflicts were rare and mostly "
      "not between tasks.")
    w("")
    # 6. main's writers
    w("## 6. Who else writes main")
    w("")
    w("Every move of the dispatch branch in the window, by writer class read from the reflog message "
      "(`[writers]` in the settings): a task's merge round (`task_merge`), the dispatcher's journal and register "
      "commits, Desktop commits, task-file registrations, and anything else. Paths are non-union.")
    w("")
    mains = res["data"]["mains"]
    classes = sorted({c for r in repos for c in mains[r]})
    w("| repository | " + " | ".join(f"{c}: moves / paths" for c in classes) + " |")
    w("|---|" + "---|" * len(classes))
    for r in repos:
        w(f"| {r} | " + " | ".join(f"{mains[r][c]['moves']} / {len(mains[r][c]['paths'])}" if c in mains[r] else "-"
                                  for c in classes) + " |")
    w("")
    w("Paths a dispatched task wrote that a writer other than a task merge also changed in the window (the ones a "
      "task-only write-set graph would not see), most-written first:")
    w("")
    w("| repository | path | tasks that wrote it | non-task moves that changed it (by class) |")
    w("|---|---|---|---|")
    rows = []
    for r in repos:
        for p, ts in writers[r].items():
            other = Counter({c: mains[r][c]["paths"][p] for c in mains[r] if c != "task_merge"
                             and mains[r][c]["paths"][p]})
            if other:
                rows.append((sum(other.values()), len(ts), r, p, other))
    for tot_o, nt, r, p, other in sorted(rows, reverse=True)[:25]:
        w(f"| {r} | `{p}` | {nt} | " + ", ".join(f"{c} {v}" for c, v in other.most_common()) + " |")
    w("")
    # 7. edges
    w("## 7. `precedes` edges filed in the window, against their endpoints' measured writes")
    w("")
    w("| repository | edges | reason is only the **After:** header | both endpoints measured | of those, endpoints wrote a common path |")
    w("|---|---|---|---|---|")
    for r in repos + ["all"]:
        xs = [e for e in edges if r == "all" or e["repo"] == r]
        ms = [e for e in xs if e["measured"]]
        w(f"| {r} | {len(xs)} | {sum(e['after_header_only'] for e in xs)} | {len(ms)} | "
          f"{sum(bool(e['same_paths']) for e in ms)} |")
    w("")
    w("An edge whose endpoints wrote a common path is at least a same-paths edge; one whose endpoints wrote nothing in "
      "common is a reads-its-output or an order-only edge, which the record cannot tell apart: reads are not recorded.")
    w("")
    # 8. Gaps
    w("## 8. What the record does not hold")
    w("")
    lb = [a for a in atts if a["source"] not in ("reflog_fast_forward", "kept_branch_diff")]
    w(f"- {len(lb)} finishes have only a lower bound ({', '.join(sorted({a['source'] for a in lb})) or 'none'}): "
      "a merged finish with no matching reflog line, or a blocked branch already removed.")
    w("- Reads are not recorded anywhere, so a reads-its-output dependency is invisible here; only writes are measured.")
    w("- The merge's own journal and record commits are main's, not the branch's, and are not in any write set.")
    w("- Attempts that ended before a merge round (hard stops, stop-gate refusals, interruptions) have no write set "
      "here; their kept branches are not read.")
    w("- A semantic conflict with no common path (factory DN-012 section 5, CTAI-033's retired Work) is outside any "
      "file graph.")
    return "\n".join(L) + "\n"


#: Per-attempt fields left out of the JSON: derived from `writes` and the window by the script (the proposals and
#: their history), so a rerun reproduces them, and together they made the file several megabytes.
_JSON_DERIVED = ("proposal", "kind_files", "kind_dirs", "own_tokens", "union_writes", "hot_mentioned", "hot_kind",
                 "repo_dir", "mentioned", "undeclared")


def to_json(res: dict, begin: datetime, end: datetime) -> dict:
    def clean(a):
        return {k: (fmt(v) if isinstance(v, datetime) else v) for k, v in a.items() if k not in _JSON_DERIVED}
    return {"window": {"begin": begin.isoformat(), "end": end.isoformat()},
            "attempts": [clean(a) for a in res["attempts"]],
            # The pairs that carry evidence: those that wrote a common path or ran together. The rest are counted
            # in the report and recomputed by a rerun.
            "pairs": [{k: v for k, v in p.items() if not k.startswith("_")} for p in res["pairs"]
                      if p["measured_overlap"] or p["ran_together"]],
            "blocks": res["blocks"],
            "edges": [{k: (fmt(v) if isinstance(v, datetime) else v) for k, v in e.items()} for e in res["edges"]]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    args = ap.parse_args(argv)
    cfg = tomllib.loads(Path(args.config).read_text(encoding="utf-8"))
    end = parse_ts(cfg["window"]["end"]) if cfg["window"]["end"] else datetime.now(timezone.utc)
    begin = end - timedelta(days=cfg["window"]["days"])
    res = build(cfg, begin, end)
    md = ROOT / cfg["report"]["markdown"]
    js = ROOT / cfg["report"]["json"]
    md.parent.mkdir(parents=True, exist_ok=True)
    shown = ["python", "scripts/sel093_write_sets.py"] + (["--config", args.config] if argv else [])
    md.write_text(render(cfg, res, begin, end, shown), encoding="utf-8")
    # One attempt, pair or edge per line: diffable, and a third the size of an indented dump.
    doc = to_json(res, begin, end)
    lines = ["{", f' "window": {json.dumps(doc["window"], sort_keys=True)},']
    for key in ("attempts", "pairs", "blocks", "edges"):
        rows = [json.dumps(r, sort_keys=True, separators=(",", ":")) for r in doc[key]]
        lines.append(f' "{key}": [\n  ' + ",\n  ".join(rows) + "\n ]" + ("," if key != "edges" else ""))
    lines.append("}")
    js.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {md.relative_to(ROOT)} and {js.relative_to(ROOT)}: {len(res['attempts'])} finishes, "
          f"{len(res['pairs'])} pairs, {len(res['blocks'])} blocks, {len(res['edges'])} edges")
    return 0


if __name__ == "__main__":
    sys.exit(main())
