"""SEL-284 Part A (factory filing fae0daba, DIAG-033): a return is a session only when there is something to do.

1. A filing may say its filer wants no reply (`**Reply wanted:** no`). The return is then written closed at filing, as
   a `**Nothing to build:**` section's is (SEL-052), and the filing closes with it. A section that says the consumer
   must change something (`**Edit needed:** <what>`) makes a session whatever the filing's header says.
2. A return waits on its producer (AD-036-R35) and on what its section's `**After:**` names, never on whatever task the
   consumer registered last: 136 of 175 returns waited behind a task their text never named, 1,865 hours in all.

Decision: docs/design/AD-036_ADDENDUM_32_a_filing_says_whether_it_wants_a_reply.md.
"""
from __future__ import annotations

import pytest

from seldon.commands.cc import register_task_file
from seldon.core import dispatch as D
from seldon.core import returns as RT
from tests.test_sel008_cross_project_waits_and_block_reason import (  # noqa: F401  (fixtures)
    OTHER_DB, domain_config, other_db,
)
from tests.test_sel013r_answers_files_its_return import (  # noqa: F401  (fixtures)
    FILING_STEM, RESULT_WITH_SECTION, TASK_STEM, _answering_task, _config, _file_filing, _invoke, _result, consumer,
    producer,
)
from tests.test_sel052_returns import NOTHING_RESULT, _return_rel, _state
from tests.testdb import TEST_DATABASE

neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

NO_REPLY = "**Reply wanted:** no\n"
EDIT_RESULT = RESULT_WITH_SECTION.replace("**Spend:** est. 0.05M tokens.\n",
                                          "**Spend:** est. 0.05M tokens.\n**Edit needed:** re-pin `producer.pin`\n")


def _filing(producer, driver, dc, name: str, header: str = "") -> str:
    """A filing the consumer filed into the producer's own graph (AD-036-R17), with `header` in its header block."""
    f = producer / "cc_tasks" / f"2026-12-20_filing_from_consumer_{name}.md"
    f.write_text(f"# Filing from consumer: {name}\n\n**Kind:** filing\n**Filed by:** consumer\n{header}\nIt happened.\n",
                 encoding="utf-8")
    return register_task_file(project_dir=producer, config=_config(producer), driver=driver, database=TEST_DATABASE,
                              domain_config=dc, session_id=None, task_path=f, actor="cc",
                              allow_untracked=True)["artifact_id"]


def _answer(producer, consumer, driver, dc, filings: list, result: str) -> tuple:
    """One open consumer task, then the answering task, its RESULT and its return: `(rel, text, output, task id)`."""
    _file_filing(consumer, driver, dc)
    _f, out = _answering_task(producer, driver, dc, ", ".join(f"producer:{f[:8]}" for f in filings))
    _result(producer, result)
    done = _invoke("return", f"cc_tasks/{TASK_STEM}.md", "--to", "consumer")
    assert done.exit_code == 0, done.output
    rel = _return_rel(done.output)
    return rel, (consumer / rel).read_text(encoding="utf-8"), done.output, out["artifact_id"]


def _producer_state(driver, tid: str) -> str:
    with driver.session(database=TEST_DATABASE) as s:
        return s.run("MATCH (t:ResearchTask {artifact_id: $i}) RETURN t.state AS st", i=tid).single()["st"]


def _after(text: str) -> str:
    return next(x for x in text.splitlines() if x.startswith("**After:**"))[len("**After:**"):].strip()


# ---------------------------------------------------------------- whether the filer wants a reply

@neo4j_tests
def test_no_reply_wanted_closes_the_return_at_filing_and_closes_the_filing(neo4j_driver, producer, consumer,
                                                                           domain_config):
    filing = _filing(producer, neo4j_driver, domain_config, "a", NO_REPLY)
    rel, text, said, _tid = _answer(producer, consumer, neo4j_driver, domain_config, [filing], RESULT_WITH_SECTION)
    assert _state(neo4j_driver, rel) == "completed"
    assert "**Nothing to build:**" in text and "wants no reply" in text and _after(text) == "none"
    assert "## Part A" not in text and "1. Re-pin `producer.pin`" in text, "the answer itself is still on the record"
    assert "completed at filing" in said
    assert _producer_state(neo4j_driver, filing) == "completed"


@neo4j_tests
@pytest.mark.parametrize("header", ["", "**Reply wanted:** yes\n"], ids=["absent", "yes"])
def test_without_the_header_a_return_is_a_task_as_before(neo4j_driver, producer, consumer, domain_config, header):
    filing = _filing(producer, neo4j_driver, domain_config, "a", header)
    rel, text, _said, _tid = _answer(producer, consumer, neo4j_driver, domain_config, [filing], RESULT_WITH_SECTION)
    assert _state(neo4j_driver, rel) == "proposed"
    assert "**Nothing to build:**" not in text and "## Part A: apply it" in text


@neo4j_tests
@pytest.mark.parametrize("header", ["", NO_REPLY], ids=["absent", "no"])
def test_a_section_that_asks_for_an_edit_makes_a_session_either_way(neo4j_driver, producer, consumer, domain_config,
                                                                    header):
    filing = _filing(producer, neo4j_driver, domain_config, "a", header)
    rel, text, _said, _tid = _answer(producer, consumer, neo4j_driver, domain_config, [filing], EDIT_RESULT)
    assert _state(neo4j_driver, rel) == "proposed"
    assert "**Edit needed:** re-pin `producer.pin`" in text and "## Part A: apply it" in text


