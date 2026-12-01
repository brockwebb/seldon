"""SEL-082: REVIEW-006 F-02 and F-08, each with a test that failed before its fix.

`cc_tasks/2026-12-01_sel_082_a_filing_a_return_closes_records_that_return_and_the_readme_test_reads_the_lazy_groups_
command_list.md`; the findings are in `docs/reviews/2026-12-01_REVIEW-006_review_617_changed_lines_of_seldon_code_
merged_since_2cf974c1/review.md`.

- F-02: a filing closed by a return carried no link to that return, and a filing added to an existing return by
  `seldon cc return --answers` was not recorded on the answering task's `answers_external`. The rule it closes by is
  unchanged (AD-036-R16/R17/R18 as amended by AD-036-R36): only its provenance is recorded now, as W3C PROV-O's
  `prov:wasInvalidatedBy` records the activity that ended an entity.
- F-08: `test_part_b_every_command_the_readme_names_ships` read `cli.commands`, which since SEL-079's `LazyGroup` holds
  only the commands already loaded, so it failed when run alone. The lint below keeps every test off that read.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

from seldon.core import returns as RT
from tests.test_dispatch_stuck_and_journal import domain_config  # noqa: F401  (fixture)
from tests.test_sel008_cross_project_waits_and_block_reason import other_db  # noqa: F401  (fixture)
from tests.test_sel013r_answers_files_its_return import _invoke
from tests.test_sel023_filing_kind_hand_dispatch_file_and_push import _numbered_consumer_task, _prop
from tests.test_sel074_four_filings import _answering, _filing, _returns_in, pair  # noqa: F401  (fixture)
from tests.testdb import TEST_DATABASE

ROOT = Path(__file__).resolve().parents[1]
neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

ONE = "2026-11-28_consumer_filing_one"
TWO = "2026-11-28_consumer_filing_two"


# ============================================================================ F-02: the closure names its return

@neo4j_tests
def test_sel082_a_filing_named_after_the_return_carries_that_return_and_the_task_names_it(pair, neo4j_driver,
                                                                                         domain_config):
    """HB-249's shape again (SEL-074): the second run adds a filing to the return already filed. That filing now
    records which return closed it and which task answered it, and the answering task names both filings."""
    producer, consumer = pair
    _numbered_consumer_task(consumer, neo4j_driver, domain_config)
    one = _filing(producer, neo4j_driver, domain_config, ONE)
    two = _filing(producer, neo4j_driver, domain_config, TWO)
    rel, tid = _answering(producer, neo4j_driver, domain_config, f"producer:{ONE}")
    assert _prop(neo4j_driver, tid, RT.PROPERTY, TEST_DATABASE) == f"producer:{one}"

    first = _invoke("return", rel)
    assert first.exit_code == 0, first.output
    (ret,) = _returns_in(consumer)
    closed_by = f"consumer:cc_tasks/{ret}"
    assert _prop(neo4j_driver, one, RT.CLOSED_BY_RETURN, TEST_DATABASE) == closed_by
    assert _prop(neo4j_driver, one, RT.CLOSED_BY_TASK, TEST_DATABASE) == f"producer:{tid}"

    second = _invoke("return", rel, "--answers", f"producer:{TWO}")
    assert second.exit_code == 0, second.output
    assert _prop(neo4j_driver, two, "state", TEST_DATABASE) == "completed"
    assert _prop(neo4j_driver, two, RT.CLOSED_BY_RETURN, TEST_DATABASE) == closed_by, "the one return already filed"
    assert _prop(neo4j_driver, two, RT.CLOSED_BY_TASK, TEST_DATABASE) == f"producer:{tid}"
    assert _prop(neo4j_driver, tid, RT.PROPERTY, TEST_DATABASE) == f"producer:{one}, producer:{two}"
    assert f"task {tid[:8]} now answers producer:{two}" in second.output, second.output

    third = _invoke("return", rel, "--answers", f"producer:{TWO}")
    assert third.exit_code == 0, third.output
    assert _prop(neo4j_driver, tid, RT.PROPERTY, TEST_DATABASE) == f"producer:{one}, producer:{two}", \
        "a re-run names no filing twice"
    assert "now answers" not in third.output, third.output


@neo4j_tests
def test_sel082_a_task_with_no_answers_header_comes_to_name_the_filing_its_return_closed(pair, neo4j_driver,
                                                                                        domain_config):
    """SEL-023's shape: the task file was written before its filing was registered, so it carries no header and the
    filing is named only by `--answers`. Before, the task kept no `answers_external` at all."""
    producer, consumer = pair
    _numbered_consumer_task(consumer, neo4j_driver, domain_config)
    one = _filing(producer, neo4j_driver, domain_config, ONE)
    rel, tid = _answering(producer, neo4j_driver, domain_config, "")
    assert _prop(neo4j_driver, tid, RT.PROPERTY, TEST_DATABASE) is None
    out = _invoke("return", rel, "--answers", f"producer:{ONE}")
    assert out.exit_code == 0, out.output
    assert _prop(neo4j_driver, one, "state", TEST_DATABASE) == "completed"
    assert _prop(neo4j_driver, tid, RT.PROPERTY, TEST_DATABASE) == f"producer:{one}"


def test_sel082_the_closure_properties_are_declared_on_research_task():
    from seldon.domain.loader import load_domain_config
    props = load_domain_config(ROOT / "seldon" / "domain" / "research.yaml").artifact_types["ResearchTask"].properties
    for key in (RT.CLOSED_BY_RETURN, RT.CLOSED_BY_TASK):
        assert key in props, key


def test_sel082_merging_answers_keeps_order_and_names_nothing_twice():
    assert RT.merge_answers("p:a, p:b", ["p:b", "p:c"]) == ("p:a, p:b, p:c", ["p:c"])
    assert RT.merge_answers(None, ["p:a"]) == ("p:a", ["p:a"])
    assert RT.merge_answers("p:a", ["p:a"]) == ("p:a", [])


# ============================================================================ F-08: no test reads a lazy group's list

def _lazy_group_names(tree: ast.Module) -> set:
    """Local names bound by `from seldon.cli import <x> [as y]` to a `LazyGroup`."""
    import seldon.cli as cli_mod
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "seldon.cli":
            for alias in node.names:
                if isinstance(getattr(cli_mod, alias.name, None), cli_mod.LazyGroup):
                    names.add(alias.asname or alias.name)
    return names


def _commands_reads(path: Path, root: Path = ROOT) -> list:
    """Every `<lazy group>.commands` read in `path`, except as the mapping a `setitem`/`delitem` writes into (a test
    adding a probe command): that writes one entry and reads no list."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    names = _lazy_group_names(tree)
    if not names:
        return []
    written = set()
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("setitem", "delitem") and node.args):
            written.add(id(node.args[0]))
    return [f"{path.relative_to(root)}:{node.lineno}" for node in ast.walk(tree)
            if isinstance(node, ast.Attribute) and node.attr == "commands" and isinstance(node.value, ast.Name)
            and node.value.id in names and id(node) not in written]


def test_sel082_no_test_reads_a_lazy_groups_commands_for_its_full_list():
    """Click's documented enumeration is `list_commands(ctx)`; `.commands` on a `LazyGroup` is a cache."""
    hits = [hit for p in sorted((ROOT / "tests").rglob("*.py")) for hit in _commands_reads(p)]
    assert hits == [], f"read `list_commands(click.Context(<group>))` instead: {hits}"


def test_sel082_the_lint_finds_a_planted_read(tmp_path):
    """The scan above is not vacuous: a planted `set(cli.commands)` is found, a `setitem` probe is not."""
    plant = tmp_path / "test_plant.py"
    plant.write_text("from seldon.cli import main as cli\n\n"
                     "def test_x(monkeypatch):\n"
                     "    monkeypatch.setitem(cli.commands, 'probe', None)\n"
                     "    assert 'go' in set(cli.commands)\n", encoding="utf-8")
    assert _commands_reads(plant, tmp_path) == ["test_plant.py:5"]
