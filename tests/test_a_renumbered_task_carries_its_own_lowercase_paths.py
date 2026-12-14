"""SEL-251 (filing adddcdba, factory FAC-399): a task renumbered at filing carries its own old lowercase code in its
new paths.

CTAI-102 was drafted as CTAI-100 and renumbered by the AD-038-R18 `number_taken` retry. `ooda.rereferenced` carried its
old stem and the number inside a glob word, but not `docs/evidence/ctai100/` in its Touches and its one check, so the
Stop gate ran a check naming a file its session never wrote (`check_unrunnable_missing_file`, twice).

The rule: the old code in lowercase without its hyphen (`ctai100`), standing as a path segment, follows the new number
when that path does not exist in the project at filing (a new task's own directory is created by its session). A path
that exists is another task's material, read on purpose, and is left alone. Fowler's Rename: only the references that
resolve to the renamed thing change.

Each test was run red at the base (0d990141) before the fix (SEL-251 RESULT, docs/evidence/renumbered_lowercase_paths/).
"""
from __future__ import annotations

from pathlib import Path

from seldon.core import ooda as O

OLD = "2026-12-10_CTAI-100_bastani_2025_reopened_and_admitted_by_ctai099_is_extracted_and_its_release_sealed"
NEW = OLD.replace("CTAI-100", "CTAI-102")

# CTAI-102's lines 13 and 35 as the filing quotes them (section 1).
TOUCHES = "**Touches:** graphs/critical-thinking-evidence/, docs/evidence/ctai100/, scripts/ctai100/\n"
CHECK = '- `check: sh -c "grep -q cand_bastani2025 docs/evidence/ctai100/spot_check.md"` passes.\n'


def _carry(text: str, project_dir: Path | None) -> tuple:
    return O.rereferenced(text, OLD, NEW, "CTAI-100", "CTAI-102", project_dir=project_dir)


def test_a_touches_line_naming_its_own_absent_directories_carries_the_new_code(tmp_path):
    out, changes = _carry(TOUCHES, tmp_path)
    assert out == "**Touches:** graphs/critical-thinking-evidence/, docs/evidence/ctai102/, scripts/ctai102/\n"
    assert [c["line"] for c in changes] == [1]
    assert changes[0]["rule"] == O.RULE_NEXT_NUMBER
    assert changes[0]["after"] == out.rstrip("\n")


def test_a_check_naming_a_file_in_its_own_absent_directory_carries_the_new_code(tmp_path):
    out, changes = _carry(CHECK, tmp_path)
    assert out == '- `check: sh -c "grep -q cand_bastani2025 docs/evidence/ctai102/spot_check.md"` passes.\n'
    assert len(changes) == 1


def test_a_path_that_exists_in_the_project_is_another_tasks_and_is_left_alone(tmp_path):
    (tmp_path / "docs" / "evidence" / "ctai100").mkdir(parents=True)
    out, changes = _carry(TOUCHES + CHECK, tmp_path)
    lines = out.splitlines()
    # docs/evidence/ctai100/ is the holder's directory, read on purpose; scripts/ctai100/ does not exist and is ours.
    assert lines[0] == "**Touches:** graphs/critical-thinking-evidence/, docs/evidence/ctai100/, scripts/ctai102/"
    assert lines[1] == CHECK.rstrip("\n")
    assert [c["line"] for c in changes] == [1]


def test_a_bare_code_and_a_code_that_is_not_a_whole_segment_are_left_alone(tmp_path):
    text = ("**After:** critical-thinking-ai:CTAI-100, which wrote ctai100 notes\n"
            "see docs/evidence/ctai1000/x.md, docs/evidence/xctai100/, docs/ctai100.md and docs/evidence/CTAI-100/\n")
    out, changes = _carry(text, tmp_path)
    assert out == text
    assert changes == []


def test_a_segment_at_the_start_of_a_path_word_or_ending_it_is_carried(tmp_path):
    text = "write ctai100/out.md and `docs/evidence/ctai100`\n"
    out, _ = _carry(text, tmp_path)
    assert out == "write ctai102/out.md and `docs/evidence/ctai102`\n"


def test_without_a_project_dir_no_lowercase_path_is_carried():
    """No project to read means no way to tell own from other, so the segment is left (the pre-SEL-251 behaviour)."""
    out, changes = O.rereferenced(TOUCHES, OLD, NEW, "CTAI-100", "CTAI-102")
    assert out == TOUCHES
    assert changes == []


def test_the_glob_and_stem_cases_are_unchanged(tmp_path):
    text = (f"Read `*CTAI-100*ADDENDUM*.md` and {OLD}\n"
            f"- check: test -f cc_tasks/{OLD}_RESULT.md\n"
            f"- **After:** cc_tasks/{OLD}_more_RESULT.md\n")
    out, changes = _carry(text, tmp_path)
    assert out.splitlines() == [f"Read `*CTAI-102*ADDENDUM*.md` and {NEW}",
                                f"- check: test -f cc_tasks/{NEW}_RESULT.md",
                                f"- **After:** cc_tasks/{OLD}_more_RESULT.md"]
    assert [c["line"] for c in changes] == [1, 2]


def test_repair_passes_the_project_dir_so_a_renumbered_filing_carries_its_paths(tmp_path, monkeypatch):
    """Through `repair`, the caller: the number is taken, the file is renumbered, and its own paths follow."""
    from seldon.core import numbering as N

    (tmp_path / "cc_tasks").mkdir()
    task = tmp_path / "cc_tasks" / f"{OLD}.md"
    task.write_text("# CTAI-100: bastani\n\n" + TOUCHES + CHECK, encoding="utf-8")
    monkeypatch.setattr(N, "registration_refusal", lambda rel, holders: (True, None))
    monkeypatch.setattr(O, "_tracked", lambda project_dir, rel: False)
    out = O.repair(tmp_path, task, holders=lambda: [], allocate=lambda prefix: "CTAI-102",
                   review=lambda project_dir, text: {})
    assert out is not None
    body = (tmp_path / "cc_tasks" / f"{NEW}.md").read_text(encoding="utf-8")
    assert "docs/evidence/ctai102/spot_check.md" in body
    assert "scripts/ctai102/" in body
    assert "ctai100" not in body