@neo4j_tests
def test_one_filing_that_wants_a_reply_keeps_the_return_a_task(neo4j_driver, producer, consumer, domain_config):
    quiet = _filing(producer, neo4j_driver, domain_config, "a", NO_REPLY)
    asks = _filing(producer, neo4j_driver, domain_config, "b")
    rel, _text, _said, _tid = _answer(producer, consumer, neo4j_driver, domain_config, [quiet, asks],
                                      RESULT_WITH_SECTION)
    assert _state(neo4j_driver, rel) == "proposed"


def test_the_header_is_yes_or_no_and_a_filing_with_another_value_is_refused(tmp_path):
    assert D.parse_reply(None) == {"wanted": True, "error": None}
    assert D.parse_reply("no")["wanted"] is False and D.parse_reply("`No`. The record is enough.")["wanted"] is False
    assert D.parse_reply("yes")["wanted"] is True
    f = tmp_path / "f.md"
    text = "# Filing from consumer: x\n\n**Kind:** filing\n**Filed by:** consumer\n**Reply wanted:** perhaps\n\nx\n"
    f.write_text(text, encoding="utf-8")
    assert [x["code"] for x in D.static_checks(f, None)["failures"]] == [D.REPLY_UNPARSABLE]
    f.write_text(text.replace("perhaps", "no"), encoding="utf-8")
    assert D.static_checks(f, None)["failures"] == []


def _section(headers: str) -> dict:
    return RT.consumer_section(f"## For consumer\n\n{headers}\n\n1. Do it.\n", {"consumer"})


def test_a_section_cannot_say_both_and_an_edit_names_itself():
    assert RT.section_refusal(_section("**Edit needed:** re-pin"), "consumer") is None
    both = RT.section_refusal(_section("**Edit needed:** re-pin\n**Nothing to build:** none"), "consumer")
    assert both and "Edit needed" in both and "Nothing to build" in both
    assert "names no edit" in RT.section_refusal(_section("**Edit needed:**"), "consumer")


# ---------------------------------------------------------------- what a return waits on

@neo4j_tests
def test_a_return_does_not_wait_behind_an_unrelated_open_task_and_still_waits_on_its_producer(
        neo4j_driver, producer, consumer, domain_config):
    filing = _filing(producer, neo4j_driver, domain_config, "a")
    rel, text, _said, tid = _answer(producer, consumer, neo4j_driver, domain_config, [filing], RESULT_WITH_SECTION)
    assert _after(text) == f"producer:{tid[:8]}", "the consumer's open HB-37 is not named; the unfinished producer is"
    with neo4j_driver.session(database=OTHER_DB) as s:
        assert s.run("MATCH (:ResearchTask)-[r:PRECEDES]->(t:ResearchTask {source_file: $f}) RETURN count(r) AS n",
                     f=rel).single()["n"] == 0


@neo4j_tests
def test_a_section_that_names_a_predecessor_is_waited_on_with_the_producer(neo4j_driver, producer, consumer,
                                                                           domain_config):
    filing = _filing(producer, neo4j_driver, domain_config, "a")
    named = RESULT_WITH_SECTION.replace("**Spend:**", f"**After:** {FILING_STEM}\n**Spend:**", 1)
    rel, text, _said, tid = _answer(producer, consumer, neo4j_driver, domain_config, [filing], named)
    assert _after(text) == f"{FILING_STEM}, producer:{tid[:8]}"
    assert text.count("**After:**") == 1


@neo4j_tests
def test_the_stop_gates_reading_refuses_an_after_that_names_no_task(neo4j_driver, producer, consumer, domain_config):
    """The merged finish would be refused at registration (`after_unresolved`), so the session hears it first."""
    _file_filing(consumer, neo4j_driver, domain_config)
    task, out = _answering_task(producer, neo4j_driver, domain_config)
    text = task.read_text(encoding="utf-8")
    named = {"task_rel": f"cc_tasks/{task.name}", "task_id": out["artifact_id"]}
    bad = RESULT_WITH_SECTION.replace("**Spend:**", "**After:** 2026-01-01_HB-1_never_registered\n**Spend:**", 1)
    reading = RT.answering_section(producer, _config(producer), text, _result(producer, bad), **named)
    assert reading["refusal"] and "After" in reading["refusal"] and "after_unresolved" in reading["refusal"]
    good = bad.replace("2026-01-01_HB-1_never_registered", FILING_STEM)
    assert RT.answering_section(producer, _config(producer), text, _result(producer, good), **named)["refusal"] is None


@neo4j_tests
def test_nothing_to_build_still_closes_whatever_the_filing_says(neo4j_driver, producer, consumer, domain_config):
    filing = _filing(producer, neo4j_driver, domain_config, "a", "**Reply wanted:** yes\n")
    rel, _text, _said, _tid = _answer(producer, consumer, neo4j_driver, domain_config, [filing], NOTHING_RESULT)
    assert _state(neo4j_driver, rel) == "completed"


# ---------------------------------------------------------------- a finding names its task

def test_a_returns_part_asks_for_the_task_that_carries_a_finding():
    a = RT.Answered(project="consumer", ref="x", root=None, artifact_id="a" * 36, source_file=None)
    text = RT.render(token="HB-1", title="t", producer="p", task_id="b" * 36, task_token=None, task_rel="t",
                     result_rel="r", commit=None, where="w", answered=a, after=None, headers={}, body="x", date="d")
    assert "`## Filed`" in text
