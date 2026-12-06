"""SEL-169 Part A step 4: seeded code changes, judged by the whole suite, against the reach table and testmon.

Subcommands (all paths absolute):
  apply <clone>                       write every seed of seeds.yaml into <clone> (switched off) and commit it there
  run <clone> <ids,..|group> <junit>  switch the seeds on, run the whole suite (-n 6) with a junit, switch them off
  select <checkpoint.jsonl> <out>     the reach table's selection for each seed
  tmselect <tm clone> <tm python> <out>  testmon's selection for each seed (seed edited in, collected, reverted)
  judge <clone> <out> <select> <junit>...  failures per seed; re-run each unselected failing file with that seed alone

Method (written before the first seeded run; FAC-312's and SEL-055's protocol, made to survive grandchildren):
- a seed is switched by a FILE (`switch_dir/<id>`), so a child with a scrubbed environment sees it;
- the whole suite is run with a group of seeds on at once (one run per group; seeds that break hundreds of tests are
  grouped apart from narrow ones so they do not mask them);
- a failing test file belongs to seed s when it fails with s on. Attribution: the failure text names
  `SEL169_SEED_<id>`; a file whose text names no seed of its run is re-run with each seed of the run alone;
- a MISS is (s, file) where the file fails with s alone on, passes with no seed on, and the selection for s left it out.
  Every candidate miss (a failing file outside s's selection, attributed to s or to no seed) is re-run with s alone,
  then with nothing on, before it is counted;
- a seed that breaks no test anywhere is VOID: it says nothing about the selection either way.
Checkpoint: each re-run is one JSON line in `<out>.reruns.jsonl` keyed (seed, file, state); re-running `judge` skips
done keys.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reach_index as RI  # noqa: E402

SPEC = yaml.safe_load((HERE / "seeds.yaml").read_text(encoding="utf-8"))
SW = Path(SPEC["switch_dir"])
SEEDS = {s["id"]: s for s in SPEC["seeds"]}
GROUPS = {
    # Seeds expected to break many files (every scaffold commit, every stub launch) run apart from the narrow ones.
    "broad": ["S13", "S14", "S15", "S16", "S17", "S21", "S22"],
}
GROUPS["narrow"] = [i for i in SEEDS if i not in GROUPS["broad"]]
MARK = re.compile(r"SEL169_SEED_(S\d\d)")


def guard(sid: str) -> str:
    return (f'if __import__("os").path.exists("{SW}/{sid}"):  # SEL-169 seed\n'
            f'    raise RuntimeError("SEL169_SEED_{sid}")\n')


def apply(clone: Path) -> None:
    for s in SPEC["seeds"]:
        _apply_one(clone, s)   # each re-parses the file, so seeds in one file do not shift each other
    subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "commit", "-qam", "SEL-169 seeds (switched off)"],
                   cwd=clone, check=True)


def switch(ids: list[str]) -> None:
    SW.mkdir(parents=True, exist_ok=True)
    for f in SW.iterdir():
        f.unlink()
    for i in ids:
        (SW / i).write_text("on\n")


def ids_of(arg: str) -> list[str]:
    return GROUPS[arg] if arg in GROUPS else arg.split(",")


def env_for(clone: Path) -> dict:
    return {**os.environ, "PYTHONPATH": str(clone), "SELDON_PRIMARY_CHECKOUT": str(clone)}


def pytest(clone: Path, targets: list[str], junit: Path, extra=()) -> int:
    cmd = [sys.executable, "-m", "dotenv", "-f", ".env", "run", "--", sys.executable, "-m", "pytest", *targets, "-q",
           "-p", "no:cacheprovider", f"--junitxml={junit}", *extra]
    return subprocess.run(cmd, cwd=clone, env=env_for(clone), stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode


def failures(junit: Path) -> dict[str, str]:
    """test file -> concatenated failure text of its failing cases."""
    out: dict[str, str] = {}
    root = ET.parse(junit).getroot()
    for tc in root.iter("testcase"):
        bad = [c for c in tc if c.tag in ("failure", "error")]
        if not bad:
            continue
        # A collection error has an empty classname and the module in `name` (`tests.test_x`).
        parts = (tc.get("classname") or tc.get("name", "")).split(".")
        mod = next((i for i, p in enumerate(parts) if p.startswith("test_")), None)
        name = "/".join(parts[:mod + 1]) + ".py" if mod is not None else tc.get("file", "?")
        text = " ".join((c.get("message") or "") + (c.text or "") for c in tc)
        for c in tc:
            if c.tag in ("system-out", "system-err"):
                text += c.text or ""
        out[name] = out.get(name, "") + text
    return out


def select(ckpt: Path, out: Path) -> None:
    table = RI.load_table(ckpt)
    res = {}
    for sid, s in SEEDS.items():
        q = "<module>" if s["kind"] == "constant" else s["function"]
        if s["path"] not in table["files"]:
            res[sid] = {"selected": [], "unseen": True}
            continue
        # The seed line sits in the function's body: its qualname is the innermost function of that name in the file.
        quals = {k[1] for k in table["by_func"] if k[0] == s["path"] and (k[1] == q or k[1].endswith("." + q))} or {q}
        sel, wide = RI.select_for_quals(table, s["path"], quals)
        res[sid] = {"selected": sorted(sel), "quals": sorted(quals), "wide": wide, "unseen": False}
    json.dump(res, out.open("w"), indent=1)
    print({k: len(v["selected"]) for k, v in res.items()})


def tmselect(clone: Path, py: str, out: Path) -> None:
    res = json.loads(out.read_text()) if out.exists() else {}
    for sid, s in SEEDS.items():
        if sid in res:
            continue
        f = clone / s["path"]
        orig = f.read_text(encoding="utf-8")
        try:
            # The same edit as in the seeded clone: testmon sees a changed function body, whatever the switch.
            _apply_one(clone, s)
            r = subprocess.run([py, "-m", "dotenv", "-f", ".env", "run", "--", py, "-m", "pytest", "tests/", "-q",
                                "--testmon-nocollect", "--testmon", "--collect-only", "-p", "no:randomly",
                                "-p", "no:cacheprovider"],
                               cwd=clone, env=env_for(clone), capture_output=True, text=True, timeout=3600)
            selected = sorted({ln.split("::", 1)[0] for ln in r.stdout.splitlines() if "::" in ln})
            res[sid] = {"selected": selected, "exit": r.returncode}
        finally:
            f.write_text(orig, encoding="utf-8")
        out.write_text(json.dumps(res, indent=1))
        print(sid, len(res[sid]["selected"]), flush=True)


def _apply_one(clone: Path, s: dict) -> None:
    import ast
    f = clone / s["path"]
    lines = f.read_text(encoding="utf-8").splitlines(keepends=True)
    tree = ast.parse("".join(lines))
    if s["kind"] == "constant":
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == s["name"] for t in node.targets):
                i = node.lineno - 1
                lhs, rhs = lines[i].split("=", 1)
                lines[i] = (f'{lhs}= ({s["bad"]}) if __import__("os").path.exists("{SW}/{s["id"]}") '
                            f'else ({rhs.strip()})  # SEL-169 seed\n')
                break
        else:
            raise SystemExit(f"{s['id']}: constant {s['name']} not found in {s['path']}")
    else:
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == s["function"]:
                body0 = node.body[0]
                if (isinstance(body0, ast.Expr) and isinstance(getattr(body0, "value", None), ast.Constant)
                        and isinstance(body0.value.value, str) and len(node.body) > 1):
                    body0 = node.body[1]
                indent = re.match(r"\s*", lines[body0.lineno - 1]).group(0)
                lines.insert(body0.lineno - 1, "".join(indent + ln + "\n" for ln in guard(s["id"]).splitlines()))
                break
        else:
            raise SystemExit(f"{s['id']}: function {s['function']} not found in {s['path']}")
    f.write_text("".join(lines), encoding="utf-8")


def judge(clone: Path, out: Path, sel_path: Path, junits: list[tuple[str, Path]]) -> None:
    sel = json.loads(sel_path.read_text())
    done_path = Path(str(out) + ".reruns.jsonl")
    done = {}
    if done_path.exists():
        for ln in done_path.read_text().splitlines():
            try:
                r = json.loads(ln)
                who = r["seed"]
                # Rows written before the key was stored whole named the seed being judged; normalise them.
                # Rows carrying "whole" store the key as it was; a group of one seed has no "+" and must stay itself.
                if r.get("whole"):
                    pass
                elif r["state"] == "none":
                    who = "-"
                elif r["state"] == "all" and "+" not in who:
                    who = "+".join(next(g for g in GROUPS.values() if who in g))
                done[(who, r["file"], r["state"])] = r["rc"]
            except (json.JSONDecodeError, KeyError):
                continue

    def rerun(sid: str, file: str, state: str, group: list[str] | None = None) -> int:
        # "nothing on" is one run per file whatever the seed; "all on" one run per file and group.
        key = ("-" if state == "none" else ("+".join(group) if state == "all" else sid), file, state)
        if key not in done:
            switch([sid] if state == "seed" else (group or []) if state == "all" else [])
            j = clone.parent / "rerun.junit.xml"
            rc = pytest(clone, [file], j)
            switch([])
            done[key] = rc
            with done_path.open("a") as fh:
                fh.write(json.dumps({"seed": key[0], "file": file, "state": state, "rc": rc, "whole": True}) + "\n")
                fh.flush()
                os.fsync(fh.fileno())
        return done[key]

    report = {}
    for group, junit in junits:
        ids = ids_of(group)
        fails = failures(junit)
        for sid in ids:
            s_sel = set(sel[sid]["selected"])
            attributed = {f for f, t in fails.items() if sid in MARK.findall(t)}
            # A file whose failure names no seed of its run is first run with nothing on: if it fails then, it is a
            # baseline failure (main's own, or flaky) for every seed, and is not run once per seed.
            # One passing in the full run's place (nothing on) and again with every seed of the group on is a failure of
            # the full run alone (load, order): no seed breaks it, so it is not run once per seed.
            unattributed = {f for f, t in fails.items() if not (set(MARK.findall(t)) & set(ids))
                            and rerun(sid, f, "none") == 0 and rerun(sid, f, "all", ids) != 0}
            baseline = sorted(f for f, t in fails.items() if not (set(MARK.findall(t)) & set(ids))
                              and done.get(("-", f, "none")) != 0)
            run_only = sorted(f for f, t in fails.items() if not (set(MARK.findall(t)) & set(ids))
                              and done.get(("-", f, "none")) == 0 and f not in unattributed)
            caught_by_text = sorted(attributed & s_sel)
            candidates = sorted((attributed | unattributed) - s_sel)
            misses, flaky, not_s = [], [], []
            for f in candidates:
                if rerun(sid, f, "seed") == 0:
                    not_s.append(f)          # passes with s alone on: not s's failure
                elif rerun(sid, f, "none") != 0:
                    flaky.append(f)          # fails with nothing on: not a seed's failure
                else:
                    misses.append(f)
            report[sid] = {"group": group, "kind": SEEDS[sid]["kind"], "path": SEEDS[sid]["path"],
                           "selected": len(s_sel), "failing_by_text": sorted(attributed),
                           "caught": caught_by_text, "misses": misses, "baseline_failures": flaky,
                           "not_this_seed": not_s, "void": not attributed and not misses,
                           "baseline_unattributed": baseline, "failed_in_the_full_run_only": run_only,
                           "unattributed_in_run": sorted(unattributed)}
            print(sid, "fail", len(attributed), "caught", len(caught_by_text), "miss", len(misses), flush=True)
    out.write_text(json.dumps(report, indent=1))


def main() -> int:
    cmd = sys.argv[1]
    if cmd == "apply":
        apply(Path(sys.argv[2]))
    elif cmd == "run":
        clone, ids, junit = Path(sys.argv[2]), ids_of(sys.argv[3]), Path(sys.argv[4])
        switch(ids)
        try:
            rc = pytest(clone, ["tests/"], junit, extra=("-n", "6"))
        finally:
            switch([])
        print("EXIT", rc)
    elif cmd == "select":
        select(Path(sys.argv[2]), Path(sys.argv[3]))
    elif cmd == "tmselect":
        tmselect(Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
    elif cmd == "judge":
        rest = sys.argv[5:]
        judge(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]),
              [(rest[i], Path(rest[i + 1])) for i in range(0, len(rest), 2)])
    return 0


if __name__ == "__main__":
    sys.exit(main())
