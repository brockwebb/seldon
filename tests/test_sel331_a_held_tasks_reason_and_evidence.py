"""SEL-331 (REVIEW-023 F-01, F-03, F-04, F-05): a held task's reason is written once and only when it is read, the
stored record its evidence names is looked up, and `cut-over --back` puts a store back as it was.

`cc_tasks/2026-12-27_SEL-331_a_held_tasks_reason_is_written_once_and_its_evidence_is_looked_up_and_a_store_comes_back_as_it_was.md`.
The first five tests came red from the review's `red_tests_queued.py`; the rest hold what must not change beside them.
"""
from __future__ import annotations

import json
import shlex
import sys

import pytest

from seldon.commands import dispatch_worktree as W
from seldon.commands.cc import cc_group
from seldon.core import completion_gate as CG
from seldon.core import dispatch as D
from seldon.core import gate_record as GR
from seldon.core import returns as RT
from tests.dispatch_scaffold import git, make_project, run_cli
from tests.test_a_merged_task_completes_when_its_return_is_filed import (  # noqa: F401  (fixtures)
    REL, Held, _event, _no_api_key, _stop_gate, domain_config, held, neo4j_tests, other_db, read_events)
from tests.test_an_ignored_event_store_keeps_its_sessions_lines import _seeded
from tests.test_sel103_cut_over import STORE, _cut, _placement, _tracked_project, _union_line

MISSING = "00000000-0000-4000-8000-000000000000"
LEDGER = "ledger/passes.jsonl"


def _in_head(p) -> bool:
    return STORE in git(p, "ls-tree", "-r", "--name-only", "HEAD").stdout.split()


# ---------------------------------------------------------------- F-01: the reason is written once

@neo4j_tests
def test_f01_a_refusal_ruled_short_is_written_once(held, monkeypatch):  # noqa: F811
    """The reason is cut at 400 characters; where the cut falls after a space, the stored reason never equalled it."""
    h = held(evidence=lambda p, tid: _stop_gate(p, tid, deferred=True))
    h.file_return(monkeypatch)
    h.act()
    said = len(read_events(h.p))
    h.act()
    assert len(read_events(h.p)) == said, "a refusal that has not changed is not written again"


def test_f01_the_reason_is_the_text_that_is_stored():
    reason = W.unfiled_block_reason("x" * 399 + " and more")
    assert reason == reason.strip()


# ---------------------------------------------------------------- F-03: a consumer that cannot be read changes nothing

@neo4j_tests
def test_f03_a_consumer_whose_checkout_is_gone_changes_nothing(held, monkeypatch, capsys):  # noqa: F811
    h = held()
    h.file_return(monkeypatch)
    before = h.prop("block_reason")
    said = len(read_events(h.p))
    moved = h.consumer.rename(h.consumer.with_name("consumer_moved_away"))
    (row,) = h.act()
    assert h.prop("state") == "blocked"
    assert h.prop("block_reason") == before, "a consumer that cannot be read says nothing new"
    assert len(read_events(h.p)) == said and "consumer" in row["error"]
    assert "no seldon.yaml at" in capsys.readouterr().err, "the pass says it, as it says a graph that is down"
    moved.rename(h.consumer)
    h.act()
    assert h.prop("state") == "completed", "the next pass reads it again"


@neo4j_tests
def test_f03_cc_complete_still_refuses_with_a_message(held, monkeypatch):  # noqa: F811
    h = held()
    h.file_return(monkeypatch)
    h.consumer.rename(h.consumer.with_name("consumer_moved_away"))
    res = run_cli(h.p, cc_group, ["complete", REL])
    assert res.exit_code == 1 and isinstance(res.exception, SystemExit), res.output
    assert "ERROR: return_unfiled: answers_unresolved" in res.output and "no seldon.yaml at" in res.output
    assert h.prop("state") == "blocked"


@neo4j_tests
def test_f03_the_mcp_complete_still_refuses_with_a_message(held, monkeypatch):  # noqa: F811
    from seldon.mcp_server import seldon_cc_complete
    h = held()
    h.file_return(monkeypatch)
    h.consumer.rename(h.consumer.with_name("consumer_moved_away"))
    said = seldon_cc_complete.__wrapped__(filepath=REL, project_dir=str(h.p))
    assert said.startswith("Error: return_unfiled: answers_unresolved") and "no seldon.yaml at" in said, said
    assert h.prop("state") == "blocked"


