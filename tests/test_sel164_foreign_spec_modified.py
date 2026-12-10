"""SEL-168R (re-filing SEL-168): filing 7e62621f is answered.

`cc_tasks/2026-12-09_SEL-168R_filing_7e62621f_is_answered_a_branch_that_changes_a_registered_tasks_spec_is_refused_at_
its_own_merge.md`. Eleven merges were refused `spec_modified` on a task file the blocked branch never touched (DIAG-007,
SQ-186, REVIEW-011-F1 among them): another branch had changed the registered spec and merged unrefused. Now the editing
branch is refused at its own merge, `foreign_spec_modified`, naming the file and the task (AD-038-R48 as amended by
`docs/design/AD-038_ADDENDUM_sel168r_...md`), and the Prior-art advice names the routes that do not break a merge.

The blocked and merging scenarios run real `seldon dispatch once` passes against a scratch repository and the
per-process Neo4j test database, with the stub `claude` (SEL-054's harness). The predicate's finer cases (a task
registered on the branch, a legacy whole-file hash, an edit main already carries, a graph that cannot be read) are
read through `foreign_spec_block`, the function the merge round calls, against planted repositories.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from seldon.commands import cc as CC
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import filing_look as FL
from tests.dispatch_scaffold import NEO4J_DB, add_task, git, make_project, register, run_cli, write_stub
from tests.test_sel054_launch_path import _events, _no_api_key, _supervisor_log, _wait, dc  # noqa: F401

TOUCHES = "**Touches:** src/y.py\n"


def _set_hash(p: Path, driver, stem: str, *, legacy: bool = False) -> str:
    """What `seldon cc register` records: the spec-region hash and its scope, or a legacy whole-file hash."""
    rel = f"cc_tasks/{stem}.md"
    fh = CC._file_hash(p / rel) if legacy else CC._spec_hash(p / rel)
    with driver.session(database=NEO4J_DB) as s:
        tid = s.run("MATCH (t:ResearchTask {source_file: $sf}) SET t.file_hash = $fh, t.hash_scope = $sc "
                    "RETURN t.artifact_id AS id", sf=rel, fh=fh, sc=None if legacy else CC.HASH_SCOPE_SPEC
                    ).single()["id"]
    return tid


def _registered(p: Path, driver, dc, stem: str, *, legacy: bool = False, state: str | None = None) -> str:  # noqa: F811
    with driver.session(database=NEO4J_DB) as s:
        s.run("MATCH (t:ResearchTask {source_file: $sf}) DETACH DELETE t", sf=f"cc_tasks/{stem}.md")
    register(p, driver, dc, stem, "2026-12-09T01:00:00Z")
    tid = _set_hash(p, driver, stem, legacy=legacy)
    if state:
        # The other task is not this pass's work: it is held elsewhere (its own session, a later pass).
        with driver.session(database=NEO4J_DB) as s:
            s.run("MATCH (t:ResearchTask {artifact_id: $id}) SET t.state = $st", id=tid, st=state)
    return tid


def _finished(p: Path, stem: str) -> list:
    return [e["payload"] for e in _events(p, D.EVENT_FINISHED)
            if e["payload"].get("source_file") == f"cc_tasks/{stem}.md"]


def _run_x(p: Path, x: str, spec: dict) -> dict:
    write_stub(p, {x: {"complete": True, **spec}})
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    _wait(lambda: _finished(p, x), f"{x}'s finish")
    return _finished(p, x)[-1]


# ======================================================================= the editing branch is refused, by name

EDITS = {
    "header": ("**Touches:** src/y.py", "**Touches:** src/y.py, src/z.py"),
    "body_step": ("## 1. Do the thing.", "## 1. Do a different thing."),
    "prior_art_line": ("**Date:** 2026-09-15", "**Prior art:** none applies; said after registration.\n"
                                               "**Date:** 2026-09-15"),
}


@pytest.mark.usefixtures("neo4j_available")
@pytest.mark.parametrize("edit", sorted(EDITS))
def test_a_branch_that_changes_another_registered_tasks_spec_is_refused_at_its_own_merge(
        tmp_path, neo4j_driver, dc, edit):  # noqa: F811
    x, y = f"S168R-X-{edit}", f"S168R-Y-{edit}"
    p = make_project(tmp_path, dispatch_extra={"poll_interval_s": 1})
    add_task(p, y, extra=TOUCHES)
    add_task(p, x)
    y_id = _registered(p, neo4j_driver, dc, y, state="completed")
    _registered(p, neo4j_driver, dc, x)
    fin = _run_x(p, x, {"replace": {f"cc_tasks/{y}.md": list(EDITS[edit])}})
    assert fin["outcome"] == "merge_blocked", _supervisor_log(p, x)
    assert fin["merge"]["reason"] == W.FOREIGN_SPEC_MODIFIED, fin["merge"]
    assert fin["merge"]["files"] == [f"cc_tasks/{y}.md"]
    assert fin["merge"]["tasks"] == [y_id]
    shown = git(p, "show", f"main:cc_tasks/{y}.md").stdout
    assert EDITS[edit][1] not in shown, "the edit did not reach main"


@pytest.mark.usefixtures("neo4j_available")
def test_a_task_registered_on_the_branch_and_then_edited_is_refused(tmp_path, neo4j_driver, dc):  # noqa: F811
    """Z is registered from the branch (its hash is of the file as first written, main has no Z) and a later commit
    on the same branch edits its spec: the same block."""
    x, z = "S168R-X-reg", "S168R-Z-reg"
    p = make_project(tmp_path, dispatch_extra={"poll_interval_s": 1})
    add_task(p, x)
    _registered(p, neo4j_driver, dc, x)
    add_task(p, z, commit=False)                         # the bytes registration hashed
    z_id = _registered(p, neo4j_driver, dc, z, state="completed")
    edited = (p / f"cc_tasks/{z}.md").read_text().replace("Do the thing.", "Do it the other way.")
    (p / f"cc_tasks/{z}.md").unlink()                    # main never holds Z; the branch writes it
    fin = _run_x(p, x, {"write": {f"cc_tasks/{z}.md": edited}})
    assert fin["outcome"] == "merge_blocked", _supervisor_log(p, x)
    assert fin["merge"]["reason"] == W.FOREIGN_SPEC_MODIFIED
    assert fin["merge"]["files"] == [f"cc_tasks/{z}.md"] and fin["merge"]["tasks"] == [z_id]


@pytest.mark.usefixtures("neo4j_available")
def test_findings_a_result_an_addendum_and_an_unregistered_file_still_merge(tmp_path, neo4j_driver, dc):  # noqa: F811
    """The negative control: appending below Y's `## Findings`, writing Y's RESULT, adding an ADDENDUM file for Y and
    writing a `cc_tasks/` file no registration names. The check reads each and refuses none."""
    x, y = "S168R-X-ok", "S168R-Y-ok"
    p = make_project(tmp_path, dispatch_extra={"poll_interval_s": 1})
    add_task(p, y, extra=TOUCHES)
    (p / f"cc_tasks/{y}.md").write_text((p / f"cc_tasks/{y}.md").read_text() + "\n## Findings\n\nnone yet\n")
    git(p, "commit", "-qam", "Y has a Findings section")
    git(p, "push", "-q")
    add_task(p, x)
    _registered(p, neo4j_driver, dc, y, state="completed")
    _registered(p, neo4j_driver, dc, x)
    fin = _run_x(p, x, {"write": {
        f"cc_tasks/{y}.md": "- a finding appended by another task\n",
        f"cc_tasks/{y}_RESULT.md": "# RESULT for Y\n",
        f"cc_tasks/{y}_ADDENDUM_01_prior_art.md": "# Y ADDENDUM 01\n\n**Prior art:** none applies, said here.\n",
        "cc_tasks/2026-12-09_an_unregistered_note.md": "# a note\n",
    }})
    assert fin["outcome"] == "merged", (fin.get("merge"), _supervisor_log(p, x))


# ======================================================================= the predicate, against planted repositories

def _repo(tmp_path: Path) -> Path:
    r = tmp_path / "r"
    r.mkdir()
    for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@t"], ["config", "user.name", "t"],
              ["config", "commit.gpgsign", "false"]):
        subprocess.run(["git", *a], cwd=r, check=True)
    return r


def _commit(r: Path, files: dict, msg: str) -> str:
    for rel, text in files.items():
        (r / rel).parent.mkdir(parents=True, exist_ok=True)
        (r / rel).write_text(text)
    subprocess.run(["git", "add", "-A"], cwd=r, check=True)
    subprocess.run(["git", "commit", "-qm", msg], cwd=r, check=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=r, capture_output=True, text=True).stdout.strip()


SPEC = "# CC Task: Y\n\n**Touches:** a.py\n\n## Part A\n\nDo it.\n\n## Findings\n\n"


def _plant(driver, rel: str, text: str, *, legacy: bool = False) -> str:
    import hashlib
    import uuid
    tid = str(uuid.uuid4())
    fh = (hashlib.sha256(text.encode()).hexdigest() if legacy
          else hashlib.sha256(CC._split_spec(text)[0].encode()).hexdigest())
    with driver.session(database=NEO4J_DB) as s:
        s.run("MATCH (t:ResearchTask {source_file: $sf}) DETACH DELETE t", sf=rel)
        s.run("CREATE (t:Artifact:ResearchTask {artifact_id: $id, source_file: $sf, file_hash: $fh, hash_scope: $sc})",
              id=tid, sf=rel, fh=fh, sc=None if legacy else CC.HASH_SCOPE_SPEC)
    return tid


def _block(driver, r: Path, base: str, writes, own="cc_tasks/x.md"):
    tip = subprocess.run(["git", "rev-parse", "HEAD"], cwd=r, capture_output=True, text=True).stdout.strip()
    return W.foreign_spec_block(driver, NEO4J_DB, r, tip, base, own, writes)


@pytest.mark.usefixtures("neo4j_available")
def test_registered_on_the_branch_in_one_commit_and_edited_in_the_next_is_blocked(tmp_path, neo4j_driver):
    r = _repo(tmp_path)
    base = _commit(r, {"README": "x\n"}, "main")
    rel = "cc_tasks/2026-12-09_S168R-Z-two.md"
    _commit(r, {rel: SPEC}, "register Z")
    zid = _plant(neo4j_driver, rel, SPEC)
    assert _block(neo4j_driver, r, base, [rel]) is None, "registered and unchanged"
    _commit(r, {rel: SPEC.replace("Do it.", "Do less.")}, "edit Z")
    got = _block(neo4j_driver, r, base, [rel])
    assert got == {"reason": W.FOREIGN_SPEC_MODIFIED, "files": [rel], "detail": {"tasks": [zid]}}


@pytest.mark.usefixtures("neo4j_available")
def test_a_legacy_whole_file_registration_whose_file_is_unchanged_passes(tmp_path, neo4j_driver):
    """A legacy registration hashed the whole file. The branch restores the file to its registered bytes after main
    changed it: the file is the registered one, so nothing is charged."""
    r = _repo(tmp_path)
    rel = "cc_tasks/2026-12-09_S168R-L.md"
    _commit(r, {rel: SPEC}, "Y as registered")
    _plant(neo4j_driver, rel, SPEC, legacy=True)
    base = _commit(r, {rel: SPEC.replace("Do it.", "Do it twice.")}, "main changed Y")
    _commit(r, {rel: SPEC}, "the branch restores Y")
    assert _block(neo4j_driver, r, base, [rel]) is None
    _commit(r, {rel: SPEC + "- a finding\n"}, "a legacy file is immutable as a whole")
    assert _block(neo4j_driver, r, base, [rel])["reason"] == W.FOREIGN_SPEC_MODIFIED


@pytest.mark.usefixtures("neo4j_available")
def test_an_edit_main_already_carries_is_not_charged_to_a_branch_that_appends_findings(tmp_path, neo4j_driver):
    """The defect the filing names, inverted: main holds another branch's spec edit, this branch only appends below
    `## Findings`. Its spec equals main's, so it is not the editing branch."""
    r = _repo(tmp_path)
    rel = "cc_tasks/2026-12-09_S168R-M.md"
    _commit(r, {rel: SPEC}, "Y as registered")
    _plant(neo4j_driver, rel, SPEC)
    edited = SPEC.replace("Do it.", "Do it differently.")
    base = _commit(r, {rel: edited}, "another branch's edit, on main")
    _commit(r, {rel: edited + "- a finding\n"}, "this branch appends a finding")
    assert _block(neo4j_driver, r, base, [rel]) is None


