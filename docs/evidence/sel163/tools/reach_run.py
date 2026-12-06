"""SEL-169 Part A step 2: record, for each seldon test file, the functions it executes and the files it reads.

Usage: python reach_run.py <clone> <out_dir> [--primary <primary checkout>] [--only <test file> ...]

Method (file-level dependency collection by running the tests, Ekstazi's method as factory FAC-312 used it, made
finer than a file because seldon's `tests/conftest.py` imports `seldon.cli` and so every test file imports every
module; SEL-041 evidence section 3):

- one unit = one test file, run as its own `pytest <file>` process with no xdist, so every process it starts (a
  `git commit` whose hook runs `python -m seldon hooks pre-commit`, a dispatcher pass, a stub session) belongs to it;
- coverage.py measures that process and every Python descendant (`COVERAGE_PROCESS_START`, coverage's own start-up
  hook, and `hook/sitecustomize.py`, which gives the variable back to children started with an explicit `env`);
- the executed lines are mapped to the innermost enclosing function of the CLONE's source (`module:Class.method`);
  a line outside any function body is the module's `<module>` block (it runs at import);
- the recorder also notes the repository files the process tree reads (FAC-312's audit hook).

Checkpoint (CLAUDE.md s15): each finished unit is one JSON line in `<out>/checkpoint.jsonl`, flushed and fsynced. Its
key is the test file, the clone's HEAD and the recorder's own source hash; re-running the same command skips finished
keys (the resume command is the command). A unit that timed out is a row with its error, retried once. Progress goes
to stdout and `<out>/progress.log` every `progress_s`. The first `pilot` units are timed and a projection printed.
Settings: `reach.toml` beside this file.
"""
from __future__ import annotations

import argparse
import ast
import concurrent.futures as cf
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOOK = HERE / "hook"
CFG = tomllib.loads((HERE / "reach.toml").read_text(encoding="utf-8"))
CODE_DIRS = ("seldon", "scripts", "tests")   # what coverage measures under a root


# Bumped when what a row measures changes (the rc file, the line-to-function mapping, the row's fields); with the
# hook's own bytes it is the recorder's version in every unit key, so a changed instrument never reuses old rows.
# Format 2 (after the seeds): code executed from a COPY of the package is measured too. S01's test_sel114_release_pin
# runs a copy of `seldon/` under its tmp_path, and S25's gate runs `seldon/core/gate_recorder_plugin.py` copied as
# `seldon_gate_recorder.py`; format 1 measured only the clone and the primary, and both were seed misses.
ROW_FORMAT = "2"


def recorder_version() -> str:
    h = hashlib.sha256(ROW_FORMAT.encode())
    h.update((HOOK / "sitecustomize.py").read_bytes())
    return h.hexdigest()[:12]


def head(clone: Path) -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=clone, capture_output=True, text=True,
                          check=True).stdout.strip()


class FunctionMap:
    """Line -> innermost enclosing function body, from the clone's source, cached per file."""

    def __init__(self, clone: Path):
        self.clone = clone
        self.cache: dict[str, list[tuple[int, int, str]]] = {}

    def spans(self, rel: str) -> list[tuple[int, int, str]]:
        if rel not in self.cache:
            out: list[tuple[int, int, str]] = []
            try:
                tree = ast.parse((self.clone / rel).read_text(encoding="utf-8"))
            except (OSError, SyntaxError, UnicodeDecodeError):
                tree = None
            if tree is not None:
                def walk(node, prefix):
                    for child in ast.iter_child_nodes(node):
                        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            q = f"{prefix}{child.name}"
                            # The body, not the `def` line or decorators: those run at import (the module's block).
                            out.append((child.body[0].lineno, child.end_lineno, q))
                            walk(child, q + ".")
                        elif isinstance(child, ast.ClassDef):
                            walk(child, f"{prefix}{child.name}.")
                        else:
                            walk(child, prefix)
                walk(tree, "")
            self.cache[rel] = out
        return self.cache[rel]

    def qual(self, rel: str, line: int) -> str:
        best, width = "<module>", None
        for a, b, q in self.spans(rel):
            if a <= line <= b and (width is None or b - a < width):
                best, width = q, b - a
        return best


def relname(path: str, roots: list[tuple[Path, str]], clone: Path | None = None) -> tuple[str, str] | None:
    p = os.path.normpath(path)
    for root, tag in roots:
        r = str(root)
        if p.startswith(r + os.sep):
            rel = p[len(r) + 1:]
            if rel.split(os.sep, 1)[0] in CODE_DIRS:
                return rel, tag
    if clone is None:
        return None
    # A copy: a file the settings name as a copy of a tracked one, or a path whose tail from its last `seldon/`
    # package directory names a file of the clone (a test that copies the package and runs the copy).
    base = os.path.basename(p)
    if base in CFG.get("copies", {}):
        return CFG["copies"][base], "copy"
    parts = p.split(os.sep)
    for i in range(len(parts) - 2, -1, -1):
        if parts[i] == "seldon":
            rel = "/".join(parts[i:])
            if (clone / rel).is_file():
                return rel, "copy"
            break
    return None


