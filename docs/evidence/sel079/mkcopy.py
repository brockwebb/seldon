"""SEL-079: make an instrumented copy of the seldon tree at a revision.

usage: python mkcopy.py <rev> <dest> [--plain]
Extracts `git archive <rev>` into <dest>, then (unless --plain) applies the observation-only instrumentation:
- the supervisor prints a timestamped line at each merge attempt's outcome and at each step after the fast-forward,
  and when it releases its worktree lease;
- the test's `_wait_settled` keeps observing past its 90 s deadline (up to 300 s more) and prints each lease body,
  whether its holder is alive, and when it finally settled; every call appends its settle time to $SEL079_TIMING.
The failure condition is unchanged: a run fails iff the condition was false at the test's own deadline.
- SEL079_UNTRACKED=1 makes `make_project` default to an untracked store (the tracked-against-untracked experiment).
"""
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(os.environ.get("SEL079_REPO", ".")).resolve()   # the seldon checkout to archive from
rev, dest = sys.argv[1], Path(sys.argv[2])
plain = "--plain" in sys.argv
dest.mkdir(parents=True, exist_ok=False)
arch = subprocess.run(["git", "archive", rev], cwd=REPO, capture_output=True, check=True).stdout
subprocess.run(["tar", "-x", "-C", str(dest)], input=arch, check=True)
(dest / "REV").write_text(subprocess.run(["git", "rev-parse", rev], cwd=REPO, capture_output=True, text=True,
                                         check=True).stdout)
if plain:
    sys.exit(0)


def patch(rel, old, new, count=1):
    path = dest / rel
    text = path.read_text()
    n = text.count(old)
    if n != count:
        raise SystemExit(f"{rel}: expected {count} of {old[:60]!r}, found {n}")
    path.write_text(text.replace(old, new))


DW = "seldon/commands/dispatch_worktree.py"
T = "    click.echo(f'T {__import__(\"time\").time():.3f} {__import__(\"os\").getpid()} "
# per-attempt outcomes
patch(DW, """                if not set(arrived) <= housekeeping:
                    last = ("main_kept_moving", [], {"attempts": attempt})
""", """                if not set(arrived) <= housekeeping:
                    last = ("main_kept_moving", [], {"attempts": attempt})
""" + "    " * 5 + T.strip() + """ attempt {attempt}: main_kept_moving arrived={sorted(arrived)}')
""")
patch(DW, """                last = ("ff_refused", WT.files_named(said), {"attempts": attempt, "stderr": said[-500:]})
""", """                last = ("ff_refused", WT.files_named(said), {"attempts": attempt, "stderr": said[-500:]})
""" + "    " * 4 + T.strip() + """ attempt {attempt}: ff_refused {said[-200:]!r}')
""")
patch(DW, """        with lease_cm(), EV.store_lock(project_dir / S._store_rel(config)) as release:""" if "store_lock" in (dest / DW).read_text() else """        with lease_cm():
            # What a pass would commit first""",
      ("""        click.echo(f'T {__import__("time").time():.3f} {__import__("os").getpid()} attempt {attempt}: lease wanted')
""" + ("""        with lease_cm(), EV.store_lock(project_dir / S._store_rel(config)) as release:
            click.echo(f'T {__import__("time").time():.3f} {__import__("os").getpid()} attempt {attempt}: lease and store lock held')"""
       if "store_lock" in (dest / DW).read_text() else """        with lease_cm():
            click.echo(f'T {__import__("time").time():.3f} {__import__("os").getpid()} attempt {attempt}: lease held')
            # What a pass would commit first""")))
# steps after the fast-forward
for before, label in (("    state = S._state_of(driver, database, task_id)\n    # SEL-013R", "finish_merged start"),
                      ("    # RECALL-001 Part B: the dispatcher completes", "completed walked"),
                      ("    pushes = push_named_repos(project_dir, session_id, cfg, finish, name)\n", "push_named_repos"),
                      ("    S._notify(project_dir, session_id, cfg, done, name,\n              outcome=BREAKER_MERGED",
                       "notify"),
                      ("    # FRICTION-002 Part B: the merged task's worktree is removed by the sweep, which keeps the branch.\n    sweep(",
                       "sweep")):
    patch(DW, before, T + label + "')\n" + before)
patch(DW, """    sweep(project_dir, session_id)
    S._record_and_push(project_dir, config, cfg)


def file_return_at_merge""", """    sweep(project_dir, session_id)
""" + T + """record_and_push')
    S._record_and_push(project_dir, config, cfg)
""" + T + """finish_merged end')


def file_return_at_merge""")
patch(DW, """        finally:
            lease.__exit__(None, None, None)
    finally:
        driver.close()""", """        finally:
""" + "        " + T + """worktree lease releasing')
            lease.__exit__(None, None, None)
""" + "        " + T + """worktree lease released')
    finally:
        driver.close()""")