@pytest.mark.usefixtures("neo4j_available")
def test_the_branchs_own_file_is_left_to_spec_modified(tmp_path, neo4j_driver):
    r = _repo(tmp_path)
    base = _commit(r, {"README": "x\n"}, "main")
    rel = "cc_tasks/2026-12-09_S168R-O.md"
    _commit(r, {rel: SPEC.replace("Do it.", "changed")}, "own")
    _plant(neo4j_driver, rel, SPEC)
    assert _block(neo4j_driver, r, base, [rel], own=rel) is None


def test_a_graph_that_cannot_be_read_blocks_with_its_reason(tmp_path):
    from neo4j.exceptions import ServiceUnavailable

    class Down:
        def session(self, **_kw):
            raise ServiceUnavailable("connection refused")

    r = _repo(tmp_path)
    base = _commit(r, {"cc_tasks/y.md": SPEC}, "main")
    got = W.foreign_spec_block(Down(), "db", r, base, base, "cc_tasks/x.md", ["cc_tasks/y.md", "src/a.py"])
    assert got["reason"] == W.FOREIGN_SPEC_UNREAD and got["files"] == ["cc_tasks/y.md"]
    assert "ServiceUnavailable" in got["detail"]["error"]


def test_a_branch_that_writes_no_other_task_file_never_reads_the_graph(tmp_path):
    class Untouchable:
        def session(self, **_kw):
            raise AssertionError("the graph was read")

    assert W.foreign_spec_block(Untouchable(), "db", tmp_path, "HEAD", "HEAD", "cc_tasks/x.md",
                                ["cc_tasks/x.md", "src/a.py", "docs/n.md"]) is None


