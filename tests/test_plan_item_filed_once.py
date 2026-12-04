"""SEL-133 Part A (factory filing 35f96767): a second task registered for a plan item already filed is refused by name.

A task filed from a plan carries `**Plan:** <path>#<item>` (or `<repository>:<path>#<item>`) in its header block
(factory DN-017 D2, written by FAC-178's check-ins). Registration keyed a task by number and file only, so nothing
tied a task to the item it was filed for, and two tasks for one piece of work registered (SEL-090 and SEL-091, the
filing's instance; critical-thinking-ai's `the_book.md#W7` is named by two task files today). Registration now refuses
the second (`plan_item_taken`), naming the holder's number and id, the way AD-038-R13 refuses a number
(`number_taken`): one key, one effect.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from seldon.commands import cc
from seldon.core import filing as F
from seldon.core.artifacts import update_artifact
from tests.test_num001r_task_numbers_allocated import DOMAIN, repo  # noqa: F401  (fixture)
from tests.testdb import TEST_DATABASE

PLAN = "cc_tasks/plans/2026-12-02_the_book.md"


def _text(token: str, plan_line: str | None) -> str:
    head = f"# {token}: a piece of the plan\n\n**Date:** 2026-12-04\n"
    if plan_line is not None:
        head += f"{plan_line}\n"
    return head + "\n## Steps\n\nDo the thing.\n"


# ================================================================================================ the header grammar

@pytest.mark.parametrize("line,expect", [
    (f"**Plan:** {PLAN}#W7", (None, PLAN, "W7")),
    (f"**Plan:** factory:{PLAN}#W3", ("factory", PLAN, "W3")),
    (f"**Plan:**   {PLAN}#W12  ", (None, PLAN, "W12")),
])
def test_a_plan_header_is_read_as_its_full_reference(line, expect):
    ref = F.plan_item_of(_text("SEL-500", line), {}, home="seldon")
    assert (ref.project, ref.path, ref.item) == expect


def test_a_header_naming_its_own_repository_is_the_bare_reference():
    own = F.plan_item_of(_text("SEL-500", f"**Plan:** seldon:{PLAN}#W7"), {}, home="seldon")
    bare = F.plan_item_of(_text("SEL-501", f"**Plan:** {PLAN}#W7"), {}, home="seldon")
    assert own == bare and own.project is None


def test_no_plan_header_reads_nothing():
    assert F.plan_item_of(_text("SEL-500", None), {}, home="seldon") is None


def test_a_plan_line_below_the_header_block_is_not_the_header():
    text = _text("SEL-500", None) + f"\n**Plan:** {PLAN}#W7\n"
    assert F.plan_item_of(text, {}, home="seldon") is None


def test_an_unparsable_plan_header_is_refused_by_name():
    with pytest.raises(F.FilingError, match=F.PLAN_HEADER_UNPARSABLE):
        F.plan_item_of(_text("SEL-500", "**Plan:** the book, item seven"), {}, home="seldon")


# ================================================================================================ registration

neo4j = pytest.mark.usefixtures("neo4j_available", "clean_test_db")


def _register(repo: Path, driver, name: str, text: str) -> dict:
    p = repo / "cc_tasks" / name
    p.write_text(text, encoding="utf-8")
    config = yaml.safe_load((repo / "seldon.yaml").read_text(encoding="utf-8"))
    return cc.register_task_file(project_dir=repo, config=config, driver=driver, database=TEST_DATABASE,
                                 domain_config=DOMAIN, session_id=None, task_path=p, allow_untracked=True)


def _set_state(repo: Path, driver, artifact_id: str, state: str) -> None:
    update_artifact(project_dir=repo, driver=driver, database=TEST_DATABASE, artifact_id=artifact_id,
                    properties={"state": state}, actor="human", authority="accepted")


@neo4j
def test_a_second_task_for_a_filed_item_is_refused_naming_the_holder(repo, neo4j_driver):
    held = _register(repo, neo4j_driver, "2026-12-04_SEL-500_w7.md", _text("SEL-500", f"**Plan:** {PLAN}#W7"))
    with pytest.raises(ValueError, match=rf"{F.PLAN_ITEM_TAKEN}: .*W7.*SEL-500.*{held['artifact_id'][:8]}"):
        _register(repo, neo4j_driver, "2026-12-04_SEL-501_w7_again.md", _text("SEL-501", f"**Plan:** {PLAN}#W7"))
    # A refusal writes nothing.
    with neo4j_driver.session(database=TEST_DATABASE) as s:
        n = s.run("MATCH (t:ResearchTask) WHERE t.source_file ENDS WITH 'SEL-501_w7_again.md' RETURN count(t) AS n"
                  ).single()["n"]
    assert n == 0


@neo4j
def test_another_item_of_the_same_plan_registers(repo, neo4j_driver):
    _register(repo, neo4j_driver, "2026-12-04_SEL-500_w7.md", _text("SEL-500", f"**Plan:** {PLAN}#W7"))
    out = _register(repo, neo4j_driver, "2026-12-04_SEL-501_w8.md", _text("SEL-501", f"**Plan:** {PLAN}#W8"))
    assert out["artifact_id"] and not out["existing"]


@neo4j
def test_another_repositorys_plan_is_compared_on_the_full_reference(repo, neo4j_driver):
    _register(repo, neo4j_driver, "2026-12-04_SEL-500_w3.md", _text("SEL-500", f"**Plan:** factory:{PLAN}#W3"))
    # The same path and item in this repository's own plan is another item.
    out = _register(repo, neo4j_driver, "2026-12-04_SEL-501_w3_here.md", _text("SEL-501", f"**Plan:** {PLAN}#W3"))
    assert not out["existing"]
    # The same full reference is the same item.
    with pytest.raises(ValueError, match=F.PLAN_ITEM_TAKEN):
        _register(repo, neo4j_driver, "2026-12-04_SEL-502_w3_again.md",
                  _text("SEL-502", f"**Plan:** factory:{PLAN}#W3"))


@pytest.mark.parametrize("state", ["superseded", "withdrawn"])
@neo4j
def test_a_superseded_or_withdrawn_holder_frees_the_item(repo, neo4j_driver, state):
    held = _register(repo, neo4j_driver, "2026-12-04_SEL-500_w7.md", _text("SEL-500", f"**Plan:** {PLAN}#W7"))
    _set_state(repo, neo4j_driver, held["artifact_id"], state)
    out = _register(repo, neo4j_driver, "2026-12-04_SEL-501_w7_again.md", _text("SEL-501", f"**Plan:** {PLAN}#W7"))
    assert not out["existing"]


@neo4j
def test_an_r_refiling_of_an_open_holder_registers(repo, neo4j_driver):
    """AD-038-R13's re-filing: registered first, then the holder is superseded by it (supersede needs the new id)."""
    _register(repo, neo4j_driver, "2026-12-04_SEL-500_w7.md", _text("SEL-500", f"**Plan:** {PLAN}#W7"))
    out = _register(repo, neo4j_driver, "2026-12-04_SEL-500R_w7.md", _text("SEL-500R", f"**Plan:** {PLAN}#W7"))
    assert not out["existing"]


