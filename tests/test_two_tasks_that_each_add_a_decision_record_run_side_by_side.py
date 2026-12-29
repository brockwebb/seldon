"""SEL-359 (AD-034-R80, AD-033-R17): two tasks that each add a decision record run side by side.

The planner held two tasks apart when both declared the register's `pending/` directory, where each writes only new
files whose names carry their content hash. That wait had a second effect nobody gave it: it kept two sessions from
taking one id. So a new record's id is refused at the write when another open worktree or main already holds it, and
then the wait goes. ADDENDUM 01: a numbering whose commit met git's lock waits for it, and the next pass finishes one
that still failed.
"""
from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from seldon.commands import dispatch_worktree as W
from seldon.commands.decision import decision_group
from seldon.core import decisions as dr
from seldon.core import dispatch as D
from seldon.core import reconcile as RC
from tests.test_loop001_register_seq import _accept, _cfg, _commit_on, _git, _merge, _record, repo  # noqa: F401

PENDING = "docs/decisions/register/pending/"


def _row(task_id: str, *paths: str, lane: bool = False, resources: tuple = ()) -> dict:
    return {"task_id": task_id, "writes_with": [], "lane": lane, "concurrency": {
        "exclusive": False, "paths": list(paths), "resources": list(resources), "declared": True, "error": None}}


def _plan(candidates: list, running: list, slots: int = 2, pending: str | None = PENDING, resources=None, **kw) -> dict:
    return D.plan_launches(candidates, running, slots, resources or {}, register_pending=pending, **kw)


# ------------------------------------------------------------------------------------------------ the wait

@pytest.mark.parametrize("mine", [PENDING, PENDING.rstrip("/"), PENDING + "**", "./docs/decisions/register/pending/",
                                  PENDING + "00001_0123456789abcdef_proj-r-9_accept.yaml"])
def test_two_that_share_only_the_pending_directory_run_together(mine):
    assert _plan([_row("b", "src/b.py", mine)], [_row("a", "src/a.py", PENDING)]) == {"launch": ["b"], "deferred": {}}


def test_a_waiting_task_does_not_hold_the_directory_either():
    p = _plan([_row("b", "src/a.py", PENDING), _row("c", "src/c.py", PENDING)], [_row("a", "src/a.py", PENDING)])
    assert p["launch"] == ["c"]
    assert p["deferred"]["b"]["overlap"] == ["src/a.py ~ src/a.py"], "only the real file is named"


@pytest.mark.parametrize("path", ["docs/decisions/", "docs/decisions/register/", "docs/decisions/register",
                                  "docs/decisions/register/*.yaml", "docs/**", "**/*.yaml",
                                  PENDING + "../00001_x.yaml"])
def test_a_declaration_that_reaches_past_the_directory_is_still_held_apart(path):
    for mine, theirs in ((path, PENDING), (PENDING, path), (path, path)):
        p = _plan([_row("b", mine)], [_row("a", theirs)])
        assert p["launch"] == [] and p["deferred"]["b"]["reason"] == "overlap", (mine, theirs)


def test_one_named_file_there_is_a_file_like_any_other():
    one = PENDING + "00001_0123456789abcdef_proj-r-9_accept.yaml"
    assert _plan([_row("b", one)], [_row("a", one)])["launch"] == []


def test_a_shared_resource_and_a_one_at_a_time_path_still_hold():
    res = {"register": {"paths": [PENDING]}}
    p = _plan([_row("b", resources=("register",))], [_row("a", resources=("register",))], resources=res)
    assert p["deferred"]["b"]["overlap"] == ["register"]
    p = _plan([_row("b", "src/b.py", PENDING)], [_row("a", "src/a.py", PENDING)], one_at_a_time=["src/"])
    assert p["deferred"]["b"]["reason"] == D.DEFERRED_ONE_AT_A_TIME


def test_at_one_lane_the_plan_is_as_before():
    rows, running = [_row("b", PENDING), _row("c", "x.py")], [_row("a", PENDING)]
    lane = {"slots": 1, "writes": [PENDING]}
    for cands, runs, kw in ((rows, running, {}), (rows, [], {}), ([_row("o", lane=True)], running, {"lane": lane})):
        assert _plan(cands, runs, slots=1, **kw) == _plan(cands, runs, slots=1, pending=None, **kw)


def _loaded(tmp_path: Path, decisions: dict | None) -> dict:
    block = {"enabled": True, "branch": "main", "standing_band_ref": "c.yaml#a", "poll_interval_s": 300,
             "permission_mode": "bypassPermissions", "stop_file": ".seldon/STOP", "log_dir": "logs",
             "lease_file": ".seldon/l", "max_parallel": 2, "gate_command": "true"}
    return D.load_dispatch_config(tmp_path, {"dispatch": block, **({"decisions": decisions} if decisions else {})})


