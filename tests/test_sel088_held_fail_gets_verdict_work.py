"""SEL-088 (AD-036-R38): a task held on a governing note's recorded FAIL gets its prior-art work filed by the
dispatcher, bounded, and a PASS overturned on the same bytes stays overturned (newest wins, kept with its reason).

The cause (`docs/evidence/sel088/held_fail_cases.md`): c14 holds a task on a note whose verdict is a recorded FAIL, and
nothing in the line produced the work that clears it. A person or a Desktop thread noticed and filed it, 3 to 6 hours
later: critical-thinking-ai CTAI-040, seldon SEL-082, SEL-084 Part A. The dispatcher now files that task itself, in the
SEL-082 shape, once per note at a time and at most `max_filings_per_note` times, then escalates to a person.

The plan, render and config tests need nothing. The filing test uses real git, the real hook and real Neo4j, as
`tests/test_sel084_registration_records_a_missing_verdict.py`; only the library arm is a stub.
"""
from __future__ import annotations

import copy
import inspect
import json
from pathlib import Path

import pytest
import yaml

from seldon.core import dispatch as D
from seldon.core import prior_art as pa
from seldon.core import verdict_work as VW

ROOT = Path(__file__).resolve().parent.parent
NOTE = "docs/design/AD-098_ADDENDUM_01_a_later_ruling.md"


def _held(note=NOTE, sha="s1", state="fail"):
    return {"note": note, "sha256": sha, "state": state, "problems": ["missing: no `## Prior art` section"],
            "tasks": [{"task_id": "held-1", "name": "probe", "source_file": "cc_tasks/x.md"}]}


def _filed(note=NOTE, task_id="vt-1", sha="s1"):
    return {"event_type": VW.EVENT_FILED, "payload": {"note": note, "sha256": sha, "task_id": task_id}}


# ------------------------------------------------------------------------------------------------- the plan

def test_sel088_a_held_note_with_no_filing_is_filed_as_attempt_one():
    out = VW.plan([_held()], [], {}, 2)
    assert [(h["note"], h["attempt"]) for h in out["file"]] == [(NOTE, 1)]
    assert out["open"] == out["exhausted"] == out["refused"] == []


def test_sel088_an_open_verdict_task_is_not_filed_again():
    for state in ("proposed", "accepted", "in_progress", "blocked"):
        out = VW.plan([_held()], [_filed()], {"vt-1": state}, 2)
        assert out["file"] == [] and [h["task_id"] for h in out["open"]] == ["vt-1"], state


def test_sel088_a_filing_that_ended_without_a_pass_is_filed_again_up_to_the_cap_then_escalated_once():
    out = VW.plan([_held()], [_filed()], {"vt-1": "completed"}, 2)
    assert [h["attempt"] for h in out["file"]] == [2]
    events = [_filed(), _filed(task_id="vt-2")]
    out = VW.plan([_held()], events, {"vt-1": "completed", "vt-2": "withdrawn"}, 2)
    assert out["file"] == [] and [h["filed"] for h in out["exhausted"]] == [["vt-1", "vt-2"]]
    events.append({"event_type": VW.EVENT_EXHAUSTED, "payload": {"note": NOTE, "sha256": "s1"}})
    out = VW.plan([_held()], events, {"vt-1": "completed", "vt-2": "withdrawn"}, 2)
    assert out["exhausted"] == [] and out["file"] == [], "escalated once per note bytes, not every pass"
    out = VW.plan([_held(sha="s2")], events, {"vt-1": "completed", "vt-2": "withdrawn"}, 2)
    assert [h["sha256"] for h in out["exhausted"]] == ["s2"], "new bytes still held after the cap ring again"


def test_sel088_a_refused_filing_is_not_retried_on_the_same_bytes():
    refused = {"event_type": VW.EVENT_REFUSED, "payload": {"note": NOTE, "sha256": "s1"}}
    assert [h["note"] for h in VW.plan([_held()], [refused], {}, 2)["refused"]] == [NOTE]
    assert [h["note"] for h in VW.plan([_held(sha="s2")], [refused], {}, 2)["file"]] == [NOTE]


def test_sel088_a_filed_task_the_graph_does_not_hold_counts_as_ended():
    assert [h["attempt"] for h in VW.plan([_held()], [_filed()], {}, 2)["file"]] == [2]


# ------------------------------------------------------------------------------------------------ the text

def _rendered(tmp_path, state="fail") -> Path:
    item = {**_held(state=state), "attempt": 1}
    text = VW.render(item, token="SEL-999", project="seldon", date="2026-12-01", spend_tokens=550_000)
    path = tmp_path / VW.file_name("SEL-999", item, "2026-12-01")
    path.write_text(text, encoding="utf-8")
    return path


