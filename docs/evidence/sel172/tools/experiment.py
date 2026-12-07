"""SEL-172 ADDENDUM 01 experiment: the 51 files of SEL-169's `primary_files`, run before and after the fix, with no
seed on and with the subprocess seeds S13-S16 on.

Usage:
  python experiment.py run <clone> <label> <out dir>      run every (label, seed set) not yet in <out dir>
  python experiment.py table <out dir> <out.md>           per-file outcome table over every recorded run

Each run is one pytest over the 51 files at `-n 6`, in <clone>, with `PYTHONPATH=<clone>` and
`SELDON_PRIMARY_CHECKOUT=<clone>`, as SEL-169's `seeds.py` runs its seeded suites (the gate's own line puts the tree
first on PYTHONPATH, SEL-147). Seeds are switched by SEL-169's switch FILES (`seeds.yaml: switch_dir`), so a child with
a scrubbed environment sees them; the clone must have had `seeds.py apply` run in it.

Checkpoint (CLAUDE.md section 15): the unit is one (label, seed set) run; its junit file is written by pytest at the
end of the run and its outcome line is appended to `<out dir>/runs.jsonl`. A unit whose line is in runs.jsonl is not
run again; re-running the same command resumes. Four units, a few minutes each, no model call.
"""
from __future__ import annotations

import gzip
import json
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEL169_TOOLS = HERE.parents[1] / "sel163" / "tools"
REACHES = HERE.parents[1] / "sel163" / "data" / "reaches.json.gz"
#: S13-S16 together was the plan written before the first run. It turned every file red before the fix: each of the 51
#: makes its scaffold's commits from pytest itself (`make_project`), so the seeded git hooks (S13-S15) run in a process
#: that has the tree, whatever the session's children do. S16 (`stop_gate_command`) and S17 (`tool_gate_command`) are
#: the seeds of SEL-169's 22 that the 51 reach through a session's hook lines, so they are run alone (added after the
#: first two runs; the first two are kept as they ended).
SEED_SETS = {"none": [], "S13-S16": ["S13", "S14", "S15", "S16"], "S16": ["S16"], "S17": ["S17"]}
WORKERS = "6"

sys.path.insert(0, str(SEL169_TOOLS))
import seeds as SEEDS  # noqa: E402  (SEL-169's seed switch, reused unchanged)


def the_51() -> list[str]:
    rows = json.load(gzip.open(REACHES))
    return sorted(t for t, v in rows.items() if v.get("primary_files"))


def done(out: Path) -> set:
    f = out / "runs.jsonl"
    if not f.exists():
        return set()
    return {(r["label"], r["seeds"]) for r in (json.loads(x) for x in f.read_text().splitlines() if x.strip())}


def outcomes(junit: Path) -> dict:
    """test file -> 'fail' if any case failed or errored, else 'pass' (files with no case are absent)."""
    out: dict = {}
    for tc in ET.parse(junit).getroot().iter("testcase"):
        parts = (tc.get("classname") or tc.get("name", "")).split(".")
        mod = next((i for i, p in enumerate(parts) if p.startswith("test_")), None)
        if mod is None:
            continue
        name = "/".join(parts[:mod + 1]) + ".py"
        bad = any(c.tag in ("failure", "error") for c in tc)
        out[name] = "fail" if bad or out.get(name) == "fail" else "pass"
    return out


