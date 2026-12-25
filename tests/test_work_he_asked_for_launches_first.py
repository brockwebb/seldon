"""SEL-295 Part A (AD-034 ADDENDUM 52): work he asked for launches before work the factory files for itself.

FAC-595, a trial he asked for, waited behind seven tasks the factory had filed for itself, because the order knew only
when each was filed. The class is read from the task file's author line and named once, in configuration.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from seldon.commands.dispatch import dispatch_group
from seldon.core import asked_first as AF
from seldon.core import dispatch as D
from seldon.core import fix_first as FF
from seldon.core import lane as LN
from seldon.core.events import read_events
from tests.dispatch_scaffold import add_task, git, make_project, register, run_cli, write_stub
from tests.test_a_serial_pass_blocks_a_claim_whose_supervisor_is_gone import dc  # noqa: F401
from tests.test_sel162_a_recurring_faults_fix_launches_first import LINE, _class, _register

ON = AF.load(None)
HIS = "**Authored by:** Desktop thread FCT-37 (the factory coordinator), on his words of 07:46 EST."
OURS = "**Authored by:** factory OODA-564 (a dispatched check-in), change 2, quoting a Desktop thread's note."


def _file(tmp: Path, name: str, *headers: str) -> str:
    rel = f"cc_tasks/{name}.md"
    (tmp / "cc_tasks").mkdir(exist_ok=True)
    (tmp / rel).write_text("\n".join([f"# {name}", "", "**Status:** proposed", *headers, "", "## Part A", "", "x\n"]))
    return rel


def _row(tid: str, at: int, source: str | None = None) -> dict:
    return {"task_id": tid, "name": tid, "created_at": f"2026-12-24T{at:02d}:00:00Z", "source_file": source,
            "candidate": True, "eligible": True}


# ======================================================================================== who he speaks to

@pytest.mark.parametrize("line", [
    HIS,
    "**Date:** 2026-12-24. **Authored by:** Desktop thread FCT-37, from FCT-36's handoff, item 3.",
    "**Author:** Desktop thread FCT-29 (the coordinator), 2026-12-17 23:10 EST, on the operator's word.",
    "**Date:** 2026-12-23. **Authored by:** a Claude app thread, on the operator's word of 21:40 EST.",
    "**Author:** factory coordinator, Desktop thread FCT-22, 2026-12-11 23:35 EST, on the operator's words.",
    "**Authored by:** the factory coordinator (Desktop thread FCT-9; F-044, DN-003).",
])
def test_every_form_of_a_thread_he_speaks_in_is_his(line):
    assert AF.judge(f"# T\n\n{line}\n\n## Part A\n", ON)


@pytest.mark.parametrize("line", [
    OURS,
    "**Authored by:** factory coordinator, check-in OODA-344 (changes 2 and 6), on the operator's words: \"go\".",
    "**Authored by:** factory DIAG-039 (a read-only diagnosis), quoting what he told a Desktop thread.",
    "**Author:** REVIEW-018 (a dispatched session that did not write the reviewed code), 2026-12-24.",
    "**Author:** `seldon cc return`, 2026-12-24, for a Desktop thread's filing.",
    "**Author:** scripts/coordinator_tick.py (the tick), after a Desktop thread ended.",
    "**Author:** Desktop threads-watch.",
    "**Status:** proposed",
])
def test_a_check_in_a_review_a_diagnosis_a_return_or_the_tick_is_never_his(line):
    assert AF.judge(f"# T\n\n{line}\n\n## Part A\n\n{HIS}\n", ON) is None


# ======================================================================================== the order

def test_the_order_is_lane_finished_work_recurring_fix_asked_then_the_rest(tmp_path):
    rows = [_row("rest-1", 1, _file(tmp_path, "rest-1", OURS)), _row("rest-2", 2, _file(tmp_path, "rest-2")),
            _row("his-1", 3, _file(tmp_path, "his-1", HIS)), _row("his-2", 4, _file(tmp_path, "his-2", HIS)),
            _row("fix", 5), _row("kept", 6), _row("OODA-9", 7)]
    assert AF.annotate(rows, tmp_path, ON) == {"his-1", "his-2"}
    lane = LN.load_lane({"name_pattern": "^OODA-", "writes": ["notes/"]})
    out = D.fifo(list(reversed(rows)), lane, first={"kept"}, fixes={"fix"})
    assert [(r["task_id"], r[D.ORDER_KEY]) for r in out] == [
        ("OODA-9", "coordination_lane"), ("kept", "finished_work"), ("fix", "recurring_fix"),
        ("his-1", "asked_for"), ("his-2", "asked_for"), ("rest-1", "first_filed"), ("rest-2", "first_filed")]
    assert D.order_line(out) == ("order: coordination_lane OODA-9; finished_work kept; recurring_fix fix; "
                                 "asked_for his-1, his-2; then 2 by when they were filed (AD-034 ADDENDUM 52)")


def test_a_task_of_his_that_is_also_finished_work_or_a_fix_keeps_the_earlier_place(tmp_path):
    rows = [_row("his", 1, _file(tmp_path, "his", HIS)), _row("his-kept", 2, _file(tmp_path, "his-kept", HIS)),
            _row("kept", 3)]
    AF.annotate(rows, tmp_path, ON)
    assert [r["task_id"] for r in D.fifo(rows, None, first={"his-kept", "kept"})] == ["his-kept", "kept", "his"]


def test_turned_off_nothing_is_read_and_the_order_is_first_filed(tmp_path):
    rows = [_row("rest", 1, _file(tmp_path, "rest")), _row("his", 2, _file(tmp_path, "his", HIS))]
    assert AF.annotate(rows, tmp_path, AF.load(False)) == set() and AF.ROW_KEY not in rows[1]
    out = D.fifo(rows)
    assert [r["task_id"] for r in out] == ["rest", "his"] and D.order_line(out) is None


# ======================================================================================== configuration

def _config(p: Path, **dispatch) -> dict:
    path = p / "seldon.yaml"
    conf = yaml.safe_load(path.read_text(encoding="utf-8"))
    conf["dispatch"].update(dispatch)
    path.write_text(yaml.safe_dump(conf), encoding="utf-8")
    return D.load_dispatch_config(p)


def test_both_classes_are_on_with_no_line_in_the_project_and_a_key_turns_each_off(tmp_path):
    p = make_project(tmp_path)
    assert not {AF.KEY, FF.KEY} & set(yaml.safe_load((p / "seldon.yaml").read_text())["dispatch"])
    cfg = D.load_dispatch_config(p)
    assert cfg[AF.KEY]["authors"] == list(AF.AUTHORS_DEFAULT)
    assert cfg[FF.KEY]["min_seen"] == FF.MIN_SEEN_DEFAULT
    assert cfg[FF.KEY]["register_path"].resolve() == (p.parent / "factory/state/failure_classes.json").resolve()
    off = _config(p, asked_first=False, recurring_fix_first=False)
    assert off[AF.KEY] is False and off[FF.KEY] is False
    # A second load of the loaders' own output leaves each as it was (SEL-074's trap).
    assert AF.load(off[AF.KEY]) is False and FF.load(off[FF.KEY], base=p) is False
    assert AF.load(cfg[AF.KEY])["authors"] == cfg[AF.KEY]["authors"]


def test_a_project_may_name_its_own_threads_and_a_malformed_class_is_refused(tmp_path):
    p = make_project(tmp_path)
    cfg = _config(p, asked_first={"authors": ["Arnold's thread"]})
    assert AF.judge("# T\n\n**Author:** Arnold's thread 4\n", cfg[AF.KEY])
    assert AF.judge(f"# T\n\n{HIS}\n", cfg[AF.KEY]) is None
    for bad in ({"authors": []}, {"authors": "Desktop thread"}, {"authors": [""]}, {"priority": 3}, ["x"], 3):
        with pytest.raises(D.DispatchConfigError, match="asked_first"):
            _config(p, asked_first=bad)


def test_a_fix_for_a_recurred_fault_goes_first_in_a_project_that_says_nothing(tmp_path):
    (tmp_path / "proj" / "x").mkdir(parents=True)
    p = make_project(tmp_path / "proj" / "x")
    (p.parent / "factory" / "state").mkdir(parents=True)
    _register(p.parent / "factory" / "state" / "failure_classes.json", [_class("kind:stuck:dirty_tree:other", 3)])
    rows = [_row("old", 1, _file(p, "old")), _row("fix", 2, _file(p, "fix", f"**Failure class:** {LINE}"))]
    assert FF.annotate(rows, p, D.load_dispatch_config(p)[FF.KEY]) == {"fix"}


# ======================================================================================== a pass, and status

@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_a_pass_launches_his_task_first_and_it_and_status_say_why(tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)
    p = make_project(tmp_path)
    add_task(p, "ours", OURS + "\n")
    add_task(p, "his", HIS + "\n")
    write_stub(p, {n: {"write": {f"out/{n}.txt": "x\n"}} for n in ("ours", "his")})
    ours = register(p, neo4j_driver, dc, "ours", "2026-12-24T01:00:00Z")
    his = register(p, neo4j_driver, dc, "his", "2026-12-24T12:59:00Z")
    status = run_cli(p, dispatch_group, ["status"]).output
    assert status.index(his[:8]) < status.index(ours[:8]), status
    assert "order: asked_for (Desktop thread FCT-37" in status and "order: first_filed\n" in status, status
    rows = {r["task_id"]: r for r in json.loads(run_cli(p, dispatch_group, ["status", "--json"]).output)["tasks"]}
    assert rows[his][D.ORDER_KEY] == "asked_for" and rows[ours][D.ORDER_KEY] == "first_filed"
    res = run_cli(p, dispatch_group, ["once"])
    assert [e["payload"]["task_id"] for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED] == [his], res.output
    assert f"order: asked_for {his[:8]}; then 1 by when they were filed" in res.output, res.output
    lines = res.output.splitlines()
    at = next(i for i, ln in enumerate(lines) if ln.startswith(f"launching {his[:8]}"))
    assert lines[at + 1] == "  order: asked_for", res.output
    assert git(p, "show", "main:out/his.txt").stdout == "x\n"
