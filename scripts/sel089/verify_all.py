"""SEL-089 Part A step 1: one recorded `seldon prior-art verify` per design note or addendum the SEL-084 census lists
as having no passing verdict for its current bytes, run in the note's own repository (AD-036-R10, R11: the verdict and
its log lines are committed there). Governing: AD-036-R37.

Usage:
    python scripts/sel089/verify_all.py <directory holding the primary checkouts> --census <census.json>
        [--config scripts/sel089/verify_all.yaml]

`census.json` is `scripts/sel084/census.py <same directory>` output, taken at launch (the count falls on its own as
AD-036-R37 verifies the notes tasks name). From a worktree the directory is `../../../..`, never `..` (ADDENDUM 01).

Checkpoint plan (CLAUDE.md section 15; HPC checkpoint/restart with idempotent unit keys, not redesigned here):
- unit: one note, keyed by (repository, note path, sha256 of its bytes); a changed note is a new key;
- every attempt is appended to the checkpoint JSONL, flushed and fsynced, before the next unit starts;
- re-running the same command resumes: a key with a verdict row, or with `attempts` error rows, is skipped;
- the first `pilot_units` units of a run are measured and the projected wall clock printed before the rest;
- progress every `progress_every_s` to stdout and the progress log;
- crossing `wall_clock_ceiling_s` starts no new unit, lets running ones land, and exits 3 naming the ceiling.

Exit codes: 0 every unit has a verdict; 1 some unit ended in errors (named); 2 refused input; 3 a ceiling stopped it.
No model call is made anywhere in this script.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import queue
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = Path(__file__).with_name("verify_all.yaml")
REQUIRED = ("verify_argv", "checkpoint", "progress_log", "pilot_units", "progress_every_s", "wall_clock_ceiling_s",
            "unit_timeout_s", "attempts", "lanes")


class Refused(Exception):
    """Input this script will not run on (CLAUDE.md section 4: fail loud, name the cause)."""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_config(path: Path) -> dict:
    cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    missing = [k for k in REQUIRED if k not in cfg]
    if missing:
        raise Refused(f"{path}: missing key(s) {', '.join(missing)}")
    for k in ("checkpoint", "progress_log"):
        p = Path(cfg[k])
        cfg[k] = p if p.is_absolute() else ROOT / p
    return cfg


def unit_key(u: dict) -> str:
    return f"{u['repo']}\x1f{u['note']}\x1f{u['sha256']}"


def units_from_census(census: dict, checkouts: Path) -> list[dict]:
    """The census's unverified notes as units, each keyed by the sha256 of the bytes on disk now. Refuses a census
    that saw no gated repository (ADDENDUM 01: the wrong directory reads as "nothing to verify") and a listed
    repository whose checkout is not under `checkouts` (a missing repository is never zero units)."""
    unverified = census.get("unverified")
    if not isinstance(unverified, dict):
        raise Refused("the census has no `unverified` map: is it scripts/sel084/census.py output?")
    if not unverified and census.get("no_gate"):
        raise Refused(f"the census found no gated repository (no_gate: {', '.join(census['no_gate'])}): it was run "
                      f"against the wrong directory; re-run it against the one holding the primary checkouts")
    units = []
    for repo, block in unverified.items():
        rdir = checkouts / repo
        if not rdir.is_dir():
            raise Refused(f"repository {repo!r} listed by the census has no checkout at {rdir}")
        for row in block.get("rows") or []:
            p = rdir / row["note"]
            if not p.is_file():
                raise Refused(f"{repo}: note {row['note']} listed by the census is not at {p}")
            units.append({"repo": repo, "note": row["note"],
                          "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    return units


def read_checkpoint(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    rows = []
    with path.open(encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                # A SIGKILL can tear only the last line (it is written in one write and fsynced). Anything else is a
                # corrupt checkpoint, which is never half-read.
                rest = fh.read()
                if rest.strip():
                    raise Refused(f"corrupt checkpoint line {path}:{n}")
                print(f"verify_all: ignoring a torn last line at {path}:{n} (a killed write)", file=sys.stderr)
    return rows


def finished_keys(rows: list[dict], attempts: int) -> tuple[set, dict]:
    """Keys with a verdict row or `attempts` error rows; and each other key's error count so far."""
    done, errors = set(), {}
    for r in rows:
        if r.get("status") == "verdict":
            done.add(r["key"])
        elif r.get("status") == "error":
            errors[r["key"]] = errors.get(r["key"], 0) + 1
    done |= {k for k, n in errors.items() if n >= attempts}
    return done, {k: n for k, n in errors.items() if k not in done}


