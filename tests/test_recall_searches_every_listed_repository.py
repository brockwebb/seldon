"""SEL-370 (AD-031 ADDENDUM 03): the search a task gets at registration reads the repositories the `recall:` block lists.

On 2026-12-26 an estimate loop was filed a second time in two repositories while the first stood in factory: the search
read only what a project's own `decisions.repositories` named, and most name nothing. `recall.repositories` is the
shared list a project inherits with the block (`ref:`). Before SEL-370 the key is read by nothing, so the tests that
look for a listed repository's hit fail there.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
import yaml

from seldon.core import recall as R

SELECTION = {
    "mode": "touch", "noise_paths": ["seldon_events.jsonl", "cc_tasks/*"], "max_citing_share": 1.0,
    "max_tasks_per_file": 5, "max_file_hits": 1, "max_issue_hits": 0, "dead_end_days": 30,
    "lexical_min_shared_terms": {"result": 3, "issue": 3, "decision": 3, "catch": 3},
}
BLOCK = {
    "top_n": 8, "min_shared_terms": 2, "max_file_bytes": 2000000, "headline_chars": 120,
    "result_globs": ["cc_tasks/*_RESULT*.md"], "failure_terms": ["fail"], "bm25": {"k1": 1.2, "b": 0.75},
    "served": {"enabled": False, "k": 20, "rrf_k": 60, "graphs": {}}, "selection": SELECTION,
}
TASK = """# TASK-010: predicted against actual oscillator calibration

It cites TASK-002 and changes `src/alpha.py`.
"""
STEM = "2026-02-01_TASK-010_estimate"
LOOP = "builtin:2026-01-03_LOOP-001_estimate_loop_RESULT"


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *args], cwd=cwd, check=True,
                   capture_output=True, text=True)


def _repo(root: Path, commits: dict) -> Path:
    """A git repository at `root`, one commit per `{subject: {path: text}}`."""
    root.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "main")
    for subject, files in commits.items():
        for rel, text in files.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-qm", subject)
    return root


@pytest.fixture
def floor(tmp_path: Path) -> Path:
    """`mine` (names no other repository), and beside it `builtin`, whose record holds what is already built."""
    _repo(tmp_path / "mine", {
        "TASK-001: alpha": {"src/alpha.py": "x = 1\n",
                            "cc_tasks/2026-01-01_TASK-001_alpha_RESULT.md": "# RESULT: TASK-001 alpha\n"},
        "TASK-002: beta": {"cc_tasks/2026-01-02_TASK-002_beta_RESULT.md": "# RESULT: TASK-002 beta\n"}})
    _repo(tmp_path / "builtin", {
        "LOOP-001: the loop": {"cc_tasks/2026-01-03_LOOP-001_estimate_loop_RESULT.md":
                               "# RESULT: predicted against actual oscillator calibration, built\n"}})
    return tmp_path


def _config(own: dict | None = None, **recall) -> dict:
    return {"project": {"name": "mine"}, "decisions": {"repository": "mine", **({"repositories": own} if own else {})},
            "recall": {**BLOCK, **recall}}


def _ids(r: R.Recall) -> list:
    return [h.id for h in r.hits]


def test_a_project_with_no_list_of_its_own_finds_a_listed_repositorys_hit(floor: Path):
    cfg = _config(repositories={"builtin": "../builtin"})
    assert LOOP in _ids(R.recall(floor / "mine", cfg, TASK, task_stem=STEM))


def test_the_list_comes_with_the_block_by_reference_and_from_a_linked_worktree(floor: Path):
    kit = floor / "kit"
    kit.mkdir()
    (kit / "seldon.yaml").write_text(yaml.safe_dump({"recall": {**BLOCK, "repositories": {
        "builtin": "../builtin", "mine": "../mine"}}}), encoding="utf-8")
    cfg = {"project": {"name": "mine"}, "recall": {"ref": "../kit/seldon.yaml#recall"}}
    tree = floor / "mine" / ".claude" / "worktrees" / "w"
    _git(floor / "mine", "worktree", "add", "-q", "-b", "w", str(tree))
    # The project is on its own list, and its worktree stands for it: it is read once, from the worktree.
    assert R.repositories(tree, cfg) == {"mine": tree.resolve(), "builtin": (floor / "builtin").resolve()}
    assert LOOP in _ids(R.recall(tree, cfg, TASK, task_stem=STEM))


def test_a_project_listed_under_another_name_is_not_read_twice(floor: Path):
    cfg = _config(own={"built": "../builtin"}, repositories={"also-mine": "../mine", "builtin": "../builtin"})
    assert list(R.repositories(floor / "mine", cfg)) == ["mine", "built"]


def test_the_projects_own_hits_keep_their_places(floor: Path):
    """What the wider search finds comes after the project's own cited, previous and file hits, and a listed
    repository that used the same task code, or is named in one of the project's commit subjects, takes none of
    them."""
    _repo(floor / "a_twin", {"twin": {
        "cc_tasks/2026-01-01_TASK-001_other_RESULT.md": "# RESULT: another TASK-001\n",
        "cc_tasks/2026-01-02_TASK-002_other_RESULT.md": "# RESULT: another TASK-002\n",
        "cc_tasks/2026-01-05_ASK-007_wish_RESULT.md": "# RESULT: the wish\n"}})
    (floor / "mine" / "src" / "alpha.py").write_text("x = 2\n", encoding="utf-8")
    _git(floor / "mine", "commit", "-qam", "answers ASK-007 (TASK-001)")
    before = _ids(R.recall(floor / "mine", _config(), TASK, task_stem=STEM))
    assert before == ["mine:2026-01-02_TASK-002_beta_RESULT", "mine:2026-01-01_TASK-001_alpha_RESULT"]
    cfg = _config(repositories={"a_twin": "../a_twin", "builtin": "../builtin"})
    assert _ids(R.recall(floor / "mine", cfg, TASK, task_stem=STEM)) == [*before, LOOP]


def test_other_repositories_codes_in_commit_subjects_do_not_make_a_file_everyones(floor: Path):
    """The replay's own finding (ICSP-055): each listed task a commit subject names counted as one more task that
    changed the file, the file passed `max_tasks_per_file`, and the project's own hits on it went with room to spare."""
    wishes = [f"ASK-{n:03d}" for n in range(1, SELECTION["max_tasks_per_file"] + 2)]
    _repo(floor / "asks", {"asks": {f"cc_tasks/2026-01-05_{w}_wish_RESULT.md": f"# RESULT: {w}\n" for w in wishes}})
    for w in wishes:
        (floor / "mine" / "src" / "alpha.py").write_text(f"x = '{w}'\n", encoding="utf-8")
        _git(floor / "mine", "commit", "-qam", f"answers {w}")
    r = R.recall(floor / "mine", _config(repositories={"asks": "../asks"}), TASK, task_stem=STEM)
    assert _ids(r) == ["mine:2026-01-02_TASK-002_beta_RESULT", "mine:2026-01-01_TASK-001_alpha_RESULT"]