def test_sel088_the_verdict_task_never_names_the_held_note_on_its_governing_line(tmp_path):
    """c14 must not hold the work that clears c14: the Governing line names AD-036, never the note."""
    path = _rendered(tmp_path)
    text = path.read_text(encoding="utf-8")
    s = pa.settings(ROOT, yaml.safe_load((ROOT / "seldon.yaml").read_text(encoding="utf-8")))
    governing = pa.governing_notes(text, ROOT, s)
    assert NOTE not in governing
    assert governing == ["docs/design/AD-036_prior_art_receipts_gate.md"]
    assert "docs/design/AD-036_prior_art_receipts_gate.md" in pa.baseline(s)
    assert path.name.startswith("2026-12-01_SEL-999_ad_098_addendum_01_gets_a_passing_prior_art_verdict")
    assert "missing: no `## Prior art` section" in text and f"check: python -m seldon prior-art verify --no-record {NOTE}" in text


def test_sel088_the_verdict_task_passes_seldons_static_candidacy_checks(tmp_path):
    """Registration and the dispatcher apply the same static checks (SEL-011): seldon's own dispatch block accepts it."""
    config = yaml.safe_load((ROOT / "seldon.yaml").read_text(encoding="utf-8"))
    cfg = D.load_dispatch_config(ROOT, copy.deepcopy(config))
    for state in ("fail", "missing"):
        checked = D.static_checks(_rendered(tmp_path, state), cfg, ROOT, config)
        assert checked["failures"] == [], checked["failures"]
        assert checked["tokens"] == 550_000 and checked["network"] is not None


def test_sel088_the_label_reads_an_addendum_an_erratum_and_a_base_note():
    assert VW.label_of("docs/design/AD-034_ADDENDUM_19_no_append.md") == "AD-034 ADDENDUM 19"
    assert VW.label_of("docs/design/2026-11-29_DN-009_what_fct9_settled.md") == "DN-009"
    assert VW.label_of("docs/design/AD-037_erratum_01_the_wait.md") == "AD-037 erratum 01"
    assert VW.label_of("docs/design/notes.md") == "notes"


# ---------------------------------------------------------------------------------------------- the config

def test_sel088_the_dispatch_block_validates_verdict_work(tmp_path):
    config = yaml.safe_load((ROOT / "seldon.yaml").read_text(encoding="utf-8"))
    cfg = D.load_dispatch_config(ROOT, copy.deepcopy(config))
    # SEL-100 added `stalled_after_s` and `registration_verify_timeout_s` (REVIEW-008 F-04, F-07).
    # SEL-130 (AD-036-R45): off by default; the dispatcher files no verdict work by itself.
    assert cfg[VW.CONFIG_KEY] == {"enabled": False, "max_filings_per_note": 2, "spend_tokens": 150_000, "prefix": None,
                                  "stalled_after_s": 86_400, "registration_verify_timeout_s": 600}
    for bad in ({"max_filings_per_note": 0}, {"enabled": "yes"}, {"prefix": "sel"}, {"spend": 1}, []):
        broken = copy.deepcopy(config)
        broken["dispatch"][VW.CONFIG_KEY] = bad
        with pytest.raises(D.DispatchConfigError, match="verdict_work"):
            D.load_dispatch_config(ROOT, broken)


def test_sel088_both_passes_run_the_verdict_work_stage():
    """REVIEW-001 F-07's lesson: the held alarm ran in the serial pass alone. The stage is in both."""
    from seldon.commands import dispatch as S
    from seldon.commands import dispatch_worktree as W
    assert "_verdict_work(" in inspect.getsource(S._pass)
    assert "_verdict_work(" in inspect.getsource(W.pass_parallel)


def test_sel088_the_new_events_are_audit_only_for_replay():
    from seldon.core.sync import _AUDIT_ONLY_EVENT_TYPES
    assert {VW.EVENT_FILED, VW.EVENT_EXHAUSTED, VW.EVENT_REFUSED} <= _AUDIT_ONLY_EVENT_TYPES


# ------------------------------------------------------------------------------------------ Part B, kept

def test_sel088_newest_verdict_wins_on_the_same_bytes_kept_with_its_reason():
    """Part B kept the rule: a re-run that cannot reach its evidence any more fails, and the newer verdict governs, as
    hazbrief-mcp's DN-019 did on 2026-11-08 (`docs/evidence/sel088/held_fail_cases.md` §2). The work it needs is now
    filed (this task's Part A); the verdict is not made sticky."""
    def line(verdict):
        return json.dumps({"type": pa.VERDICT_EVENT, "payload": {"note": NOTE, "sha256": "e26b", "verdict": verdict,
                                                                  "problems": [] if verdict == "pass" else ["x"]}})
    for seq, ok in ((["pass", "fail"], False), (["pass", "fail", "pass"], True), (["fail", "pass"], True)):
        have = pa.verdicts_from_lines([line(v) for v in seq], "t")
        assert pa.judge(NOTE, "e26b", have)["ok"] is ok, seq


# ----------------------------------------------------------------------------- the filing, end to end