class Checkpoint:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.lock = threading.Lock()

    def append(self, row: dict) -> None:
        line = json.dumps(row, sort_keys=True) + "\n"
        with self.lock, self.path.open("a", encoding="utf-8") as fh:
            fh.write(line)
            fh.flush()
            os.fsync(fh.fileno())


def run_one(u: dict, cfg: dict, checkouts: Path, attempt: int) -> dict:
    # {root} is the seldon checkout holding this script (SEL-095: a run of a branch's verify sets PYTHONPATH to it).
    argv = [a.replace("{python}", sys.executable).replace("{root}", str(ROOT))
            for a in cfg["verify_argv"]] + [u["note"]]
    started = time.monotonic()
    row = {"key": unit_key(u), "repo": u["repo"], "note": u["note"], "sha256": u["sha256"], "attempt": attempt,
           "started": now()}
    try:
        r = subprocess.run(argv, cwd=checkouts / u["repo"], capture_output=True, text=True,
                           timeout=cfg["unit_timeout_s"])
    except subprocess.TimeoutExpired:
        return {**row, "status": "error", "seconds": round(time.monotonic() - started, 1), "finished": now(),
                "error": f"timed out after {cfg['unit_timeout_s']} s"}
    except OSError as exc:
        return {**row, "status": "error", "seconds": round(time.monotonic() - started, 1), "finished": now(),
                "error": f"could not run {argv[0]}: {exc}"}
    row.update(seconds=round(time.monotonic() - started, 1), finished=now(), returncode=r.returncode,
               stderr_tail=r.stderr.strip()[-600:])
    out = None
    if r.returncode in (0, 2):
        try:
            out = json.loads(r.stdout)
        except json.JSONDecodeError:
            out = None
    if not isinstance(out, dict) or out.get("verdict") not in ("pass", "fail"):
        return {**row, "status": "error",
                "error": f"exit {r.returncode}, no verdict JSON: {(r.stderr or r.stdout).strip()[-400:]}"}
    if out.get("sha256") != u["sha256"]:
        # The note changed between the census and its verify: the verdict is for other bytes. Recorded as an error so
        # the next run keys the new bytes; never counted as this key's verdict.
        return {**row, "status": "error", "error": f"note changed: verified sha256 {out.get('sha256')}"}
    statuses: dict = {}
    for rc in out.get("receipts") or []:
        statuses[rc.get("status")] = statuses.get(rc.get("status"), 0) + 1
    return {**row, "status": "verdict", "verdict": out["verdict"], "problems": out.get("problems") or [],
            "problem_count": len(out.get("problems") or []), "receipt_statuses": statuses,
            "addenda": [a.get("path") for a in out.get("addenda") or []],
            "event_id": out.get("recorded"), "commit": out.get("commit")}