@neo4j_tests
def test_f03_a_header_that_does_not_resolve_is_still_a_refusal(held, monkeypatch):  # noqa: F811
    h = held()
    h.file_return(monkeypatch)
    task = h.p / REL
    task.write_text(task.read_text(encoding="utf-8").replace("**Answers:** proj:", "**Answers:** proj:no_such_"),
                    encoding="utf-8")
    (row,) = h.act()
    assert "answers_unresolved" in row["refusal"] and h.prop("block_reason") == row["refusal"]


@pytest.mark.parametrize("yaml_text", [None, "project: {name: gone}\n"], ids=["no_checkout", "no_database_named"])
def test_f03_a_filing_in_an_unreadable_consumers_graph_is_told_apart(tmp_path, yaml_text):
    """The other place a consumer is opened: the filing is in ITS graph (AD-036-R16). No graph is reached here."""
    p = tmp_path / "proj"
    (p / "cc_tasks").mkdir(parents=True)
    if yaml_text:
        (tmp_path / "gone").mkdir()
        (tmp_path / "gone" / "seldon.yaml").write_text(yaml_text, encoding="utf-8")
    task = p / "cc_tasks" / "t.md"
    task.write_text("# T\n\n**Answers:** gone:HB-1\n", encoding="utf-8")
    assert RT.completion_refusal(p, {}, task, "t").startswith("return_unfiled: answers_unresolved: Answers gone:HB-1")
    with pytest.raises(RT.ConsumerUnreadable, match="answers_unresolved: Answers gone:HB-1"):
        RT.completion_refusal(p, {}, task, "t", raise_unreadable=True)


# ---------------------------------------------------------------- F-04: a gate_recorded event is looked up

def _evidence(event: str, recorded: str = "c" * 40) -> dict:
    return {"source": "gate_record", "record": {"coverage": {
        "covered": True, "recorded": recorded, "recorded_kind": "gate_recorded", "recorded_event": event}}}


@neo4j_tests
def test_f04_a_gate_recorded_event_the_store_lacks_is_not_evidence(held):  # noqa: F811
    h = held(evidence=lambda p, tid: {"source": "gate_record", "record": {"coverage": {
        "recorded_kind": "gate_recorded", "recorded_event": MISSING}}})
    props, why = CG.merged_finish(h.p, "main", read_events(h.p), h.tid)
    assert props is None and MISSING in (why or ""), props


@neo4j_tests
@pytest.mark.parametrize("lines, passes", [
    ([["c" * 40, True]], True),
    ([["c" * 40, False], ["c" * 40, True]], True),
    ([["c" * 40, True], ["c" * 40, False]], False),
    ([["d" * 40, True]], False),
    ([], False),
], ids=["pass", "newest_passes", "newest_fails", "another_commit", "no_line"])
def test_f04_the_line_the_evidence_names_decides(held, lines, passes):  # noqa: F811
    h = held(evidence=lambda p, tid: _evidence(_event(p, GR.EVENT_RECORDED, {
        "task_id": tid, "outcome": "pass", "lines": lines})))
    props, why = CG.merged_finish(h.p, "main", read_events(h.p), h.tid)
    if passes:
        assert why is None and props["completion_gate_kind"] == "gate_recorded", why
    else:
        assert props is None and "gate_recorded" in why, props


@pytest.mark.parametrize("passed", [True, False])
def test_f04_what_record_pass_writes_is_what_is_read(tmp_path, passed):
    """The payload is the merge round's own: `record_pass` runs the declared command and reads its line."""
    program = ("import json, pathlib, subprocess; "
               "c = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip(); "
               f"f = pathlib.Path({LEDGER!r}); f.parent.mkdir(exist_ok=True); "
               f"f.open('a').write(json.dumps({{'commit': c, 'passed': {passed}}}) + chr(10))")
    p = make_project(tmp_path, dispatch_extra={"gate_record": {
        "command": f"{shlex.quote(sys.executable)} -c {shlex.quote(program)}", "ledger": LEDGER,
        "commit_field": "commit", "pass_field": "passed", "timeout_s": 60, "branch_line": "discard"}})
    cfg = D.load_dispatch_config(p)
    gr, tip = cfg["gate_record"], W.WT.rev(p, "HEAD")
    payload = W.record_pass(p, cfg, p, tip, gr, "t", None)
    assert payload["lines"] == [[tip, passed]], payload
    (ev,) = [e for e in read_events(p) if e["event_type"] == GR.EVENT_RECORDED]
    cov = W._coverage(p, cfg, p, tip, gr, "t")
    assert cov["covered"] is passed and cov["recorded_event"] == ev["event_id"], cov
    evidence = json.loads(json.dumps({"source": "gate_record", "record": {"coverage": cov, "ran": True}}))
    why = CG._record_refusal(read_events(p), evidence, "gate_recorded", ev["event_id"])
    assert (why is None) is passed, why