def test_an_absent_repository_is_a_note_and_never_a_failure(floor: Path):
    r = R.recall(floor / "mine", _config(repositories={"gone": "../gone", "builtin": "../builtin"}), TASK,
                 task_stem=STEM)
    assert LOOP in _ids(r)
    assert any(n.startswith("gone: ") and "does not exist" in n for n in r.notes), r.notes


def test_a_project_keeps_its_own_lists(floor: Path):
    """`decisions.repositories` counts beside the shared list, and a `repositories:` of the project's own block
    replaces the shared one, as every other key of the block does."""
    (floor / "kit").mkdir()
    (floor / "kit" / "seldon.yaml").write_text(yaml.safe_dump({"recall": {**BLOCK, "repositories": {
        "builtin": "../builtin"}}}), encoding="utf-8")
    _repo(floor / "sib", {"init": {"a": "a\n"}})
    cfg = _config(own={"sib": "../sib"})
    cfg["recall"] = {"ref": "../kit/seldon.yaml#recall"}
    assert list(R.repositories(floor / "mine", cfg)) == ["mine", "sib", "builtin"]
    cfg["recall"]["repositories"] = {}
    assert list(R.repositories(floor / "mine", cfg)) == ["mine", "sib"]


@pytest.mark.parametrize("bad", [["../builtin"], {"builtin": None}, {"builtin": ""}, "../builtin"])
def test_a_malformed_list_is_a_named_configuration_error(floor: Path, bad):
    with pytest.raises(R.RecallError, match="recall.repositories"):
        R.settings(_config(repositories=bad), floor / "mine")


def test_the_shipped_block_lists_the_repositories_that_answer_is_this_already_built():
    shipped = yaml.safe_load((Path(__file__).resolve().parents[1] / "seldon.yaml").read_text(encoding="utf-8"))
    assert {"factory", "seldon", "squiddy"} <= set(shipped["recall"]["repositories"])