class Run:
    def __init__(self, units: list[dict], cfg: dict, checkouts: Path):
        self.cfg, self.checkouts = cfg, checkouts
        self.ckpt = Checkpoint(cfg["checkpoint"])
        rows = read_checkpoint(cfg["checkpoint"])
        done, self.prior_errors = finished_keys(rows, cfg["attempts"])
        self.total = len(units)
        self.todo = [u for u in units if unit_key(u) not in done]
        self.skipped = self.total - len(self.todo)
        self.t0 = time.monotonic()
        self.lock = threading.Lock()
        self.done_now, self.seconds_now, self.fails, self.errors = 0, 0.0, 0, 0
        self.ceiling_hit = threading.Event()
        self.finished = threading.Event()
        self.pilot_reported = False
        self.log_path = cfg["progress_log"]
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def say(self, msg: str) -> None:
        line = f"{now()} {msg}"
        print(line, flush=True)
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
            fh.flush()

    def progress(self) -> None:
        with self.lock:
            done, fails, errors = self.done_now, self.fails, self.errors
        elapsed = time.monotonic() - self.t0
        left = len(self.todo) - done
        rate = done / elapsed * 60 if elapsed and done else 0.0
        eta = f"{left / (done / elapsed) / 60:.0f} min" if done else "unknown (no unit done yet)"
        self.say(f"progress: {self.skipped + done}/{self.total} done ({self.skipped} from the checkpoint), "
                 f"{rate:.2f} units/min, ETA {eta}, fails {fails}, errors {errors}, model calls 0")

    def _ticker(self) -> None:
        while not self.finished.wait(self.cfg["progress_every_s"]):
            self.progress()

    def _unit(self, u: dict) -> None:
        key = unit_key(u)
        attempt = self.prior_errors.get(key, 0)
        while attempt < self.cfg["attempts"]:
            attempt += 1
            row = run_one(u, self.cfg, self.checkouts, attempt)
            self.ckpt.append(row)
            with self.lock:
                self.seconds_now += row.get("seconds", 0)
                if row["status"] == "verdict":
                    self.fails += row["verdict"] == "fail"
                else:
                    self.errors += 1
            if row["status"] == "verdict":
                self.say(f"{u['repo']}: {u['note']}: {row['verdict'].upper()} ({row['problem_count']} problem(s), "
                         f"{row['seconds']} s, event {row.get('event_id')})")
                break
            self.say(f"{u['repo']}: {u['note']}: ERROR attempt {attempt}: {row['error'][:200]}")
            if self.ceiling_reached():
                break
        with self.lock:
            self.done_now += 1
            pilot_due = not self.pilot_reported and self.done_now >= min(self.cfg["pilot_units"], len(self.todo))
            if pilot_due:
                self.pilot_reported = True
        if pilot_due:
            self._pilot()

    def _pilot(self) -> None:
        with self.lock:
            n, secs = self.done_now, self.seconds_now
        per = secs / n if n else 0.0
        left = len(self.todo) - n
        lanes = max(1, min(self.cfg["lanes"], len({u["repo"] for u in self.todo})))
        self.say(f"pilot: {n} unit(s), {per:.1f} s per unit measured; {left} left; projected wall clock "
                 f"{left * per / lanes / 60:.0f} min at {lanes} lane(s) (ceiling "
                 f"{self.cfg['wall_clock_ceiling_s'] / 60:.0f} min)")

    def ceiling_reached(self) -> bool:
        if time.monotonic() - self.t0 >= self.cfg["wall_clock_ceiling_s"]:
            self.ceiling_hit.set()
        return self.ceiling_hit.is_set()

    def _lane(self, repos: "queue.Queue[list]") -> None:
        while not self.ceiling_reached():
            try:
                units = repos.get_nowait()
            except queue.Empty:
                return
            for u in units:
                if self.ceiling_reached():
                    return
                self._unit(u)

    def go(self) -> int:
        self.say(f"start: {self.total} unit(s), {self.skipped} already in the checkpoint, {len(self.todo)} to run, "
                 f"{self.cfg['lanes']} lane(s), ceiling {self.cfg['wall_clock_ceiling_s']} s, model calls 0")
        by_repo: dict = {}
        for u in self.todo:
            by_repo.setdefault(u["repo"], []).append(u)
        repos: "queue.Queue[list]" = queue.Queue()
        # Longest repository first, so the long pole starts at once.
        for units in sorted(by_repo.values(), key=len, reverse=True):
            repos.put(units)
        ticker = threading.Thread(target=self._ticker, daemon=True)
        ticker.start()
        lanes = [threading.Thread(target=self._lane, args=(repos,)) for _ in range(max(1, self.cfg["lanes"]))]
        for t in lanes:
            t.start()
        for t in lanes:
            t.join()
        self.finished.set()
        self.progress()
        if self.ceiling_hit.is_set():
            self.say(f"STOPPED: wall_clock_ceiling_s ({self.cfg['wall_clock_ceiling_s']} s) crossed; "
                     f"re-run the same command to resume from the checkpoint")
            return 3
        rows = read_checkpoint(self.cfg["checkpoint"])
        done, _ = finished_keys(rows, self.cfg["attempts"])
        verdicted = {r["key"] for r in rows if r.get("status") == "verdict"}
        bad = [unit_key(u) for u in self.todo if unit_key(u) in done and unit_key(u) not in verdicted]
        if bad:
            self.say(f"ERRORS: {len(bad)} unit(s) ended without a verdict after {self.cfg['attempts']} attempts: "
                     + "; ".join(k.replace(chr(31), " ")[:120] for k in bad))
            return 1
        return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("checkouts", type=Path, help="the directory holding the primary checkouts")
    ap.add_argument("--census", type=Path, required=True, help="scripts/sel084/census.py output (JSON)")
    ap.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    a = ap.parse_args(argv)
    try:
        checkouts = a.checkouts.resolve()
        if not checkouts.is_dir():
            raise Refused(f"the checkouts directory {checkouts} does not exist")
        cfg = load_config(a.config)
        units = units_from_census(json.loads(a.census.read_text(encoding="utf-8")), checkouts)
    except (Refused, OSError, json.JSONDecodeError) as exc:
        print(f"verify_all: refused: {exc}", file=sys.stderr)
        return 2
    return Run(units, cfg, checkouts).go()


if __name__ == "__main__":
    sys.exit(main())
