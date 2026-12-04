"""SEL-131 (factory filing a1d441e6): a task filed without --name keeps its title's number as written, and a file
named any other way still holds its number.

`seldon cc file` without `--name` slugged the whole `# SEL-094: ...` title to `sel_094_...`, which
`numbering._FILE_RE` does not read, and `graph_holders` read a task's description only when it had no file. So
FAC-168, FAC-180, SEL-082, SEL-094 and SEL-095 were each registered twice (AD-038-R13: a number is held once).
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from seldon.commands import cc
from seldon.core import numbering as N
from seldon.core import ooda as O
from seldon.core import stations as QS
from seldon.core.filing import default_name
from seldon.core.returns import SLUG_MAX
from tests.test_num001r_task_numbers_allocated import DOMAIN, repo  # noqa: F401  (fixture)
from tests.testdb import TEST_DATABASE

TODAY = "2026-12-04"


# ================================================================================================ the default name

def test_a_titled_token_is_kept_as_written_and_read_by_the_number_check():
    name = default_name("# SEL-094: each gate run keeps every test's duration\n\nbody\n", TODAY)
    assert name == "2026-12-04_SEL-094_each_gate_run_keeps_every_test_s_duration.md"
    assert str(N.file_token(name)) == "SEL-094"


def test_a_parenthetical_before_the_colon_is_not_part_of_the_name():
    name = default_name("# FAC-180 (idea): the factory reads its own age watch\n", TODAY)
    assert name == "2026-12-04_FAC-180_the_factory_reads_its_own_age_watch.md"
    assert str(N.file_token(name)) == "FAC-180"


@pytest.mark.parametrize("title,token", [
    ("# SEL-010R2: dispatch waits", "SEL-010R2"),
    ("# HB-01b — acquisition completion", "HB-01b"),
    ("# SQ-021M2 -- rebased", "SQ-021M2"),
])
def test_a_suffix_or_refiling_mark_is_kept_with_the_token(title, token):
    name = default_name(title + "\n", TODAY)
    assert name.startswith(f"{TODAY}_{token}_") and str(N.file_token(name)) == token


def test_a_title_with_no_token_keeps_todays_form():
    assert default_name("# A title with no number\n", TODAY) == "2026-12-04_a_title_with_no_number.md"
    # A token that only appears later in the title is not a leading claim.
    assert default_name("# Filing from factory: SEL-094 is held twice\n", TODAY) == (
        "2026-12-04_filing_from_factory_sel_094_is_held_twice.md")


def test_the_slug_bound_applies_to_the_rest_of_the_title_not_the_token():
    rest = "word " * 40
    name = default_name(f"# SEL-123: {rest}\n", TODAY)
    head = f"{TODAY}_SEL-123_"
    assert name.startswith(head) and name.endswith(".md")
    assert len(name) - len(head) - len(".md") <= SLUG_MAX
    assert str(N.file_token(name)) == "SEL-123"


def test_a_title_that_is_only_a_token_names_the_file_by_the_token():
    assert default_name("# SEL-999:\n", TODAY) == "2026-12-04_SEL-999.md"
    assert str(N.file_token("2026-12-04_SEL-999.md")) == "SEL-999"


# ================================================================================================ the graph holder

class _Rows:
    def __init__(self, rows):
        self._rows = rows

    def data(self):
        return self._rows


class _Session:
    def __init__(self, rows):
        self._rows = rows

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def run(self, *_a, **_k):
        return _Rows(self._rows)


class _Driver:
    def __init__(self, rows):
        self._rows = rows

    def session(self, **_k):
        return _Session(self._rows)


def test_a_file_whose_name_carries_no_token_holds_its_descriptions_number():
    rows = [
        {"id": "a" * 36, "f": "cc_tasks/2026-12-01_sel_094_each_gate_run.md", "st": "completed",
         "d": "SEL-094: each gate run keeps every test's duration"},
        {"id": "b" * 36, "f": "cc_tasks/2026-12-01_SEL-095_c14_judges.md", "st": "completed",
         "d": "SEL-200: a description that disagrees with its file"},
        {"id": "c" * 36, "f": "cc_tasks/2026-12-01_notes_on_things.md", "st": "proposed",
         "d": "notes that mention SEL-300 without claiming it"},
    ]
    held = {str(h.token): h for h in N.graph_holders(_Driver(rows), "db")}
    assert set(held) == {"SEL-094", "SEL-095"}, "the file's own token wins; a mention claims nothing"
    assert held["SEL-094"].source_file == "cc_tasks/2026-12-01_sel_094_each_gate_run.md"
    refusal, _ = N.registration_refusal("cc_tasks/2026-12-04_SEL-094_another.md", list(held.values()))
    assert refusal and refusal.startswith(N.NUMBER_TAKEN)
    assert N.next_number("SEL", list(held.values()))["token"] == "SEL-096"


neo4j = pytest.mark.usefixtures("neo4j_available", "clean_test_db")


def _register_text(repo: Path, driver, name: str, text: str) -> dict:
    p = repo / "cc_tasks" / name
    p.write_text(text, encoding="utf-8")
    config = yaml.safe_load((repo / "seldon.yaml").read_text(encoding="utf-8"))
    return cc.register_task_file(project_dir=repo, config=config, driver=driver, database=TEST_DATABASE,
                                 domain_config=DOMAIN, session_id=None, task_path=p, allow_untracked=True)


@neo4j
def test_number_taken_refuses_a_number_held_only_by_a_lower_case_files_description(repo, neo4j_driver):
    body = "\n\n**Date:** 2026-12-01\n\n## Steps\n\nDo the thing.\n"
    held = _register_text(repo, neo4j_driver, "2026-12-01_sel_094_each_gate_run.md",
                          "# SEL-094: each gate run keeps every test's duration" + body)
    with pytest.raises(ValueError, match=rf"number_taken: SEL-094 .*{held['artifact_id'][:8]}"):
        _register_text(repo, neo4j_driver, "2026-12-01_SEL-094_the_design_notes.md",
                       "# SEL-094: the design notes get a passing verdict" + body)
    assert N.allocate(repo, neo4j_driver, TEST_DATABASE, "SEL")["token"] == "SEL-095"


# ================================================================================================ the renumbering

def test_renumbering_on_number_taken_rewrites_a_default_names_token(repo):
    text = "# SEL-094: each gate run keeps every test's duration\n\n**Date:** 2026-12-04\n\n## Steps\n\nDo it.\n"
    name = default_name(text, TODAY)
    p = repo / "cc_tasks" / name
    p.write_text(text, encoding="utf-8")
    taken = "cc_tasks/2026-12-01_SEL-094_the_design_notes.md"
    fix = O.repair(repo, p, holders=lambda: [N.Holder(N.file_token(taken), "f" * 36, "completed", taken, "graph")],
                   allocate=lambda prefix: f"{prefix}-131",
                   review=lambda pd, t: QS.review_premises(Path(pd), t, dict(QS.STATIONS_DEFAULTS)), today=TODAY)
    assert fix is not None and O.RULE_NEXT_NUMBER in fix["rules"]
    assert fix["rel"] == "cc_tasks/2026-12-04_SEL-131_each_gate_run_keeps_every_test_s_duration.md"
    new_text = (repo / fix["rel"]).read_text(encoding="utf-8")
    assert new_text.startswith("# SEL-131: each gate run")
    assert default_name(new_text, TODAY) == Path(fix["rel"]).name, "the renamed file is still its title's default"
    assert not p.exists()