@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_sel088_a_held_fail_gets_one_registered_verdict_task_then_is_escalated_after_the_cap(tmp_path, monkeypatch):
    from seldon.commands import dispatch as S
    from seldon.config import get_neo4j_driver
    from seldon.core.events import read_events
    from tests.test_cc_register_commits_note import _git, _status, make_repo, seldon_cc_register
    from tests.test_sel084_registration_records_a_missing_verdict import ADDENDUM, BASE, TASK, _addendum, _task

    # SEL-084's project: a BASELINE base note, and a failing addendum committed through the hook (addenda are exempt).
    repo = make_repo(tmp_path, monkeypatch)
    d = repo["dir"]
    (d / BASE).write_text("# AD-098 a baseline note\n\nWritten before the gate.\n", encoding="utf-8")
    (d / "docs/design/AD-036_baseline.txt").write_text(f"docs/design/OLD.md\n{BASE}\n", encoding="utf-8")
    _git(d, "add", "-A")
    _git(d, "commit", "-qm", "a baseline note")
    sha = _addendum(repo, passing=False)
    _task(repo)
    out = seldon_cc_register(TASK, project_dir=str(d))
    assert f"UNVERIFIED: {ADDENDUM}" in out, out           # R37 recorded the FAIL; c14 holds the task
    rows = [{"candidate": True, "task_id": "held-task", "name": "probe", "source_file": TASK,
             "criteria": {"c14": {"unverified": D.governing_unverified(d, d / TASK), "ok": False}}}]
    # SEL-130 (AD-036-R45): verdict work is opt-in now; this test opts in to exercise the filing.
    cfg = {VW.CONFIG_KEY: VW.load_settings({"prefix": "SEL", "enabled": True}), "notify": None}
    driver = get_neo4j_driver(repo["config"])
    database = repo["config"]["neo4j"]["database"]

    def tasks_now():
        return sorted(p.name for p in (d / "cc_tasks").glob("*_SEL-0*.md"))

    def set_state(task_id, state):
        with driver.session(database=database) as s:
            s.run("MATCH (t:ResearchTask {artifact_id: $id}) SET t.state = $state", id=task_id, state=state)

    def kinds(t):
        return [e for e in read_events(d) if e.get("event_type") == t]

    try:
        first = S._verdict_work(d, None, cfg, rows, driver, database, dry_run=False)
        assert len(first["filed"]) == 1
        filed = first["filed"][0]
        assert tasks_now() == [Path(filed["rel_path"]).name] and filed["rel_path"].startswith("cc_tasks/")
        assert _status(repo, "cc_tasks") == "", "registration committed the filed task"
        # The filed task is registered and NOT held by c14; the held task is still held: nothing is waived.
        assert D.governing_unverified(d, d / filed["rel_path"]) == []
        assert [r["note"] for r in D.governing_unverified(d, d / TASK)] == [ADDENDUM]
        # SEL-095 (AD-036-R40): the addendum's verdict is its family's, recorded under its base note.
        fam = pa.verdicts(d, repo["config"])[BASE][pa._sha((d / BASE).read_bytes())]
        assert fam["verdict"] == "fail" and {"path": ADDENDUM, "sha256": sha} in fam["addenda"]
        assert (d / TASK).read_text(encoding="utf-8").count(ADDENDUM) == 1, "the held task's file is untouched"
        [ev] = kinds(VW.EVENT_FILED)
        # SEL-100 (REVIEW-008 F-01): the work is the family's, keyed by its base and the bytes of every member.
        assert ev["payload"]["note"] == BASE and ev["payload"]["sha256"] == VW.family_sha256(d, [BASE, ADDENDUM])
        assert ev["payload"]["task_id"] == filed["task_id"] and ev["payload"]["held_tasks"] == ["held-task"]

        # A second pass while the verdict task is open files nothing.
        assert S._verdict_work(d, None, cfg, rows, driver, database, dry_run=False)["filed"] == []
        assert len(tasks_now()) == 1
        # Ended without a pass: one more filing (the cap is 2), then escalation, once.
        set_state(filed["task_id"], "completed")
        second = S._verdict_work(d, None, cfg, rows, driver, database, dry_run=False)
        assert len(second["filed"]) == 1 and len(tasks_now()) == 2
        set_state(second["filed"][0]["task_id"], "completed")
        third = S._verdict_work(d, None, cfg, rows, driver, database, dry_run=False)
        assert third["filed"] == [] and len(third["exhausted"]) == 1 and len(tasks_now()) == 2
        assert S._verdict_work(d, None, cfg, rows, driver, database, dry_run=False)["exhausted"] == []
        [ex] = kinds(VW.EVENT_EXHAUSTED)
        assert ex["payload"]["owner"] == "person" and ex["payload"]["filed"] == [
            filed["task_id"], second["filed"][0]["task_id"]]
        # A dry run, or the stage switched off, files nothing.
        set_state(second["filed"][0]["task_id"], "completed")
        off = {VW.CONFIG_KEY: VW.load_settings({"prefix": "SEL", "enabled": False}), "notify": None}
        assert S._verdict_work(d, None, off, rows, driver, database, dry_run=False)["filed"] == []
        assert S._verdict_work(d, None, cfg, rows, driver, database, dry_run=True)["filed"] == []
    finally:
        driver.close()