def collect(covdir: Path, roots, fmap: FunctionMap, clone: Path) -> dict:
    from coverage import CoverageData
    reach: dict[str, set[str]] = {}
    primary_files: set[str] = set()
    drift: set[str] = set()
    nproc = 0
    for f in sorted(covdir.glob(".coverage.*")):
        data = CoverageData(basename=str(f))
        try:
            data.read()
        except Exception as exc:  # noqa: BLE001 -- a torn data file (a killed child) is counted, not fatal
            reach.setdefault("<unreadable>", set()).add(f"{type(exc).__name__}")
            continue
        nproc += 1
        for measured in data.measured_files():
            hit = relname(measured, roots, clone)
            if hit is None:
                continue
            rel, tag = hit
            if tag == "primary":
                primary_files.add(rel)
                try:
                    if (Path(measured).read_bytes() != (clone / rel).read_bytes()):
                        drift.add(rel)
                except OSError:
                    drift.add(rel)
            lines = data.lines(measured) or []
            quals = reach.setdefault(rel, set())
            for ln in lines:
                quals.add(fmap.qual(rel, ln))
    return {"reach": {k: sorted(v) for k, v in sorted(reach.items())}, "n_proc": nproc,
            "primary_files": sorted(primary_files), "drift_files": sorted(drift)}


def reads_of(log: Path) -> tuple[list[str], int, int]:
    reads: set[str] = set()
    errors = injects = 0
    if not log.exists():
        return [], 0, 0
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            errors += 1
            continue
        k, p = row.get("k"), row.get("p", "")
        if k == "hook_error":
            errors += 1
        elif k == "inject":
            injects += 1
        elif k in ("r", "l", "s", "a") and not p.endswith((".py", ".pyc")) and p not in (".", "primary:."):
            reads.add(p)
    return sorted(reads), errors, injects


def junit_counts(path: Path) -> dict:
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return {}
    suite = root if root.tag == "testsuite" else root.find("testsuite")
    if suite is None:
        return {}
    return {k: float(suite.get(k, 0)) for k in ("tests", "failures", "errors", "skipped", "time")}