@pytest.mark.usefixtures("neo4j_available")
def test_a_branch_that_changes_its_own_spec_and_another_tasks_is_refused_for_its_own_first(
        tmp_path, neo4j_driver, dc):  # noqa: F811
    """The check sits beside the own-file check and after it (ADDENDUM 01, read as behaviour, not as source text):
    a branch that edits both its own registered spec and Y's is refused `spec_modified` on its own file."""
    x, y = "S168R-X-both", "S168R-Y-both"
    p = make_project(tmp_path, dispatch_extra={"poll_interval_s": 1})
    add_task(p, y, extra=TOUCHES)
    add_task(p, x)
    _registered(p, neo4j_driver, dc, y, state="completed")
    _registered(p, neo4j_driver, dc, x)
    fin = _run_x(p, x, {"replace": {f"cc_tasks/{y}.md": list(EDITS["body_step"]),
                                    f"cc_tasks/{x}.md": list(EDITS["body_step"])}})
    assert fin["outcome"] == "merge_blocked", _supervisor_log(p, x)
    assert fin["merge"]["reason"] == "spec_modified", fin["merge"]
    assert fin["merge"]["files"] == [f"cc_tasks/{x}.md"]


@pytest.mark.usefixtures("neo4j_available")
def test_a_branch_refused_for_another_tasks_spec_never_reaches_the_gate_evidence_step(
        tmp_path, neo4j_driver, dc):  # noqa: F811
    """The project's gate is red (`false`), and the stub session leaves no gate evidence, so a round that reached the
    evidence step would run the gate and be refused `regate_red` with a `gate_run` on record. The round is refused
    `foreign_spec_modified` and no gate ran."""
    from seldon.core import gate_plan as GP
    x, y = "S168R-X-nogate", "S168R-Y-nogate"
    p = make_project(tmp_path, dispatch_extra={"poll_interval_s": 1, "gate_command": "false"})
    add_task(p, y, extra=TOUCHES)
    add_task(p, x)
    _registered(p, neo4j_driver, dc, y, state="completed")
    _registered(p, neo4j_driver, dc, x)
    fin = _run_x(p, x, {"replace": {f"cc_tasks/{y}.md": list(EDITS["body_step"])}})
    assert fin["outcome"] == "merge_blocked", _supervisor_log(p, x)
    assert fin["merge"]["reason"] == W.FOREIGN_SPEC_MODIFIED, fin["merge"]
    assert "evidence_gate" not in fin["merge"] and "gate" not in fin["merge"]
    assert not _events(p, GP.EVENT_GATE_RUN), "the round ran a gate before refusing"


