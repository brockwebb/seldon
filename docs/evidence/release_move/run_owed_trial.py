"""SEL-305: run the release trial one consumer owes, and nothing else, as main's child runs it (AD-037-R34, AD-034-R72).

Run from the consumer's root under the current release's own code (`run.sh` sets PYTHONPATH and the environment):

    python -P <this file>

It is `seldon.commands.dispatch_main_run.run_child` without its first stage (main's whole run, which this task was not
asked for): the same `main_run.lock`, the same wait for the machine's slot, the same stop files, and the same
`_release_trial`, which calls `trial_if_due`. The link is moved by `trial_if_due` on a pass and by nothing here.
"""
import os
import sys

from seldon import release as REL
from seldon.commands import dispatch as S
from seldon.commands import dispatch_gate as GATE
from seldon.commands import dispatch_main_run as MAIN
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP

LOCK_WAIT_S = 60.0      # as `run_child` waits
LOCK_POLL_S = 0.05


def main() -> int:
    running, current = REL.running(), REL.current(REL.home())
    if running is None or running["sha"] != current.name:
        print(f"refused: this process runs {running and running['sha']}, the current release is {current.name}")
        return 2
    project_dir, config, driver, _database, _domain, session_id = S._open_project()
    driver.close()                                      # the trial reads and writes the event store only
    cfg = D.load_dispatch_config(project_dir, config)
    os.nice(cfg[GP.CONFIG_KEY]["main_nice"])
    due = S.release_trial_due(project_dir)
    print(f"{project_dir.name}: running {running['sha'][:12]}; due: {due}", flush=True)
    if due is None:
        return 0
    lease = D.acquire_waiting(GATE.main_run_path(project_dir, cfg), LOCK_WAIT_S, LOCK_POLL_S, extra=S._release_fields())
    try:
        GATE.mark_main_run(project_dir, cfg, phase=MAIN.PHASE_WAITING)
        with MAIN.machine_slot(project_dir) as waited:
            why = MAIN._stopped(project_dir, cfg)
            if why:
                print(f"not started: {why}")
                return 3
            out = S._release_trial(project_dir, session_id, cfg, extra={"slot_wait_s": waited})
    finally:
        lease.__exit__(None, None, None)
    print(f"trial record: {out}", flush=True)
    return 0 if out and out["outcome"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