def run_unit(unit: str, args, roots, fmap, rc_text: str) -> dict:
    stem = Path(unit).stem
    covdir = args.out / "cov" / stem
    stale = covdir / "pgid"
    if stale.exists():
        # A driver killed mid-unit leaves that unit's pytest running in its own session (s15 resume): stop it before
        # its directory is reused, or its late data files would join this run's. A reused group id is the residual risk.
        try:
            os.killpg(int(stale.read_text()), signal.SIGKILL)
        except (ProcessLookupError, PermissionError, ValueError):
            pass   # already gone (the usual case), or not ours: nothing to stop
    if covdir.exists():
        shutil.rmtree(covdir)
    covdir.mkdir(parents=True)
    rc = covdir / "coveragerc"
    rc.write_text(rc_text.replace("{data_file}", str(covdir / ".coverage")), encoding="utf-8")
    env = dict(os.environ)
    env.update({
        "PYTHONPATH": os.pathsep.join([str(HOOK), str(args.clone)]),
        "COVERAGE_PROCESS_START": str(rc),
        "SEL169_READS_LOG": str(covdir / "reads.jsonl"),
        "SEL169_ROOT": str(args.clone),
        "SEL169_PRIMARY": str(args.primary),
        "SEL169_EXCLUDE": os.pathsep.join(CFG["exclude"]),
        "SELDON_PRIMARY_CHECKOUT": str(args.clone),
    })
    junit = covdir / "junit.xml"
    cmd = [sys.executable, "-m", "dotenv", "-f", ".env", "run", "--", sys.executable, "-m", "pytest", unit, "-q",
           "-p", "no:cacheprovider", "-p", "no:randomly", f"--junitxml={junit}"]
    t0 = time.monotonic()
    log = covdir / "pytest.out"
    with log.open("w") as fh:
        proc = subprocess.Popen(cmd, cwd=args.clone, env=env, stdout=fh, stderr=subprocess.STDOUT,
                                start_new_session=True)
        stale.write_text(str(proc.pid))
        try:
            rc_exit = proc.wait(timeout=CFG["unit_timeout_s"])
            error = None
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            rc_exit, error = None, f"timeout after {CFG['unit_timeout_s']} s"
    seconds = round(time.monotonic() - t0, 1)
    got = collect(covdir, roots, fmap, args.clone)
    reads, hook_errors, injects = reads_of(covdir / "reads.jsonl")
    row = {"unit": unit, "exit": rc_exit, "error": error, "seconds": seconds, **got, "reads": reads,
           "hook_errors": hook_errors, "injects": injects, "junit": junit_counts(junit)}
    tail = log.read_text(errors="replace").strip().splitlines()[-1:] if log.exists() else []
    row["summary"] = tail[0][:300] if tail else ""
    stale.unlink(missing_ok=True)
    # Keep the pytest output and junit; the coverage data files are large and are now in the row.
    for f in covdir.glob(".coverage.*"):
        f.unlink()
    return row


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("clone", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--primary", type=Path, default=Path(os.environ.get("SELDON_PRIMARY_CHECKOUT", "")))
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--workers", type=int, default=CFG["workers"])
    args = ap.parse_args()
    args.clone, args.out = args.clone.resolve(), args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    version, commit = recorder_version(), head(args.clone)
    units = args.only or sorted(str(p.relative_to(args.clone)) for p in (args.clone / "tests").glob("test_*.py"))
    key = lambda u: hashlib.sha256(f"{u}|{commit}|{version}".encode()).hexdigest()[:16]  # noqa: E731
    ckpt = args.out / "checkpoint.jsonl"
    done: dict[str, dict] = {}
    if ckpt.exists():
        for line in ckpt.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue   # a torn last line from a killed run: that unit is simply run again
            done[row["key"]] = row
    retry_max = 2
    todo = [u for u in units if key(u) not in done
            or (done[key(u)].get("error") and done[key(u)].get("attempt", 1) < retry_max)]
    roots = [(args.clone, "clone")]
    if str(args.primary):
        roots.append((args.primary.resolve(), "primary"))
    include = "\n".join([f"    {r}/{d}/*" for r, _ in roots for d in CODE_DIRS]
                        + [f"    */{c}" for c in CFG.get("copies", {})] + ["    */seldon/*"])
    rc_text = ("[run]\ndata_file = {data_file}\nparallel = True\nsigterm = True\n"
               "patch =\n    subprocess\n    _exit\n    execv\n"
               f"include =\n{include}\nomit =\n    */tests/test_*.py\n")
    fmap = FunctionMap(args.clone)
    lock = threading.Lock()
    plog = (args.out / "progress.log").open("a")
    state = {"done": 0, "fail": 0, "secs": 0.0, "t0": time.monotonic()}

    def say(msg: str) -> None:
        line = f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {msg}"
        print(line, flush=True)
        plog.write(line + "\n")
        plog.flush()

    say(f"start: {len(units)} units, {len(units) - len(todo)} already done, {len(todo)} to run; commit {commit[:10]} "
        f"recorder {version} workers {args.workers}")

    def finish(unit: str, row: dict) -> None:
        prev = done.get(key(unit))
        row.update({"key": key(unit), "commit": commit, "recorder": version,
                    "attempt": (prev.get("attempt", 1) + 1) if prev else 1})
        with lock:
            with ckpt.open("a") as fh:
                fh.write(json.dumps(row, sort_keys=True) + "\n")
                fh.flush()
                os.fsync(fh.fileno())
            done[key(unit)] = row
            state["done"] += 1
            state["secs"] += row["seconds"]
            if row.get("error") or row.get("hook_errors"):
                state["fail"] += 1

    stop = threading.Event()

    def progress() -> None:
        while not stop.wait(CFG["progress_s"]):
            with lock:
                n, el = state["done"], time.monotonic() - state["t0"]
            rate = n / el if el else 0
            eta = (len(todo) - n) / rate if rate else float("nan")
            say(f"progress {n}/{len(todo)} rate {rate * 60:.2f}/min eta {eta / 60:.1f} min "
                f"failures {state['fail']} tokens 0")

    threading.Thread(target=progress, daemon=True).start()
    ceiling_hit = False
    pilot = todo[:CFG["pilot"]]
    rest = todo[CFG["pilot"]:]
    for batch, label in ((pilot, "pilot"), (rest, "rest")):
        if not batch or ceiling_hit:
            continue
        with cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {}
            for u in batch:
                if time.monotonic() - state["t0"] > CFG["wall_ceiling_s"]:
                    ceiling_hit = True
                    break
                futs[ex.submit(run_unit, u, args, roots, fmap, rc_text)] = u
            for fut in cf.as_completed(futs):
                u = futs[fut]
                try:
                    row = fut.result()
                except Exception as exc:  # noqa: BLE001 -- a failed unit is a row (s15.7), never the run's end
                    row = {"unit": u, "exit": None, "error": f"{type(exc).__name__}: {exc}"[:300], "seconds": 0,
                           "reach": {}, "reads": []}
                finish(u, row)
                if time.monotonic() - state["t0"] > CFG["wall_ceiling_s"]:
                    ceiling_hit = True
        if label == "pilot" and pilot:
            el = time.monotonic() - state["t0"]
            per = el / len(pilot)
            say(f"pilot: {len(pilot)} units in {el:.0f} s wall ({per:.1f} s/unit at {args.workers} workers); "
                f"projected for {len(rest)} more: {per * len(rest) / 60:.0f} min; tokens 0")
    stop.set()
    say(f"end: {state['done']} run this time, failures {state['fail']}, ceiling {'HIT' if ceiling_hit else 'no'}")
    return 3 if ceiling_hit else 0


if __name__ == "__main__":
    sys.exit(main())
