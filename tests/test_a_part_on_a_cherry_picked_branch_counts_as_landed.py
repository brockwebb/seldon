"""SEL-233 (AD-034 ADDENDUM 42, answering factory filing b155487f): an earlier launch's Part counts as landed when every
commit of its branch has its patch on main, read by the same `git cherry` the completion gate reads.

SEL-205's record: launch `c30397fb` recorded Part A on `worktree-serialized-forging-koala` (commit `a07683f6`), a
restart ended it (`holder_gone`), the resume cherry-picked `a07683f6` onto its own branch, recorded B and merged. The
merge stood and the task blocked `parts_not_in_merge` for A, because `parts_reading.contained` read ancestry only and a
cherry-pick is never an ancestor, though `git cherry main <branch>` printed `- a07683f6`. One definition of "on main"
(SEL-135, REVIEW-012 F-01): `completion_gate.branch_on_main`.

Each scenario is a real git repository (the dispatch scaffold's project) with the launches and Parts planted in its
event store at fixed timestamps, read by the real `parts_reading`.
"""
from __future__ import annotations

from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from seldon.core import stations as QS
from seldon.core.events import append_event, make_event
from tests.dispatch_scaffold import add_task, git, make_project

TWO_PARTS = ("**Parts:** A 0.5, B 0.5.\n\n## Part A: the first\n\nAcceptance:\n- `check: test -f out/a.txt`\n\n"
             "## Part B: the second\n\nAcceptance:\n- `check: test -f out/b.txt`\n")
OLD = "worktree-recording"      # the launch cut off after recording Part A (SEL-205's serialized-forging-koala)
NEW = "worktree-resume"         # the resume that merged and recorded Part B (SEL-205's eventual-yawning-waterfall)


def _emit(p, kind, payload, ts):
    e = make_event(kind, "dispatcher", "accepted", payload)
    e["timestamp"] = ts
    append_event(p, e)


def _plant_sel205(p, tid, stem):
    """SEL-205's events: launch c1 names OLD, records A, finishes `holder_gone`; launch c2 names NEW, records B."""
    src = f"cc_tasks/{stem}.md"
    _emit(p, D.EVENT_LAUNCHED, {"task_id": tid, "source_file": src, "child_session_id": "c1"}, "2026-12-09T13:00:00Z")
    _emit(p, "dispatch_worktree_named", {"task_id": tid, "child_session_id": "c1", "branch": OLD},
          "2026-12-09T13:00:01Z")
    _emit(p, QS.EVENT_PART_COMPLETE, {"task_id": tid, "part": "A", "branch": OLD}, "2026-12-09T14:03:07Z")
    _emit(p, D.EVENT_FINISHED, {"task_id": tid, "child_session_id": "c1", "outcome": "holder_gone", "branch": OLD},
          "2026-12-09T14:16:05Z")
    _emit(p, D.EVENT_LAUNCHED, {"task_id": tid, "source_file": src, "child_session_id": "c2"}, "2026-12-09T16:32:44Z")
    _emit(p, "dispatch_worktree_named", {"task_id": tid, "child_session_id": "c2", "branch": NEW},
          "2026-12-09T16:32:45Z")
    _emit(p, QS.EVENT_PART_COMPLETE, {"task_id": tid, "part": "B", "branch": NEW}, "2026-12-09T17:29:22Z")
    return {"task_id": tid, "source_file": src, "child_session_id": "c2", "branch": NEW}


def _commit_on(p, branch, rel, text):
    """One commit writing `rel` on a new branch from main; returns its sha. Leaves main checked out."""
    git(p, "checkout", "-q", "-b", branch, "main")
    (p / rel).parent.mkdir(parents=True, exist_ok=True)
    (p / rel).write_text(text, encoding="utf-8")
    git(p, "add", "--", rel)
    git(p, "commit", "-q", "--no-verify", "-m", f"work on {branch}", "--", rel)
    sha = git(p, "rev-parse", "HEAD").stdout.strip()
    git(p, "checkout", "-q", "main")
    return sha