@neo4j
def test_a_task_with_no_plan_header_is_unchanged(repo, neo4j_driver):
    _register(repo, neo4j_driver, "2026-12-04_SEL-500_w7.md", _text("SEL-500", f"**Plan:** {PLAN}#W7"))
    out = _register(repo, neo4j_driver, "2026-12-04_SEL-501_other.md", _text("SEL-501", None))
    assert not out["existing"]


@neo4j
def test_re_registering_the_holders_own_file_is_not_a_second_task(repo, neo4j_driver):
    held = _register(repo, neo4j_driver, "2026-12-04_SEL-500_w7.md", _text("SEL-500", f"**Plan:** {PLAN}#W7"))
    again = _register(repo, neo4j_driver, "2026-12-04_SEL-500_w7.md", _text("SEL-500", f"**Plan:** {PLAN}#W7"))
    assert again["existing"] and again["artifact_id"] == held["artifact_id"]


@neo4j
def test_an_addendum_or_a_result_is_never_a_holder(repo, neo4j_driver):
    line = f"**Plan:** {PLAN}#W7"
    _register(repo, neo4j_driver, "2026-12-04_SEL-500_w7_ADDENDUM_01_more.md", _text("SEL-500", line))
    _register(repo, neo4j_driver, "2026-12-04_SEL-499_w6_RESULT.md", _text("SEL-499", line))
    out = _register(repo, neo4j_driver, "2026-12-04_SEL-501_w7.md", _text("SEL-501", line))
    assert not out["existing"]


@neo4j
def test_an_unparsable_header_refuses_registration(repo, neo4j_driver):
    with pytest.raises(ValueError, match=F.PLAN_HEADER_UNPARSABLE):
        _register(repo, neo4j_driver, "2026-12-04_SEL-500_w7.md", _text("SEL-500", "**Plan:** item seven"))