# ======================================================================= the advice and the listing

def _listed(p: Path, stem: str, tid: str) -> None:
    from seldon.core.events import append_event, make_event
    append_event(p, make_event(FL.EVENT_LISTED, "cc", "accepted", {
        "task_id": tid, "source_file": f"cc_tasks/{stem}.md", "hits": [{"graph": "lib", "row": "r#1"}]}))


def test_the_prior_art_line_in_an_addendum_clears_the_listing(tmp_path):
    p = tmp_path
    (p / "cc_tasks").mkdir()
    stem = "2026-12-09_SEL-T_a_fix"
    (p / f"cc_tasks/{stem}.md").write_text("# SEL-T: a fix\n\n**Model:** primary\n\nDo it.\n")
    _listed(p, stem, "t" * 36)
    assert [u["source_file"] for u in FL.unanswered(p)] == [f"cc_tasks/{stem}.md"]
    (p / f"cc_tasks/{stem}_ADDENDUM_01_prior_art.md").write_text(
        "# SEL-T ADDENDUM 01: why it goes ahead\n\n**Prior art:** the hit is about bags; this fix is not.\n")
    assert FL.unanswered(p) == []


def test_the_prior_art_line_in_the_task_itself_still_clears_the_listing(tmp_path):
    p = tmp_path
    (p / "cc_tasks").mkdir()
    stem = "2026-12-09_SEL-U_a_fix"
    (p / f"cc_tasks/{stem}.md").write_text("# SEL-U: a fix\n\n**Prior art:** none fits; filed with it.\n")
    _listed(p, stem, "u" * 36)
    assert FL.unanswered(p) == []