def _advance_main(p):
    """A commit on main after the branch forked, as the resume's merges make: without it a cherry-pick in the same
    second rebuilds the branch's commit byte for byte (same parent, tree, author and dates), the same sha, and the
    branch would be an ancestor of main after all."""
    (p / "out").mkdir(exist_ok=True)
    (p / "out" / "main.txt").write_text("main moved\n", encoding="utf-8")
    git(p, "add", "--", "out/main.txt")
    git(p, "commit", "-q", "--no-verify", "-m", "main moves on", "--", "out/main.txt")


def _project(tmp_path, stem):
    p = make_project(tmp_path)
    add_task(p, stem, TWO_PARTS)
    return p


def _read(p, finish):
    return W.parts_reading(p, D.load_dispatch_config(p), finish)


def test_a_part_whose_branch_was_cherry_picked_onto_main_counts(tmp_path):
    """SEL-205's shape: OLD's one commit was cherry-picked onto main, so OLD is not an ancestor of main but `git cherry`
    lists its patch `-`. Part A counts as landed and nothing is missing (red before SEL-233: A was missing)."""
    stem = "sel233_picked"
    p = _project(tmp_path, stem)
    sha = _commit_on(p, OLD, "out/a.txt", "a\n")
    _advance_main(p)
    git(p, "cherry-pick", sha)
    assert git(p, "merge-base", "--is-ancestor", OLD, "main", check=False).returncode == 1
    assert git(p, "cherry", "main", OLD).stdout.startswith("- "), "the fixture's patch must be on main"
    finish = _plant_sel205(p, "t-picked", stem)
    out = _read(p, finish)
    assert out["in_launch"] == ["B"] and out["earlier"] == ["A"] and out["missing"] == [], out


def test_a_part_whose_branch_has_a_commit_not_on_main_does_not_count(tmp_path):
    """OLD has one commit whose patch is not on main: Part A is still missing (the task's What NOT to do)."""
    stem = "sel233_unpicked"
    p = _project(tmp_path, stem)
    _commit_on(p, OLD, "out/a.txt", "a\n")
    assert git(p, "cherry", "main", OLD).stdout.startswith("+ ")
    out = _read(p, _plant_sel205(p, "t-unpicked", stem))
    assert out["missing"] == ["A"], out


def test_a_part_whose_branch_was_partly_picked_does_not_count(tmp_path):
    """OLD has two commits and only the first was cherry-picked: one `+` line, so Part A is still missing."""
    stem = "sel233_partly"
    p = _project(tmp_path, stem)
    first = _commit_on(p, OLD, "out/a.txt", "a\n")
    git(p, "checkout", "-q", OLD)
    (p / "out" / "a2.txt").write_text("a2\n", encoding="utf-8")
    git(p, "add", "--", "out/a2.txt")
    git(p, "commit", "-q", "--no-verify", "-m", "second", "--", "out/a2.txt")
    git(p, "checkout", "-q", "main")
    _advance_main(p)
    git(p, "cherry-pick", first)
    lines = git(p, "cherry", "main", OLD).stdout.split("\n")
    assert any(ln.startswith("- ") for ln in lines) and any(ln.startswith("+ ") for ln in lines)
    out = _read(p, _plant_sel205(p, "t-partly", stem))
    assert out["missing"] == ["A"], out


def test_a_part_whose_branch_no_longer_resolves_does_not_count(tmp_path):
    """OLD was never made (or was deleted) and its launch's finish is `holder_gone`: the reading fails closed."""
    stem = "sel233_gone"
    p = _project(tmp_path, stem)
    assert git(p, "rev-parse", "--verify", "--quiet", f"refs/heads/{OLD}", check=False).returncode != 0
    out = _read(p, _plant_sel205(p, "t-gone", stem))
    assert out["missing"] == ["A"], out


def test_a_part_whose_branch_is_an_ancestor_of_main_still_counts(tmp_path):
    """OLD was merged by fast-forward: an ancestor of main, counted as before."""
    stem = "sel233_ancestor"
    p = _project(tmp_path, stem)
    _commit_on(p, OLD, "out/a.txt", "a\n")
    git(p, "merge", "-q", "--ff-only", OLD)
    assert git(p, "merge-base", "--is-ancestor", OLD, "main", check=False).returncode == 0
    out = _read(p, _plant_sel205(p, "t-ancestor", stem))
    assert out["earlier"] == ["A"] and out["missing"] == [], out
