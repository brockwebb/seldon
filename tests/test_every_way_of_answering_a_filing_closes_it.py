"""SEL-342 (filings a5da8238 and c5d8f1b8; AD-036-R16 and R17 as amended by AD-036 ADDENDUM 36): a filing closes when
the work that answers it merges, whichever way the answer was recorded.

- a5da8238: arnold 7420c207 had no `**Answers:**` header; its session named two filings with `seldon cc return
  --answers` on its branch. The merge read only the header, so both stayed open.
- c5d8f1b8: SEL-110 answered a filing and was superseded by its replay, whose file had no header. Nothing carried the
  answer to the replay, so no return was owed and the filing stayed open.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from seldon.commands import dispatch_worktree as W
from seldon.commands.cc import register_task_file
from seldon.commands.task import task_group
from seldon.core import returns as RT
from seldon.core.artifacts import walk_to_completed
from tests.dispatch_scaffold import run_cli
from tests.test_dispatch_stuck_and_journal import domain_config  # noqa: F401  (fixture)
from tests.test_sel008_cross_project_waits_and_block_reason import other_db  # noqa: F401  (fixture)
from tests.test_sel013r_answers_files_its_return import _config, _invoke, _repo
from tests.test_sel023_filing_kind_hand_dispatch_file_and_push import RESULT, _numbered_consumer_task, _prop, _write
from tests.test_sel074_four_filings import _filing, _returns_in, pair  # noqa: F401  (fixture)
from tests.test_sel111_return_closes_at_merge import _to, _worktree
from tests.testdb import TEST_DATABASE

pytestmark = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

ONE = "2026-12-24_consumer_filing_one"
TWO = "2026-12-24_consumer_filing_two"


class Shop:
    """The producer and its consumer, with the acts these tests repeat."""

    def __init__(self, producer: Path, consumer: Path, driver, dc):
        self.producer, self.consumer, self.driver, self.dc = producer, consumer, driver, dc
        _numbered_consumer_task(consumer, driver, dc)

    def filing(self, stem: str, filed_by: str = "consumer") -> str:
        return _filing(self.producer, self.driver, self.dc, stem, filed_by)

    def task(self, code: str, answers: str = "", result: str | None = RESULT) -> tuple:
        rel = f"cc_tasks/2026-12-24_{code}_a_task.md"
        body = (f"# {code}: a task\n\n**Spend:** zero.\n**Network:** none.\n**After:** none\n"
                + (f"**Answers:** {answers}\n" if answers else "") + "\n## 1. x\n")
        out = register_task_file(project_dir=self.producer, config=_config(self.producer), driver=self.driver,
                                 database=TEST_DATABASE, domain_config=self.dc, session_id=None, actor="cc",
                                 task_path=_write(self.producer, rel, body), allow_untracked=True)
        if result is not None:
            _write(self.producer, rel.replace(".md", "_RESULT.md"), result)
        return rel, out["artifact_id"]

    def prop(self, tid: str, key: str):
        return _prop(self.driver, tid, key, TEST_DATABASE)

    def to(self, tid: str, *states) -> None:
        _to(self.driver, self.dc, self.producer, tid, *states)

    def complete(self, tid: str) -> None:
        self.to(tid, "accepted", "in_progress")
        walk_to_completed(project_dir=self.producer, driver=self.driver, database=TEST_DATABASE,
                          domain_config=self.dc, artifact_id=tid, current_state="in_progress", actor="dispatcher",
                          session_id=None)

    def merge(self, rel: str, tid: str):
        return W.file_return_at_merge(self.producer, _config(self.producer), {
            "task_id": tid, "source_file": rel, "result_path": rel.replace(".md", "_RESULT.md")})

    def supersede(self, old: str, new: str):
        return self.cli("supersede", old, "--reason", "replayed", "--superseded-by", new)

    def cli(self, *argv):
        return run_cli(self.producer, task_group, list(argv))

    def owed(self, rel: str, tid: str):
        return RT.completion_refusal(self.producer, _config(self.producer), self.producer / rel, tid)


@pytest.fixture
def shop(pair, neo4j_driver, domain_config):  # noqa: F811
    return Shop(*pair, neo4j_driver, domain_config)


# ------------------------------------------------ a5da8238: the session named the filings, the task file does not

def _answered_on_a_branch(shop):
    filings = [shop.filing(ONE), shop.filing(TWO)]
    rel, tid = shop.task("SEL-905")
    shop.to(tid, "accepted", "in_progress")
    wt = _worktree(shop.producer, "headerless")
    out = RT.write_return(wt, _config(shop.producer), wt / rel, tid, answers=[f"producer:{ONE}", f"producer:{TWO}"])
    assert out.get(RT.FILINGS_CLOSE_AT_MERGE) is True, out
    return filings, rel, tid


def test_filings_named_only_by_the_sessions_return_close_at_the_merge(shop):
    filings, rel, tid = _answered_on_a_branch(shop)
    assert [shop.prop(f, "state") for f in filings] == ["proposed", "proposed"]
    got = shop.merge(rel, tid)
    assert got["status"] == "filed_by_session" and got["filings_closed"] == filings, got
    assert [shop.prop(f, "state") for f in filings] == ["completed", "completed"]
    assert shop.prop(filings[0], RT.CLOSED_BY_TASK) == f"producer:{tid}"


def test_a_task_that_answers_nothing_does_nothing_at_its_merge(shop):
    rel, tid = shop.task("SEL-905")
    assert shop.merge(rel, tid) is None
    assert shop.owed(rel, tid) is None
    assert _returns_in(shop.consumer) == []


def test_a_closing_that_fails_there_is_recorded_and_does_not_undo_the_merge(shop, monkeypatch, capsys):
    filings, rel, tid = _answered_on_a_branch(shop)

    def refuse(*_a, **_k):
        raise RuntimeError("the walk was refused")
    monkeypatch.setattr(RT, "_close_each", refuse)
    got = shop.merge(rel, tid)
    assert got["close_error"] == "RuntimeError: the walk was refused" and "refusal" not in got, got
    assert "did not close at the merge" in capsys.readouterr().err
    assert shop.prop(filings[0], "state") == "proposed"


# ------------------------------------------------ c5d8f1b8: the replaced task's answer goes to the task that replaces it

def test_the_replacing_task_carries_the_filings_and_owes_the_return(shop):
    one, two = shop.filing(ONE), shop.filing(TWO)
    _rel, old = shop.task("SEL-905", f"producer:{ONE}, producer:{TWO}")
    rel, new = shop.task("SEL-906")
    out = shop.supersede(old, new)
    assert out.exit_code == 0, out.output
    assert shop.prop(new, RT.PROPERTY) == f"producer:{one}, producer:{two}", "each named once"
    assert one[:8] in out.output and two[:8] in out.output and new[:8] in out.output, out.output
    assert RT.RETURN_UNFILED in shop.owed(rel, new), "its completion waits for the return, as the first task's did"

    got = shop.merge(rel, new)                      # the finish writes the return from the replay's RESULT
    assert got["status"] == "written" and "refusal" not in got, got
    assert shop.owed(rel, new) is None
    assert [shop.prop(f, "state") for f in (one, two)] == ["completed", "completed"]
    assert len(_returns_in(shop.consumer)) == 1


def test_what_only_the_old_files_header_names_is_carried_too(shop):
    """A task registered before its header was recorded: the property is absent and the file still says it."""
    one, two = shop.filing(ONE), shop.filing(TWO)
    rel, old = shop.task("SEL-905", f"producer:{ONE}")
    _write(shop.producer, rel, (shop.producer / rel).read_text().replace(
        f"producer:{ONE}", f"producer:{ONE}, producer:{TWO}"))
    _rel, new = shop.task("SEL-906")
    assert shop.supersede(old, new).exit_code == 0
    assert shop.prop(new, RT.PROPERTY) == f"producer:{one}, producer:{two}"


@pytest.mark.parametrize("way", ["mcp", "update"])
def test_every_command_that_supersedes_carries_them(shop, way):
    one = shop.filing(ONE)
    _rel, old = shop.task("SEL-905", f"producer:{ONE}")
    _rel, new = shop.task("SEL-906")
    if way == "mcp":
        from seldon.mcp_server import seldon_task_supersede
        said = seldon_task_supersede(old, "replayed", str(shop.producer), new)
    else:
        said = shop.cli("update", old, "--state", "superseded", "--reason", "replayed", "--superseded-by", new).output
    assert shop.prop(old, "state") == "superseded", said
    assert shop.prop(new, RT.PROPERTY) == f"producer:{one}"
    assert one[:8] in said, said


def test_a_filing_already_closed_is_not_carried(shop):
    shop.filing(ONE)
    two = shop.filing(TWO)
    rel, old = shop.task("SEL-905", f"producer:{ONE}")
    assert _invoke("return", rel).exit_code == 0                     # on main, so it closes ONE at once
    RT.record_answers(shop.producer, _config(shop.producer), old,
                      RT.resolve_all("", shop.producer, _config(shop.producer), values=f"producer:{TWO}"))
    _rel, new = shop.task("SEL-906")
    assert shop.supersede(old, new).exit_code == 0
    assert shop.prop(new, RT.PROPERTY) == f"producer:{two}"


def test_a_return_the_old_task_filed_does_not_stand_for_the_new_ones(shop):
    """The old return names a task whose branch never merged, so the replay owes its own, and the command says which
    return in the consumer is left over."""
    one = shop.filing(ONE)
    rel, old = shop.task("SEL-905", f"producer:{ONE}")
    shop.to(old, "accepted", "in_progress")
    wt = _worktree(shop.producer, "kept")
    RT.write_return(wt, _config(shop.producer), wt / rel, old)
    (left,) = _returns_in(shop.consumer)
    rel2, new = shop.task("SEL-906")
    out = shop.supersede(old, new)
    assert left in out.output, out.output
    assert shop.prop(new, RT.PROPERTY) == f"producer:{one}"
    assert RT.RETURN_UNFILED in shop.owed(rel2, new)


def test_a_replacement_that_answers_another_repository_does_not_carry_them(shop, tmp_path, other_db):  # noqa: F811
    """One task has one return, so it cannot answer two repositories. The supersede stands and says what stays open."""
    _repo(tmp_path / "third", "third", other_db)
    one = shop.filing(ONE)
    two = shop.filing(TWO, filed_by="third")
    _rel, old = shop.task("SEL-905", f"producer:{ONE}")
    _rel, new = shop.task("SEL-906", f"producer:{TWO}")
    out = shop.supersede(old, new)
    assert out.exit_code == 0 and shop.prop(old, "state") == "superseded", out.output
    assert shop.prop(new, RT.PROPERTY) == f"producer:{two}"
    assert one[:8] in out.output and "still open" in out.output, out.output


def test_a_finished_replacement_that_filed_its_return_closes_them_at_once(shop):
    """SEL-166 and SEL-221: no later merge would close them."""
    one, two = shop.filing(ONE), shop.filing(TWO)
    rel, new = shop.task("SEL-906", f"producer:{TWO}")
    assert _invoke("return", rel).exit_code == 0
    shop.complete(new)
    _rel, old = shop.task("SEL-905", f"producer:{ONE}")
    out = shop.supersede(old, new)
    assert out.exit_code == 0, out.output
    assert shop.prop(one, "state") == "completed", out.output
    assert shop.prop(one, RT.CLOSED_BY_TASK) == f"producer:{new}"
    assert shop.prop(new, RT.PROPERTY) == f"producer:{two}, producer:{one}"
    assert len(_returns_in(shop.consumer)) == 1


def test_a_finished_replacement_with_no_return_names_the_command_that_files_it(shop):
    """SEL-110 and SEL-122: the replay completed first. The command it names then works as printed."""
    one = shop.filing(ONE)
    rel, new = shop.task("SEL-906")
    shop.complete(new)
    _rel, old = shop.task("SEL-905", f"producer:{ONE}")
    out = shop.supersede(old, new)
    assert f"seldon cc return {rel}" in out.output, out.output
    assert shop.prop(one, "state") == "proposed"
    assert _invoke("return", rel).exit_code == 0
    assert shop.prop(one, "state") == "completed"


@pytest.mark.parametrize("dead", [True, False])
def test_filings_nobody_will_answer_are_named(shop, dead):
    """Superseded by a withdrawn task, or by nothing: the filing stays open, and the command says so."""
    one = shop.filing(ONE)
    _rel, old = shop.task("SEL-905", f"producer:{ONE}")
    args = ["supersede", old, "--reason", "overtaken"]
    if dead:
        _rel, new = shop.task("SEL-906")
        assert shop.cli("withdraw", new, "--reason", "wrong").exit_code == 0
        args += ["--superseded-by", new]
    out = shop.cli(*args)
    assert out.exit_code == 0 and one[:8] in out.output and "still open" in out.output, out.output
    if dead:
        assert shop.prop(new, RT.PROPERTY) is None


def test_an_unreadable_answer_never_stops_the_supersede(shop):
    """The old file's header no longer resolves: what the graph recorded is carried, and the rest is said."""
    one = shop.filing(ONE)
    rel, old = shop.task("SEL-905", f"producer:{ONE}")
    _write(shop.producer, rel, (shop.producer / rel).read_text().replace(ONE, "2026-12-24_no_such_filing"))
    _rel, new = shop.task("SEL-906")
    out = shop.supersede(old, new)
    assert out.exit_code == 0 and shop.prop(old, "state") == "superseded", out.output
    assert shop.prop(new, RT.PROPERTY) == f"producer:{one}"
    assert "no_such_filing" in out.output, out.output


def test_the_stop_gate_asks_the_replay_for_its_consumer_section(shop):
    """The session hears it while it can still write the section, as the first task's session would have."""
    shop.filing(ONE)
    _rel, old = shop.task("SEL-905", f"producer:{ONE}")
    rel, new = shop.task("SEL-906", result="# RESULT\n\nLanded.\n")
    shop.supersede(old, new)
    got = RT.answering_section(shop.producer, _config(shop.producer), (shop.producer / rel).read_text(),
                               shop.producer / rel.replace(".md", "_RESULT.md"), task_rel=rel, task_id=new)
    assert got["consumer"] == "consumer" and "## For consumer" in got["refusal"], got
