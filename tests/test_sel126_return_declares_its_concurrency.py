"""SEL-126: a return written by `seldon cc return` declares itself not exclusive (filing 99960d24, factory).

`DEFAULT_HEADERS` wrote no `Exclusive` or `Touches`, and under `dispatch.concurrency: declared` the dispatcher reads a
task with neither as exclusive (AD-034-R1, `parse_concurrency`). Four factory returns (FAC-158, FAC-206, FAC-210,
FAC-223) each held factory's queue behind one long task. A return now carries `**Exclusive:** no` and a `**Touches:**`
naming its own evidence directory (`docs/evidence/<token, lower case, no hyphen>/`, factory FAC-200's form: `fac206`, `fac06r`). A `For <consumer>`
section or the producer's `returns.headers` that sets either header still overrides it.
"""
from __future__ import annotations

import pytest
import yaml

from seldon.core import dispatch as D
from seldon.core import returns as RT
from tests.test_sel008_cross_project_waits_and_block_reason import (  # noqa: F401  (fixtures)
    OTHER_DB, domain_config, other_db,
)
from tests.test_sel013r_answers_files_its_return import (  # noqa: F401  (fixtures)
    RESULT_WITH_SECTION, TASK_STEM, _answering_task, _file_filing, _git, _invoke, _result, consumer, producer,
)
from tests.test_sel052_returns import NOTHING_RESULT, _return_rel, _state

neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")


def _file(producer, consumer, neo4j_driver, domain_config, result_text=RESULT_WITH_SECTION):
    _file_filing(consumer, neo4j_driver, domain_config)
    _answering_task(producer, neo4j_driver, domain_config)
    _result(producer, result_text)
    filed = _invoke("return", f"cc_tasks/{TASK_STEM}.md", "--to", "consumer")
    assert filed.exit_code == 0, filed.output
    rel = _return_rel(filed.output)
    return rel, (consumer / rel).read_text(encoding="utf-8")


def _declared(text: str) -> dict:
    h = D.parse_concurrency_headers(text)
    return {**h, "parsed": D.parse_concurrency(h["Exclusive"], h["Touches"], {})}


def _token(rel: str) -> str:
    from seldon.core.numbering import file_token
    return str(file_token(rel))


@neo4j_tests
def test_a_return_with_no_headers_declares_itself_not_exclusive(neo4j_driver, producer, consumer, domain_config):
    rel, text = _file(producer, consumer, neo4j_driver, domain_config)
    d = _declared(text)
    assert d["Exclusive"] == "no"
    expected = f"docs/evidence/{_token(rel).lower().replace('-', '')}/"
    assert d["Touches"] == expected
    p = d["parsed"]
    assert p["error"] is None and p["declared"] and not p["exclusive"] and p["paths"] == [expected]


SECTION_EXCLUSIVE = RESULT_WITH_SECTION.replace("**Spend:** est. 0.05M tokens.\n",
                                                "**Spend:** est. 0.05M tokens.\n**Exclusive:** yes\n")
SECTION_TOUCHES = RESULT_WITH_SECTION.replace("**Spend:** est. 0.05M tokens.\n",
                                              "**Spend:** est. 0.05M tokens.\n**Touches:** producer.pin, tests/\n")


@neo4j_tests
def test_a_section_that_says_exclusive_is_kept(neo4j_driver, producer, consumer, domain_config):
    _rel, text = _file(producer, consumer, neo4j_driver, domain_config, SECTION_EXCLUSIVE)
    d = _declared(text)
    assert d["Exclusive"] == "yes" and d["Touches"] is None, "an exclusive return names no write set of its own"
    assert d["parsed"]["error"] is None and d["parsed"]["exclusive"]


@neo4j_tests
def test_a_section_that_names_touches_is_kept(neo4j_driver, producer, consumer, domain_config):
    _rel, text = _file(producer, consumer, neo4j_driver, domain_config, SECTION_TOUCHES)
    d = _declared(text)
    assert d["Exclusive"] == "no" and d["Touches"] == "producer.pin, tests/"
    assert d["parsed"]["error"] is None and d["parsed"]["paths"] == ["producer.pin", "tests/"]


@neo4j_tests
def test_returns_headers_in_the_producers_config_override(neo4j_driver, producer, consumer, domain_config):
    cfg_path = producer / "seldon.yaml"
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    cfg["returns"] = {"headers": {"Exclusive": "yes"}}
    cfg_path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
    _git(producer, "commit", "-qam", "returns.headers")
    _rel, text = _file(producer, consumer, neo4j_driver, domain_config)
    d = _declared(text)
    assert d["Exclusive"] == "yes" and d["Touches"] is None


@neo4j_tests
def test_a_nothing_to_build_return_still_completes_at_filing(neo4j_driver, producer, consumer, domain_config):
    rel, text = _file(producer, consumer, neo4j_driver, domain_config, NOTHING_RESULT)
    assert "**After:** none" in text and "check:" not in text
    assert _state(neo4j_driver, rel) == "completed"
    assert _git(consumer, "status", "--porcelain").stdout == ""
    assert _declared(text)["parsed"]["error"] is None


def test_the_default_says_not_exclusive():
    assert RT.DEFAULT_HEADERS["Exclusive"] == "no"
    assert RT.default_touches("FAC-158") == "docs/evidence/fac158/"