def test_the_pass_reads_the_directory_from_the_projects_own_register_setting(tmp_path):
    def launched(decisions, path):
        rows = [{**_row("b", path), "eligible": True, "failed": [], "criteria": {"c6": {"ok": True}}}]
        return W._plan(rows, [_row("a", path)], _loaded(tmp_path, decisions), None)["launch"]
    assert launched({"repository": "p"}, PENDING) == ["b"]
    assert launched({"repository": "p", "register_dir": "rulings/"}, "rulings/pending/") == ["b"]
    assert launched({"repository": "p", "register_dir": "rulings"}, PENDING) == []
    assert launched(None, PENDING) == [], "no register: the directory is one like any other"


# -------------------------------------------------------------------------------------------------- the id

def _wt(root: Path, name: str) -> Path:
    return root.parent / f"wt-{name}"


def test_two_branches_that_each_record_a_decision_both_merge_with_different_ids(repo):
    wa, wb = _wt(repo, "a"), _wt(repo, "b")
    first, second = dr.next_id(dr.universe(wa, _cfg(wa)), "R-"), dr.next_id(dr.universe(wb, _cfg(wb)), "R-")
    assert first == second == "R-4", "both read before either wrote (the note on main labels R-3)"
    _accept(wa, "R-4", 7, "One ruling.")
    with pytest.raises(dr.RegisterError, match=r"proj:R-4 is already taken.*wt-a.*next free.*R-5"):
        _accept(wb, "R-4", 11, "Another ruling.")
    assert dr.Register("proj", wb).pending_files() == [], "a refusal writes nothing"
    _accept(wb, dr.next_id(dr.universe(wb, _cfg(wb)), "R-"), 11, "Another ruling.")
    _commit_on(wa, "a")
    _commit_on(wb, "b")
    got = [_merge(repo, b)["mapping"][0]["id"] for b in ("a", "b")]
    assert got == ["proj:R-4", "proj:R-5"] and dr.Register("proj", repo).verify() == []


def test_an_id_main_took_after_the_branch_was_cut_is_refused_at_the_write(repo):
    _accept(_wt(repo, "a"), "R-2", 7, "One ruling.")
    _commit_on(_wt(repo, "a"), "a")
    _merge(repo, "a")
    _git(repo, "worktree", "remove", "--force", str(_wt(repo, "a")))
    with pytest.raises(dr.RegisterError, match="already taken"):
        _accept(_wt(repo, "b"), "R-2", 7, "Another ruling.")


def test_a_write_on_main_does_not_take_an_open_branchs_id(repo):
    _accept(_wt(repo, "a"), "R-2", 7, "One ruling.")
    with pytest.raises(dr.RegisterError, match="already taken"):
        _accept(repo, "R-2", 7, "Another ruling.")


def test_two_writes_at_the_same_moment_give_the_id_to_one(repo):
    gate = threading.Barrier(2)

    def write(name):
        u = dr.universe(_wt(repo, name), _cfg(repo))
        u.records("proj")
        gate.wait()
        try:
            dr.create(u, "accept", _record("R-2", 7, f"From {name}."), date="2026-10-20", decided_by="desktop")
            return "written"
        except dr.RegisterError as exc:
            return str(exc)
    with ThreadPoolExecutor(2) as pool:
        out = list(pool.map(write, "ab"))
    assert sorted(o == "written" for o in out) == [False, True], out


def test_two_branches_do_not_each_close_one_record(repo):
    """The same wait kept two branches from each superseding one record, which the register refuses in one tree."""
    def deprecate(root):
        return dr.transition(dr.universe(root, _cfg(root)), "deprecate", "proj:R-1", date="2026-10-20",
                             decided_by="desktop", reason="gone")
    deprecate(_wt(repo, "a"))
    with pytest.raises(dr.RegisterError, match=r"proj:R-1.*wt-a"):
        deprecate(_wt(repo, "b"))


def test_two_branches_may_amend_one_record(repo):
    for b in ("a", "b"):
        w = _wt(repo, b)
        dr.amend(dr.universe(w, _cfg(w)), "proj:R-1", date="2026-10-20", decided_by="desktop", reason=f"from {b}",
                 amendment={"clause": "all", "text": f"Changed by {b}."})
        _commit_on(w, b)
    for b in ("a", "b"):
        _merge(repo, b)
    rec = dr.fold(dr.Register("proj", repo).events())["proj:R-1"]
    assert [a["text"] for a in rec.amendments] == ["Changed by a.", "Changed by b."]