DS = "seldon/commands/dispatch.py"
patch(DS, """def _record_and_push(project_dir, config, cfg) -> None:
    _record_own_lines(project_dir, config, cfg)
    _push(project_dir, cfg)""", """def _record_and_push(project_dir, config, cfg) -> None:
""" + T + """record start')
    _record_own_lines(project_dir, config, cfg)
""" + T + """record done, push start')
    _push(project_dir, cfg)
""" + T + """push done')""")

if "--seldon-only" in sys.argv:
    print("instrumented (seldon only)", dest)
    sys.exit(0)
# the test's wait: observe past the deadline; record settle time
TP = "tests/test_dispatch_parallel.py"
patch(TP, '''def _wait_settled(p, driver, names, timeout=90):
    try:
        _wait(lambda: _settled(p, driver, names), f"{names} to settle", timeout)
    except AssertionError:
        logs = "\\n".join(f"--- {n}\\n{_supervisor_log(p, n)}" for n in names)
        raise AssertionError(f"timed out; states {task_states(driver)}\\n{logs}")''', '''def _sel079_record(line):
    out = os.environ.get("SEL079_TIMING")
    if out:
        with open(out, "a") as fh:
            fh.write(line + "\\n")


def _wait_settled(p, driver, names, timeout=90):
    t0 = time.monotonic()
    node = os.environ.get("PYTEST_CURRENT_TEST", "?").split(" ")[0]
    try:
        _wait(lambda: _settled(p, driver, names), f"{names} to settle", timeout)
        _sel079_record(f"{node} {names} settled {time.monotonic() - t0:.1f}")
    except AssertionError:
        at_deadline = {k: {"held": v["held"], "alive": v["alive"], "body": v["body"]} for k, v in _leases(p).items()}
        states_at = task_states(driver)
        late = None
        extra_deadline = time.monotonic() + 300
        while time.monotonic() < extra_deadline:
            if _settled(p, driver, names):
                late = time.monotonic() - t0
                break
            time.sleep(0.25)
        after = {k: {"held": v["held"], "alive": v["alive"], "body": v["body"]} for k, v in _leases(p).items()}
        _sel079_record(f"{node} {names} TIMEOUT settled_late={late if late is None else round(late, 1)}")
        logs = "\\n".join(f"--- {n}\\n{_supervisor_log(p, n)}" for n in names)
        raise AssertionError(f"timed out; states {states_at}\\nSEL079 deadline at {t0 + timeout:.3f} mono, wall "
                             f"{time.time() - (time.monotonic() - t0 - timeout):.3f}; settled late after "
                             f"{late} s\\nleases at deadline {json.dumps(at_deadline, indent=1)}\\n"
                             f"leases after {json.dumps(after, indent=1)}\\n{logs}")''')
# untracked store switch
SC = "tests/dispatch_scaffold.py"
patch(SC, "                 track_store: bool = True, union_store: bool = True) -> Path:",
      "                 track_store: bool | None = None, union_store: bool = True) -> Path:\n"
      "    if track_store is None:\n"
      "        track_store = os.environ.get(\"SEL079_UNTRACKED\") != \"1\"")
# untracked: a session's event goes to the primary's store (FRICTION-001), never into its commit
patch(SC, """if spec.get("append_event"):
    from seldon.core.events import append_event, make_event
    append_event(cwd, make_event("note_recorded", "cc", "accepted", {{"stem": stem}}))""",
      """if spec.get("append_event"):
    from seldon.core.events import append_event, make_event
    _where = Path(os.environ["SELDON_PRIMARY_CHECKOUT"]) if os.environ.get("SEL079_UNTRACKED") == "1" else cwd
    append_event(_where, make_event("note_recorded", "cc", "accepted", {{"stem": stem}}))""")
patch(SC, """    if spec.get("append_event") or spec.get("complete"):
        paths.append("seldon_events.jsonl")""", """    if (spec.get("append_event") or spec.get("complete")) and os.environ.get("SEL079_UNTRACKED") != "1":
        paths.append("seldon_events.jsonl")""")
# untracked: the union test reads the primary's store (not main's commit), as an untracked store is read
patch(TP, """    store = _show(p, "main", "seldon_events.jsonl")
    lines""", """    store = (_show(p, "main", "seldon_events.jsonl") if os.environ.get("SEL079_UNTRACKED") != "1"
             else (p / "seldon_events.jsonl").read_text())
    lines""")
print("instrumented", dest)