def run(clone: Path, label: str, out: Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    files = the_51()
    have = done(out)
    for sname, ids in SEED_SETS.items():
        if (label, sname) in have:
            print(f"skip {label}/{sname}: in runs.jsonl", flush=True)
            continue
        junit = out / f"{label}__{sname}.xml"
        SEEDS.switch(ids)
        t0 = time.monotonic()
        print(f"start {label}/{sname}: {len(files)} files", flush=True)
        try:
            cmd = [sys.executable, "-m", "dotenv", "-f", ".env", "run", "--", sys.executable, "-m", "pytest", *files,
                   "-q", "-p", "no:cacheprovider", "-n", WORKERS, f"--junitxml={junit}"]
            env = {**os.environ, "PYTHONPATH": str(clone), "SELDON_PRIMARY_CHECKOUT": str(clone)}
            with (out / f"{label}__{sname}.log").open("w") as log:
                rc = subprocess.run(cmd, cwd=clone, env=env, stdout=log, stderr=subprocess.STDOUT).returncode
        finally:
            SEEDS.switch([])
        oc = outcomes(junit) if junit.exists() else {}
        row = {"label": label, "seeds": sname, "rc": rc, "seconds": round(time.monotonic() - t0, 1),
               "files": len(files), "failed": sorted(f for f, o in oc.items() if o == "fail"),
               "missing": sorted(set(files) - set(oc))}
        with (out / "runs.jsonl").open("a") as fh:
            fh.write(json.dumps(row) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        print(f"end {label}/{sname}: rc={rc} failed={len(row['failed'])} in {row['seconds']}s", flush=True)
    return 0


def table(out: Path, md: Path) -> int:
    rows = [json.loads(x) for x in (out / "runs.jsonl").read_text().splitlines() if x.strip()]
    runs = {(r["label"], r["seeds"]): set(r["failed"]) for r in rows}
    cols = [(label, s) for s in SEED_SETS for label in ("before", "after") if (label, s) in runs]
    files = the_51()
    lines = ["| test file | " + " | ".join(f"{a} / {s}" for a, s in cols) + " |",
             "|---|" + "---|" * len(cols)]
    for f in files:
        lines.append(f"| `{f}` | " + " | ".join("red" if f in runs[k] else "green" for k in cols) + " |")
    summary = []
    for k in cols:
        summary.append(f"- {k[0]} / {k[1]}: {len(runs[k])} of {len(files)} files red")
    for s in SEED_SETS:
        if s != "none" and ("before", s) in runs and ("after", s) in runs:
            b, a = runs[("before", s)], runs[("after", s)]
            summary.append(f"- {s}: green before, red after: {len(a - b)}; red before, green after: {len(b - a)} "
                           f"{sorted(b - a)}")
    if ("before", "none") in runs and ("after", "none") in runs:
        b, a = runs[("before", "none")], runs[("after", "none")]
        summary.append(f"- no seed: red after only: {sorted(a - b)}; red before only: {sorted(b - a)}")
    md.write_text("\n".join(summary) + "\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(summary))
    return 0


def confirm(clone: Path, out: Path, seed: str) -> int:
    """SEL-169's attribution rule for a failure that does not name its seed (the seed raised in a grandchild, so the
    test saw only what followed from it): re-run each file that went green before -> red after under `seed`, with
    `seed` alone on and then with nothing on, one pytest per file. One line per (file, state) in confirm.jsonl;
    a done line is not run again."""
    rows = [json.loads(x) for x in (out / "runs.jsonl").read_text().splitlines() if x.strip()]
    runs = {(r["label"], r["seeds"]): set(r["failed"]) for r in rows}
    files = sorted(runs[("after", seed)] - runs[("before", seed)])
    ck = out / "confirm.jsonl"
    done_keys = {(r["file"], r["state"]) for r in (json.loads(x) for x in (ck.read_text().splitlines()
                                                                         if ck.exists() else []) if x.strip())}
    for state, ids in ((seed, [seed]), ("none", [])):
        for f in files:
            if (f, state) in done_keys:
                continue
            SEEDS.switch(ids)
            try:
                cmd = [sys.executable, "-m", "dotenv", "-f", ".env", "run", "--", sys.executable, "-m", "pytest", f,
                       "-q", "-p", "no:cacheprovider", "-p", "no:randomly"]
                env = {**os.environ, "PYTHONPATH": str(clone), "SELDON_PRIMARY_CHECKOUT": str(clone)}
                r = subprocess.run(cmd, cwd=clone, env=env, capture_output=True, text=True)
            finally:
                SEEDS.switch([])
            tail = (r.stdout.strip().splitlines() or [""])[-1]
            with ck.open("a") as fh:
                fh.write(json.dumps({"file": f, "state": state, "rc": r.returncode, "summary": tail}) + "\n")
                fh.flush()
                os.fsync(fh.fileno())
            print(f"{state:5} rc={r.returncode} {f}: {tail}", flush=True)
    return 0


if __name__ == "__main__":
    if sys.argv[1] == "confirm":
        sys.exit(confirm(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve(), sys.argv[4]))
    if sys.argv[1] == "run":
        sys.exit(run(Path(sys.argv[2]).resolve(), sys.argv[3], Path(sys.argv[4]).resolve()))
    if sys.argv[1] == "table":
        sys.exit(table(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()))
    sys.exit("usage: experiment.py run <clone> <label> <out> | table <out> <out.md>")