# ---------------------------------------------------------------- F-05: a store comes back as it was

def _also_ignored(tmp_path):
    p = _tracked_project(tmp_path)
    (p / ".gitignore").write_text((p / ".gitignore").read_text(encoding="utf-8") + "*.jsonl\n", encoding="utf-8")
    git(p, "commit", "-q", "-am", "test: an ignore rule that also matches the tracked store")
    assert _in_head(p)
    return p


def test_f05_a_tracked_store_that_an_ignore_rule_also_matches_comes_back_tracked(tmp_path):
    p = _also_ignored(tmp_path)
    before = (p / STORE).read_bytes()
    for _ in range(2):                       # a second cut-over is judged by itself, as the first was
        assert _cut(p).exit_code == 0
        assert not _in_head(p) and not _union_line(p)
        plan = _cut(p, "--back", "--dry-run").output
        assert f"{STORE} added" in plan and "ignores" not in plan, plan
        res = _cut(p, "--back")
        assert res.exit_code == 0 and _placement(p) == "working_tree", res.output
        assert _in_head(p), "it was tracked before the cut-over"
        assert _union_line(p) and git(p, "status", "--porcelain").stdout == ""
        assert git(p, "show", f"HEAD:{STORE}").stdout.encode("utf-8") == before
        assert "git ignores" not in git(p, "log", "-1", "--format=%B").stdout


def test_f05_a_store_tracked_long_ago_and_ignored_at_the_cut_over_comes_back_ignored(tmp_path):
    """What it was is read at the cut-over's own commit, not anywhere in the file's history."""
    p = _also_ignored(tmp_path)
    git(p, "rm", "-q", "--cached", STORE)
    git(p, "commit", "-q", "-m", "test: the store is no longer tracked")
    assert _cut(p).exit_code == 0
    assert "git ignores" in _cut(p, "--back", "--dry-run").output
    assert _cut(p, "--back").exit_code == 0
    assert (p / STORE).is_file() and not _in_head(p) and git(p, "status", "--porcelain").stdout == ""


def test_f05_an_ignored_store_whose_rule_is_gone_comes_back_committed(tmp_path):
    """Nothing hides it any more, so leaving it out of the commit would leave the tree dirty."""
    p = _seeded(tmp_path)
    assert _cut(p).exit_code == 0
    kept = [ln for ln in (p / ".gitignore").read_text(encoding="utf-8").splitlines()
            if ln.strip() not in (STORE, "*.jsonl")]
    (p / ".gitignore").write_text("\n".join(kept) + "\n", encoding="utf-8")
    git(p, "commit", "-q", "-am", "test: the ignore rule is removed")
    assert _cut(p, "--back").exit_code == 0
    assert _in_head(p) and git(p, "status", "--porcelain").stdout == ""


def test_f05_a_history_that_cannot_be_read_is_a_refusal_and_writes_nothing(tmp_path, monkeypatch):
    from seldon.core import event_ref as ER
    p = _also_ignored(tmp_path)
    assert _cut(p).exit_code == 0
    real = ER._git
    monkeypatch.setattr(ER, "_git", lambda d, *a, **k: real(d, "log", "no-such-rev") if a[0] == "log" else real(d, *a, **k))
    for args in (("--back", "--dry-run"), ("--back",)):
        res = _cut(p, *args)
        assert res.exit_code == 1 and "cannot tell whether" in res.output, res.output
    assert not (p / STORE).exists() and _placement(p) == "common_dir"


def test_f05_the_help_says_both_cases():
    from seldon.commands.events import events_cut_over
    said = " ".join(next(o.help for o in events_cut_over.params if o.name == "back").split())
    assert "tracked" in said and "ignore" in said, said
