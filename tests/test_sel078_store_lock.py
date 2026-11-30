"""SEL-078: no append lands in the event store between the merge round's journal commit and its fast-forward.

`cc_tasks/2026-11-30_SEL-078_the_parallel_union_merge_test_stops_failing_under_load_so_finished_work_is_not_kept_off_main_by_it.md`.
`tests/test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid` failed 11 of 16 runs under load on
main: task `a`'s rounds were refused the fast-forward because a line the other task's supervisor appended to the
primary's store (its `dispatch_worktree_named`, its gate's `gate_run`) landed after the round had committed the store,
and the third round then met b's merge (`main_kept_moving`). AD-034-R43: every append to the store and the round's
commit-to-fast-forward window take one lock (`events.store_lock`).

The race is made deterministic here, not waited for: a `post-commit` hook in the scratch project appends from another
process inside the window, as the parallel supervisor did. Real git, a real detached supervisor, the per-process
scratch Neo4j database, zero model calls, no network.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from seldon.core import events as EV
from tests.dispatch_scaffold import SELDON_REPO, add_task, git, register, write_stub
from tests.test_dispatch_parallel import (  # noqa: F401  (fixtures and helpers of the same scaffold)
    NONEXCL, _finished, _no_api_key, _once, _parallel_opted_in, _project, _show, _wait_settled, dc,
)

#: How long a test waits for a condition that must come true (another process's start, its append landing after a
#: release). A ceiling, not a window: a met condition ends the wait at once.
CEILING_S = 60
#: How long a test watches for an append that must NOT land while the store is held. The fixed code holds it for as
#: long as the test does, so this is not a race on the fixed path; on code without the lock the append lands in
#: milliseconds once its process has said it started, which is what makes the test fail there.
HELD_WATCH_S = 3
#: The post-commit hook's wait for its appender, in tenths of a second. Without the lock the appender lands inside the
#: window well within it; with the lock it waits until the fast-forward, so the hook gives up and the commit goes on.
HOOK_TICKS = 100

APPENDER = """\
import sys
from pathlib import Path
sys.path.insert(0, {repo!r})
from seldon.core.events import append_event, make_event
Path(sys.argv[2] + ".started").write_text("started")
append_event(Path(sys.argv[1]), make_event("note_recorded", "desktop", "accepted", {{"stem": sys.argv[3]}}))
Path(sys.argv[2]).write_text("done")
"""


def _appender(tmp_path: Path) -> Path:
    script = tmp_path / "appender.py"
    script.write_text(APPENDER.format(repo=str(SELDON_REPO)))
    return script


def _start_appender(tmp_path: Path, project: Path, stem: str) -> tuple[subprocess.Popen, Path]:
    done = tmp_path / f"{stem}.done"
    proc = subprocess.Popen([sys.executable, str(_appender(tmp_path)), str(project), str(done), stem])
    return proc, done


def _wait_for(pred, what, ceiling=CEILING_S):
    deadline = time.monotonic() + ceiling
    while time.monotonic() < deadline:
        if pred():
            return
        time.sleep(0.05)
    raise AssertionError(f"timed out after {ceiling}s waiting for {what}")


def _stems(path: Path) -> list:
    return [json.loads(x)["payload"].get("stem") for x in path.read_text().splitlines() if x.strip()]


# ======================================================================== the lock itself

def test_an_append_waits_while_the_store_is_held_and_lands_after_the_holders_own(tmp_path):
    """Another process's append waits for the holder; the holder's own append does not wait on itself."""
    store = tmp_path / EV.EVENTS_FILENAME
    store.write_text("")
    with EV.store_lock(store):
        proc, done = _start_appender(tmp_path, tmp_path, "other")
        _wait_for(lambda: Path(f"{done}.started").exists(), "the appender to start")
        EV.append_event(tmp_path, EV.make_event("note_recorded", "dispatcher", "accepted", {"stem": "holder"}))
        time.sleep(HELD_WATCH_S)
        assert not done.exists() and _stems(store) == ["holder"], "an append landed while the store was held"
    assert proc.wait(timeout=CEILING_S) == 0
    assert _stems(store) == ["holder", "other"]


def test_an_append_waiting_on_a_file_that_is_replaced_writes_to_the_new_file(tmp_path):
    """git's fast-forward writes the store as a new file. An append that waited on the old one must not write to the
    unlinked inode, where the line would be lost."""
    store = tmp_path / EV.EVENTS_FILENAME
    store.write_text("")
    with EV.store_lock(store):
        proc, done = _start_appender(tmp_path, tmp_path, "waiter")
        _wait_for(lambda: Path(f"{done}.started").exists(), "the appender to start")
        time.sleep(HELD_WATCH_S)
        fresh = tmp_path / "fresh.jsonl"
        fresh.write_text(json.dumps({"payload": {"stem": "from-main"}}) + "\n")
        os.replace(fresh, store)   # as a checkout does: a new inode at the same path
    assert proc.wait(timeout=CEILING_S) == 0
    assert _stems(store) == ["from-main", "waiter"]


def test_release_ends_the_hold_early_and_is_idempotent(tmp_path):
    store = tmp_path / EV.EVENTS_FILENAME
    store.write_text("")
    with EV.store_lock(store) as release:
        release()
        proc, done = _start_appender(tmp_path, tmp_path, "after-release")
        assert proc.wait(timeout=CEILING_S) == 0
        release()
    assert _stems(store) == ["after-release"]
    assert EV._HELD == {}


# ======================================================================== the merge round

POST_COMMIT = """\
#!/bin/sh
# SEL-078: once task a's session has ended, the first commit in the primary checkout is the merge round's journal
# commit. Append to the store from another process right then, as the parallel supervisor did, and wait for it.
[ "$(git rev-parse --show-toplevel)" = "{top}" ] || exit 0
grep -q '^a end ' "{marks}" 2>/dev/null || exit 0
mkdir "{fired}" 2>/dev/null || exit 0
git log -1 --format=%s > "{fired}/subject"
"{python}" "{appender}" "{top}" "{done}" desktop-during-merge >/dev/null 2>&1 &
i=0
while [ ! -e "{done}" ] && [ $i -lt {ticks} ]; do sleep 0.1; i=$((i+1)); done
exit 0
"""


@pytest.mark.usefixtures("neo4j_available")
def test_an_append_inside_the_merge_window_does_not_refuse_the_fast_forward(tmp_path, neo4j_driver, clean_test_db,
                                                                            dc):
    """With one merge attempt, a line another process appends to the primary's store right after the round's journal
    commit must not cost the round: before SEL-078 git refused the fast-forward (`ff_refused`) because the store was
    modified and the branch had appended to it too."""
    p = _project(tmp_path, merge_attempts=1)
    top = os.path.realpath(p)
    marks, fired, done = tmp_path / "marks.txt", tmp_path / "fired", tmp_path / "desktop.done"
    hook = p / ".githooks" / "post-commit"
    hook.write_text(POST_COMMIT.format(top=top, marks=marks, fired=fired, python=sys.executable,
                                       appender=_appender(tmp_path), done=done, ticks=HOOK_TICKS))
    hook.chmod(0o755)
    git(p, "add", ".githooks/post-commit")
    git(p, "commit", "-q", "-m", "post-commit hook")
    git(p, "push", "-q")
    add_task(p, "a", NONEXCL.format(touches="out/a/"))
    write_stub(p, {"a": {"append_event": True, "mark": str(marks)}})
    register(p, neo4j_driver, dc, "a", "2026-11-30T00:00:01Z")

    assert _once(p).count("launching") == 1
    _wait_settled(p, neo4j_driver, ["a"])
    _wait_for(done.exists, "the appender's line to land")

    assert (fired / "subject").read_text().startswith("record:"), "the hook fired on the round's journal commit"
    fin = _finished(p, "a")[-1]
    assert fin["outcome"] == "merged" and fin["merge"]["attempts"] == 1, fin.get("merge")
    notes = [e["payload"]["stem"] for e in EV.read_events(p) if e["event_type"] == "note_recorded"]
    assert sorted(notes) == ["a", "desktop-during-merge"], "each append once, none lost"
    assert _show(p, "main", "cc_tasks/a_RESULT.md")
