"""No tracked text file gives a Neo4j password variable a written-in value (SEL-312).

Example commands in four plans did. A document names the variable; the value stays in `.env`. arnold's ARN-002 has the
same check for its Python code; this one reads every tracked text file, because here the values were in Markdown.

A finding names the file and line and never the value. Only quoted values are read: an unquoted one cannot be told from
prose. `squiddy.secret_scan` searches for the value `.env` holds however it is written; this test needs no `.env`.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]

# The variable, then what gives it a value (`=`, `:`, a call's next argument, a Python `or`), then a quoted string. The
# string ends at the quote that opened it, so the other kind of quote may stand inside. `\"` is a quote inside JSON.
VARIABLE = re.compile(r"NEO4J_PASS(?:WORD)?(?!\w)")
GIVEN = re.compile(r"""(?:\\?["'])?[\])]*\s*(?:={1,2}|:|,|\bor\b)\s*(?:default\s*=\s*)?"""
                   r"""(?P<quote>\\?["'])(?P<value>.*?)(?P=quote)""")
# `$NAME`, `${NAME}`, or the variable's other name beside it in a list of names.
REFERENCE = re.compile(r"\$\w+|\$\{\w+\}|NEO4J_PASS(?:WORD)?")

WRONG_ON_PURPOSE = "wrong-on-purpose-for-this-test"
# Values that are no password, each with the only files that may hold it. "password" is the stand-in for "none given".
PLACEHOLDERS = {
    "cc_tasks/2026-09-03_seldon_defect_sweep_laneC_SUBRESULT.md": {WRONG_ON_PURPOSE},
    "cc_tasks/2026-09-03_seldon_defect_sweep_registry_lifecycle_ontology_RESULT.md": {WRONG_ON_PURPOSE},
    "docs/evidence/key_under_another_name/red.txt": {
        "PLANTED-sel254-value-not-a-key",
        "FSSKG_ANTHROPIC_API_KEY",  # the next name in a list of variable names
    },
    "docs/evidence/sec001/applied/config_after.json": {"<redacted>"},
    "docs/evidence/sec001/dry_run/config_after.json": {"<redacted>"},
    "docs/plans/2026-03-14-seldon-core-engine-neo4j.md": {"password"},
    "docs/reviews/2026-12-31_REVIEW-031_review_971_changed_lines_of_seldon_code_merged_since_0b969748/reviewer.md": {
        "password",  # quotes the default SEL-383 took out of the code
    },
    "governed/ledger/events.jsonl": {WRONG_ON_PURPOSE},
    "tests/test_artifacts.py": {"password"},
    "tests/test_env_var_fallback.py": {"primary_pass", "fallback_pass"},
    "tests/test_impact.py": {"password"},
    "tests/test_sec001_rewrite.py": {"pw'1", "--"},
    "tests/test_sel010r2_ooda_gate_and_adopt.py": {"unused"},
    "tests/test_sel025_dispatcher_cannot_dirty_its_own_tree.py": {"not-used"},
    "tests/test_sel067_artifact_cli_defects.py": {"password"},
    "tests/test_sel071_part_a.py": {"password"},
    "tests/test_sel076_part_b.py": {"password"},
    "tests/test_sel077_part_b.py": {"password"},
}


def written_in_lines(text: str, placeholders=frozenset()) -> list[int]:
    """The 1-based lines of `text` that give the variable a quoted literal which is not one of `placeholders`."""
    lines = []
    for number, line in enumerate(text.split("\n"), 1):
        given = (GIVEN.match(line, name.end()) for name in VARIABLE.finditer(line))
        values = [g["value"] for g in given if g]
        if any(v and not REFERENCE.fullmatch(v) and v not in placeholders for v in values):
            lines.append(number)
    return lines


def test_no_tracked_file_holds_a_database_password():
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=REPO, check=True, capture_output=True, text=True).stdout
    names = [n for n in listed.split("\0") if n and (REPO / n).is_file()]
    assert names, "git listed no files, so nothing was checked"
    found = []
    for name in names:
        data = (REPO / name).read_bytes()
        if b"NEO4J_PASS" not in data or b"\0" in data:  # a NUL byte: not text, git's own rule
            continue
        text = data.decode("utf-8", errors="replace")
        found += [f"{name}:{line}" for line in written_in_lines(text, PLACEHOLDERS.get(name, frozenset()))]
    if found:  # not an assert on the text: pytest would print what it compared
        pytest.fail("a Neo4j password variable is given a written-in value; write $NEO4J_PASSWORD, or list a harmless "
                    "placeholder with its file in PLACEHOLDERS: " + ", ".join(found), pytrace=False)


# `@` stands for the variable's name, so that this file does not hold what it looks for.
@pytest.mark.parametrize("line", [
    '@="x" python -m pytest tests/',
    "export @='x'",
    '''@="it's" seldon go''',
    '"@": "x"',
    r'{\"@\": \"x\"}',
    'os.getenv("@", "x")',
    'os.environ.get("@", default="x")',
    'os.getenv("@") or "x"',
    'os.environ["@"] = "x"',
    'TEST_@="x"',
    '@="$HOME-x"',
])
@pytest.mark.parametrize("name", ["NEO4J_PASSWORD", "NEO4J_PASS"])
def test_each_way_of_writing_one_in_is_found(line, name):
    assert written_in_lines("first line\n" + line.replace("@", name)) == [2]


@pytest.mark.parametrize("line", [
    '@="$NEO4J_PASSWORD" python -m pytest tests/',
    '@="${NEO4J_PASSWORD}" seldon go',
    "@=$NEO4J_PASSWORD seldon go",
    'os.getenv("@", "")',
    'os.environ["@"]',
    'names = ["@", "NEO4J_PASS"]',
    'Set `@` in `.env`, then run "seldon go".',
])
def test_naming_the_variable_or_referring_to_it_is_not(line):
    assert written_in_lines(line.replace("@", "NEO4J_PASSWORD")) == []


def test_a_placeholder_is_allowed_only_where_it_is_listed():
    line = '@="unused"'.replace("@", "NEO4J_PASSWORD")
    assert written_in_lines(line, {"unused"}) == []
    assert written_in_lines(line) == [1]
