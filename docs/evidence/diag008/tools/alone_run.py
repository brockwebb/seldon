"""DIAG-008: run named tests alone, one pytest process each, several times, and record each run with the machine's load.

It changes nothing in the tree: pytest runs with `-p no:cacheprovider` and the tests write under their own tmp paths.

Checkpointed as `~/GitHub/CLAUDE.md` section 15 asks (the `checkpointed-runs` skill):
  unit        one run of one test (its own pytest process)
  key         test id, run number, the tree's HEAD commit
  checkpoint  <out>/alone_runs.jsonl, one flushed and fsynced line per unit as it ends
  resume      the same command; a key already in the checkpoint is skipped
  pilot       the first unit, timed, with the projected wall for the rest printed before it goes on
  ceilings    --unit-timeout-s per unit (a timeout is a row), --wall-ceiling-s for the whole run (stops new units,
              exits 3 naming it); no tokens or dollars: no model call is made
  progress    one line per unit (a unit is one to four minutes) to stdout and <out>/progress.log
  failures    a failed or timed-out unit is a row with its tail, never a crash
  partial     `--report` aggregates whatever the checkpoint holds and states its n
No kill test was written for it: this task may add no test file (read-only, `Touches: docs/evidence/diag008/`).

    python alone_run.py <out dir> --env-file <.env> --runs 3 <test id> [...]
    python alone_run.py <out dir> --report
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path


def load1() -> float:
    return round(os.getloadavg()[0], 2)


def report(ck: Path) -> int:
    rows = [json.loads(x) for x in ck.read_text(encoding="utf-8").splitlines() if x.strip()] if ck.is_file() else []
    print(f"n = {len(rows)} unit(s) in {ck}")
    by = {}
    for r in rows:
        by.setdefault(r["test"], []).append(r)
    for test, rs in by.items():
        ok = sum(1 for r in rs if r["outcome"] == "pass")
        secs = sorted(r["seconds"] for r in rs)
        print(f"  {test}\n      passed {ok} of {len(rs)}; seconds {secs}; load1 at start "
              f"{[r['load1_start'] for r in rs]}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("tests", nargs="*")
    ap.add_argument("--env-file")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--unit-timeout-s", type=int, default=900)
    ap.add_argument("--wall-ceiling-s", type=int, default=2400)
    ap.add_argument("--report", action="store_true")
    a = ap.parse_intermixed_args()  # the test ids come after the options, as the usage above writes them
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ck, prog = out / "alone_runs.jsonl", out / "progress.log"
    if a.report:
        return report(ck)
    if not a.env_file or not Path(a.env_file).is_file():
        print(f"--env-file is required and must exist (got {a.env_file!r})", file=sys.stderr)
        return 2
    tree = Path.cwd().resolve()
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    done = set()
    if ck.is_file():
        for line in ck.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done.add((r["test"], r["run"], r["commit"]))
    units = [(t, n) for n in range(1, a.runs + 1) for t in a.tests]
    todo = [u for u in units if (u[0], u[1], head) not in done]
    env = dict(os.environ, PYTHONPATH=str(tree) + (os.pathsep + os.environ["PYTHONPATH"]
                                                    if os.environ.get("PYTHONPATH") else ""))
    started, n_done = time.monotonic(), 0

    def say(msg: str) -> None:
        line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}"
        print(line, flush=True)
        with prog.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    say(f"start: {len(todo)} unit(s) to run, {len(units) - len(todo)} already in the checkpoint; HEAD {head[:10]}")
    for test, n in todo:
        if time.monotonic() - started > a.wall_ceiling_s:
            say(f"STOPPED: wall ceiling {a.wall_ceiling_s} s crossed with {len(todo) - n_done} unit(s) not started")
            return 3
        cmd = [sys.executable, "-m", "dotenv", "-f", a.env_file, "run", "--", sys.executable, "-m", "pytest", test,
               "-q", "-p", "no:cacheprovider", "-p", "no:randomly"]
        l0, t0 = load1(), time.monotonic()
        try:
            r = subprocess.run(cmd, cwd=tree, env=env, capture_output=True, text=True, timeout=a.unit_timeout_s)
            outcome = "pass" if r.returncode == 0 else "fail"
            tail = (r.stdout + r.stderr)[-1500:] if r.returncode != 0 else r.stdout.strip().splitlines()[-1][-200:]
            code = r.returncode
        except subprocess.TimeoutExpired as exc:
            outcome, code = "timeout", None
            tail = ((exc.stdout or b"").decode("utf-8", "replace") if isinstance(exc.stdout, bytes)
                    else (exc.stdout or ""))[-1500:]
        row = {"test": test, "run": n, "commit": head, "outcome": outcome, "exit_code": code,
               "seconds": round(time.monotonic() - t0, 1), "load1_start": l0, "load1_end": load1(),
               "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - (time.monotonic() - t0))),
               "tail": tail}
        with ck.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        n_done += 1
        elapsed = time.monotonic() - started
        say(f"{n_done}/{len(todo)} {outcome} {row['seconds']} s load1 {l0}->{row['load1_end']} run {n} "
            f"{test.split('::')[-1][:60]}; elapsed {elapsed:.0f} s"
            + (f"; PILOT: projected {elapsed * len(todo):.0f} s for all {len(todo)} unit(s), ceiling "
               f"{a.wall_ceiling_s} s" if n_done == 1 else f"; eta {elapsed / n_done * (len(todo) - n_done):.0f} s"))
    say("EXIT=0")
    return report(ck)


if __name__ == "__main__":
    raise SystemExit(main())