def test_next_prints_an_id_no_open_checkout_uses_or_labels(repo, monkeypatch):
    note = _wt(repo, "a") / "docs/design/2026-10-20_DN-002_new.md"
    note.write_text("# DN-002\n\n## R-7 Not yet recorded\n\nText.\n", encoding="utf-8")
    monkeypatch.chdir(_wt(repo, "b"))
    r = CliRunner().invoke(decision_group, ["next", "R-"])
    assert r.exit_code == 0 and r.output.splitlines()[0] == "R-8", r.output
    assert CliRunner().invoke(decision_group, ["next", "NEW-"]).output.splitlines()[0] == "NEW-1"
    assert CliRunner().invoke(decision_group, ["next", ""]).exit_code != 0


def test_a_lesson_takes_the_next_number_no_other_checkout_took(repo):
    def lesson(root):
        rec = dr.lesson_record(root, _cfg(root), "A fact.", ["session"], "seldon.yaml", (1, 1))
        dr.create(dr.universe(root, _cfg(root)), "accept", rec, date="2026-10-20", decided_by="desktop")
        return rec["id"]
    assert [lesson(_wt(repo, b)) for b in ("a", "b")] == ["proj:LESSON-001", "proj:LESSON-002"]


# ------------------------------------------------------------------- ADDENDUM 01: the numbering's commit meets a lock

def _wait_s(root: Path, seconds: float) -> None:
    cfg = _cfg(root)
    cfg["filings"] = {"index_lock_wait_s": seconds}
    (root / "seldon.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    _commit_on(root, "config")


def _ready(root: Path) -> Path:
    """Branch `a` fast-forwarded into main with one pending record, not numbered yet. Returns the index lock's path."""
    _accept(_wt(root, "a"), "R-2", 7, "One ruling.")
    _commit_on(_wt(root, "a"), "a")
    _git(_wt(root, "a"), "rebase", "-q", "main")
    _git(root, "merge", "--ff-only", "-q", "a")
    return root / ".git" / "index.lock"


def _number(root: Path) -> dict:
    return W.number_merged_register(root, _cfg(root), "s", "t", "a")


def _dirt(root: Path) -> str:
    return _git(root, "status", "--porcelain").stdout


def test_a_numbering_waits_for_a_lock_another_process_holds(repo):
    _wait_s(repo, 20)
    lock = _ready(repo)
    lock.write_text("")
    t = threading.Timer(0.5, lock.unlink)
    t.start()
    try:
        out = _number(repo)
    finally:
        t.join()
    assert out["commit"]["committed"] is True, out
    assert _dirt(repo) == ""


def test_a_numbering_that_could_not_commit_is_finished_by_the_next_pass(repo):
    _wait_s(repo, 0.2)
    lock = _ready(repo)
    lock.write_text("")
    assert _number(repo)["commit"]["committed"] is False
    assert lock.exists(), "another process's lock is never removed"
    lock.unlink()
    assert " D " in _dirt(repo)
    out = RC.reconcile(repo, _cfg(repo), set())
    assert out["unreconciled"] == [] and _dirt(repo) == "", (out, _dirt(repo))
    assert [c["class"] for c in out["commits"]] == ["decision_register"]


def test_a_deletion_left_by_an_earlier_commit_of_the_numbered_files_is_finished_too(repo):
    """squiddy's state on 2026-12-28: 73b0a25e held the numbered files, the pending deletions were left."""
    _ready(repo)
    dr.number_register(repo, _cfg(repo))
    _git(repo, "add", "docs/decisions/REGISTER.md", "docs/decisions/register/00002_proj-r-2_accept.yaml")
    _git(repo, "commit", "-q", "-m", "numbered files only")
    assert RC.reconcile(repo, _cfg(repo), set())["unreconciled"] == [] and _dirt(repo) == ""


def test_what_a_failed_commit_left_staged_is_finished_too(repo):
    _ready(repo)
    dr.number_register(repo, _cfg(repo))
    _git(repo, "add", "-A")
    assert RC.reconcile(repo, _cfg(repo), set())["unreconciled"] == [] and _dirt(repo) == ""


@pytest.mark.parametrize("twin", ["none", "other", "edited"])
def test_a_deleted_pending_record_without_its_numbered_twin_is_left(repo, twin):
    _ready(repo)
    [p] = dr.Register("proj", repo).pending_files()
    if twin == "none":
        p.unlink()
    else:
        dr.number_register(repo, _cfg(repo))
        f = repo / "docs/decisions/register/00002_proj-r-2_accept.yaml"
        body = f.read_text(encoding="utf-8")
        f.write_text(body.replace("One ruling.", "Changed.") if twin == "edited"
                     else body.replace("provisional_id: ", "provisional_id: 0"), encoding="utf-8")
    out = RC.reconcile(repo, _cfg(repo), set())
    assert [u["path"] for u in out["unreconciled"] if u["why"].startswith("deleted")] == [p.relative_to(repo).as_posix()]
