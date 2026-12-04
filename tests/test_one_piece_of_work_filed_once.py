"""SEL-138 Part A (factory filing 2af9ceb5): a second open task for one kept branch, or for one superseded task, is
refused by name at registration (`work_taken`).

Registration keyed a task by number and file only (AD-038-R13's `number_taken`) and, since SEL-133, by plan item.
Nothing compared the kept branch (`worktree-<name>`) or the superseded task a new file names with the open tasks that
already name it, so one piece of work was filed twice: SEL-090 and SEL-091 both replayed SEL-076's kept branch
`worktree-velvety-wondering-sunrise`; hazbrief HB-261 and HB-262; factory FAC-180 and FAC-181. Factory's
`duplicate_replay` (FAC-163) counted such pairs after the fact; this refuses the second when it is filed. One piece of
work is one key, one effect (an idempotency key: Stripe's `Idempotency-Key`, Airflow's task instance key).
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from seldon.commands import cc
from seldon.core import filing as F
from seldon.core.artifacts import update_artifact
from seldon.core.events import append_event, make_event
from tests.test_num001r_task_numbers_allocated import DOMAIN, repo  # noqa: F401  (fixture)
from tests.testdb import TEST_DATABASE

BRANCH = "worktree-velvety-wondering-sunrise"
OTHER_BRANCH = "worktree-generic-tickling-matsumoto"


def _text(token: str, body: str = "", header: str = "") -> str:
    head = f"# {token}: a piece of work\n\n**Date:** 2026-12-04\n"
    if header:
        head += f"{header}\n"
    return head + f"\n## Steps\n\n{body or 'Do the thing.'}\n"


# ================================================================================================ the readers (no graph)

def test_a_kept_branch_is_read_anywhere_in_the_text():
    text = _text("SEL-500", f"Land the work from its kept branch `{BRANCH}`, then {OTHER_BRANCH}.")
    assert F.branches_named(text, {}) == {BRANCH, OTHER_BRANCH}


def test_text_naming_no_branch_reads_none():
    assert F.branches_named(_text("SEL-500", "worktree alone is not a branch name"), {}) == set()


@pytest.mark.parametrize("line,expect", [
    ("**Supersedes:** SEL-076", ["SEL-076"]),
    ("**Replays:** `SEL-076`, 9b6db42b", ["SEL-076", "9b6db42b"]),
    ("**Supersedes:** `cc_tasks/2026-10-16_DESK-002_desktop_rulings.md` (task 1a2b3c4d)",
     ["2026-10-16_DESK-002_desktop_rulings", "1a2b3c4d"]),
])
def test_a_supersedes_or_replays_header_is_read_as_its_task_refs(line, expect):
    assert F.superseded_refs(_text("SEL-500", header=line), {}) == expect


def test_a_supersedes_line_below_the_header_block_is_not_read():
    assert F.superseded_refs(_text("SEL-500", body="**Supersedes:** SEL-076"), {}) == []


@pytest.mark.parametrize("block,what", [
    ({"kept_branch_pattern": "worktree-("}, "kept_branch_pattern"),
    ({"supersedes_headers": "Supersedes"}, "supersedes_headers"),
    ({"work_free_states": []}, "work_free_states"),
])
def test_malformed_settings_refuse_by_name(block, what):
    with pytest.raises(F.FilingError, match=what):
        F.superseded_refs("text", {F.CONFIG_BLOCK: block})


def test_a_configured_branch_pattern_is_read():
    config = {F.CONFIG_BLOCK: {"kept_branch_pattern": r"feature-[a-z]+"}}
    assert F.branches_named("on feature-one", config) == {"feature-one"}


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


def _keep(repo: Path, task_id: str, branch: str = BRANCH) -> None:
    """The dispatcher's record that it kept `branch` as `task_id`'s (what factory's `duplicate_replay` reads)."""
    append_event(repo, make_event("worktree_kept", "dispatcher", "accepted",
                                  {"task_id": task_id, "branch": branch, "outcome": "kept"}))


def _count(driver, suffix: str) -> int:
    with driver.session(database=TEST_DATABASE) as s:
        return s.run("MATCH (t:ResearchTask) WHERE t.source_file ENDS WITH $s RETURN count(t) AS n",
                     s=suffix).single()["n"]


def _kept_and_replayed(repo: Path, driver) -> tuple[dict, dict]:
    """SEL-076 kept its branch; SEL-090 replays it. Returns both registrations."""
    root = _register(repo, driver, "2026-12-01_SEL-076_merge_evidence.md", _text("SEL-076"))
    _keep(repo, root["artifact_id"])
    first = _register(repo, driver, "2026-12-01_SEL-090_replay.md",
                      _text("SEL-090", f"Land SEL-076's kept branch `{BRANCH}`."))
    return root, first


@neo4j
def test_a_second_task_naming_a_kept_branch_is_refused_naming_the_holder_and_branch(repo, neo4j_driver):
    _root, first = _kept_and_replayed(repo, neo4j_driver)
    with pytest.raises(ValueError, match=rf"{F.WORK_TAKEN}: .*{BRANCH}.*SEL-090.*{first['artifact_id'][:8]}"):
        _register(repo, neo4j_driver, "2026-12-01_SEL-091_replay_again.md",
                  _text("SEL-091", f"Replay the kept branch {BRANCH} with the import conflict resolved."))
    assert _count(neo4j_driver, "SEL-091_replay_again.md") == 0      # a refusal writes nothing


@neo4j
def test_a_branch_only_its_own_task_names_registers(repo, neo4j_driver):
    """The branch's own task (blocked, its RESULT quoting the branch) is not a holder: the first replay registers."""
    root = _register(repo, neo4j_driver, "2026-12-01_SEL-076_merge_evidence.md",
                     _text("SEL-076", f"Work on {BRANCH}."))
    _keep(repo, root["artifact_id"])
    out = _register(repo, neo4j_driver, "2026-12-01_SEL-090_replay.md", _text("SEL-090", f"Land `{BRANCH}`."))
    assert not out["existing"]


@neo4j
def test_a_branch_nobody_kept_is_not_a_key(repo, neo4j_driver):
    _register(repo, neo4j_driver, "2026-12-01_SEL-090_notes.md", _text("SEL-090", f"This ran in {OTHER_BRANCH}."))
    out = _register(repo, neo4j_driver, "2026-12-01_SEL-091_notes.md", _text("SEL-091", f"So did {OTHER_BRANCH}."))
    assert not out["existing"]


@pytest.mark.parametrize("state", ["superseded", "withdrawn", "completed"])
@neo4j
def test_a_superseded_withdrawn_or_completed_holder_does_not_refuse(repo, neo4j_driver, state):
    _root, first = _kept_and_replayed(repo, neo4j_driver)
    _set_state(repo, neo4j_driver, first["artifact_id"], state)
    out = _register(repo, neo4j_driver, "2026-12-01_SEL-091_replay_again.md", _text("SEL-091", f"Land {BRANCH}."))
    assert not out["existing"]


@neo4j
def test_an_addendum_or_a_result_is_never_a_holder(repo, neo4j_driver):
    root = _register(repo, neo4j_driver, "2026-12-01_SEL-076_merge_evidence.md", _text("SEL-076"))
    _keep(repo, root["artifact_id"])
    # Registered with no base task, as SEL-133's test does: a base of the same number would refuse (`number_taken`).
    _register(repo, neo4j_driver, "2026-12-01_SEL-075_other_ADDENDUM_01_replay.md",
              _text("SEL-075", f"Replay {BRANCH}."))
    _register(repo, neo4j_driver, "2026-12-01_SEL-074_other_RESULT.md", _text("SEL-074", f"Kept {BRANCH}."))
    out = _register(repo, neo4j_driver, "2026-12-01_SEL-090_replay.md", _text("SEL-090", f"Land {BRANCH}."))
    assert not out["existing"]


@neo4j
def test_an_addendum_naming_a_held_branch_is_not_checked_as_a_filer(repo, neo4j_driver):
    _root, _first = _kept_and_replayed(repo, neo4j_driver)
    out = _register(repo, neo4j_driver, "2026-12-01_SEL-077_other_ADDENDUM_01_note.md",
                    _text("SEL-077", f"See {BRANCH}."))
    assert not out["existing"]


@neo4j
def test_a_second_task_naming_the_holder_by_number_or_id_registers(repo, neo4j_driver):
    """An intended second step (SEL-091 ADDENDUM 01's narrowing) names the other task, so a deliberate split stays."""
    _root, first = _kept_and_replayed(repo, neo4j_driver)
    out = _register(repo, neo4j_driver, "2026-12-01_SEL-091_after_090.md",
                    _text("SEL-091", f"After SEL-090 lands {BRANCH}, reproduce the red."))
    assert not out["existing"]
    out = _register(repo, neo4j_driver, "2026-12-01_SEL-092_after_090.md",
                    _text("SEL-092", f"After {first['artifact_id'][:8]} lands {BRANCH}, and SEL-091."))
    assert not out["existing"]


@neo4j
def test_naming_a_longer_number_is_not_naming_the_holder(repo, neo4j_driver):
    _root, _first = _kept_and_replayed(repo, neo4j_driver)
    with pytest.raises(ValueError, match=F.WORK_TAKEN):
        _register(repo, neo4j_driver, "2026-12-01_SEL-091_replay_again.md",
                  _text("SEL-091", f"Unlike SEL-0901, land {BRANCH}."))


@neo4j
def test_an_r_refiling_of_an_open_holder_registers(repo, neo4j_driver):
    """AD-038-R13's re-filing names the holder by its number in its own name; the holder is superseded after."""
    _root, _first = _kept_and_replayed(repo, neo4j_driver)
    out = _register(repo, neo4j_driver, "2026-12-01_SEL-090R_replay.md", _text("SEL-090R", f"Land {BRANCH}."))
    assert not out["existing"]


@neo4j
def test_a_task_naming_no_kept_branch_and_superseding_nothing_is_unchanged(repo, neo4j_driver):
    _root, _first = _kept_and_replayed(repo, neo4j_driver)
    out = _register(repo, neo4j_driver, "2026-12-01_SEL-091_other.md", _text("SEL-091", "Something else entirely."))
    assert not out["existing"]


@neo4j
def test_re_registering_the_holders_own_file_is_not_a_second_task(repo, neo4j_driver):
    _root, first = _kept_and_replayed(repo, neo4j_driver)
    again = _register(repo, neo4j_driver, "2026-12-01_SEL-090_replay.md",
                      _text("SEL-090", f"Land SEL-076's kept branch `{BRANCH}`."))
    assert again["existing"] and again["artifact_id"] == first["artifact_id"]


@neo4j
def test_a_second_task_registered_before_the_rule_re_registers_as_itself(repo, neo4j_driver):
    """A pair already registered (SEL-090 and SEL-091 on 2026-12-01) is not refused on a re-registration: the check
    keys a new registration, and the file is already one."""
    root = _register(repo, neo4j_driver, "2026-12-01_SEL-076_merge_evidence.md", _text("SEL-076"))
    _register(repo, neo4j_driver, "2026-12-01_SEL-090_replay.md", _text("SEL-090", f"Land `{BRANCH}`."))
    second = _register(repo, neo4j_driver, "2026-12-01_SEL-091_replay.md", _text("SEL-091", f"Land `{BRANCH}`."))
    _keep(repo, root["artifact_id"])         # the branch is kept only now, so both registered
    again = _register(repo, neo4j_driver, "2026-12-01_SEL-091_replay.md", _text("SEL-091", f"Land `{BRANCH}`."))
    assert again["existing"] and again["artifact_id"] == second["artifact_id"]


# ------------------------------------------------------------------------------------- the superseded-task key

@neo4j
@pytest.mark.parametrize("ref", ["SEL-261", "{id}", "2026-12-01_SEL-261_bad_parts"])
def test_a_second_task_superseding_the_same_task_is_refused(repo, neo4j_driver, ref):
    """HB-261 and HB-262's shape: two open tasks each declaring they supersede one task, by any of its names."""
    gone = _register(repo, neo4j_driver, "2026-12-01_SEL-261_bad_parts.md", _text("SEL-261"))
    first = _register(repo, neo4j_driver, "2026-12-01_SEL-262_good_parts.md",
                      _text("SEL-262", header="**Supersedes:** SEL-261"))
    with pytest.raises(ValueError, match=rf"{F.WORK_TAKEN}: .*SEL-261.*SEL-262.*{first['artifact_id'][:8]}"):
        _register(repo, neo4j_driver, "2026-12-01_SEL-263_good_parts_again.md",
                  _text("SEL-263", header=f"**Replays:** {ref.format(id=gone['artifact_id'][:8])}"))
    assert _count(neo4j_driver, "SEL-263_good_parts_again.md") == 0


@neo4j
def test_superseding_another_task_registers(repo, neo4j_driver):
    _register(repo, neo4j_driver, "2026-12-01_SEL-261_bad_parts.md", _text("SEL-261"))
    _register(repo, neo4j_driver, "2026-12-01_SEL-264_other.md", _text("SEL-264"))
    _register(repo, neo4j_driver, "2026-12-01_SEL-262_good_parts.md", _text("SEL-262", header="**Supersedes:** SEL-261"))
    out = _register(repo, neo4j_driver, "2026-12-01_SEL-263_other.md", _text("SEL-263", header="**Supersedes:** SEL-264"))
    assert not out["existing"]


@neo4j
def test_a_closed_superseder_frees_the_superseded_task(repo, neo4j_driver):
    _register(repo, neo4j_driver, "2026-12-01_SEL-261_bad_parts.md", _text("SEL-261"))
    first = _register(repo, neo4j_driver, "2026-12-01_SEL-262_good_parts.md",
                      _text("SEL-262", header="**Supersedes:** SEL-261"))
    _set_state(repo, neo4j_driver, first["artifact_id"], "withdrawn")
    out = _register(repo, neo4j_driver, "2026-12-01_SEL-263_good_parts.md",
                    _text("SEL-263", header="**Supersedes:** SEL-261"))
    assert not out["existing"]