def test_the_registration_advice_says_how_to_add_the_line_without_breaking_the_merge():
    res = {"query": "q", "answered": [{"graph": "lib", "hits": [{"doc_id": "d", "row": "d#1", "text": "t"}]}],
           "dropped": [], "timed_out": False, "seconds": 0.1, "error": None}
    text = FL.render(res, {"timeout_s": 60})
    assert FL.ADD_LATER in text
    for word in ("ADDENDUM", "supersede", "never add", "foreign_spec_modified"):
        assert word in FL.ADD_LATER
    assert "foreign_spec_modified" in (FL.__doc__ or "") and "ADDENDUM" in (FL.__doc__ or "")


def test_seldon_gos_backlog_line_says_how_to_add_the_line(tmp_path, monkeypatch):
    from seldon.commands import go as G
    from seldon.core import prior_art as pa
    p = make_project(tmp_path)
    monkeypatch.setattr(pa, "unverified_notes", lambda *_a: [])
    monkeypatch.setattr(FL, "unanswered", lambda *_a: [{"task_id": "v" * 36, "source_file": "cc_tasks/v.md",
                                                        "hits": 2}])
    monkeypatch.setattr(G, "_open_task_ids", lambda *_a: {"v" * 36})
    section = G._get_prior_art_backlog_section(str(p))
    assert "cc_tasks/v.md" in section and FL.ADD_LATER in section, section
