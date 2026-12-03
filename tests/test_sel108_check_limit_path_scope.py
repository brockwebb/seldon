"""SEL-108 (REVIEW-009 F-06): a check-limit category keeps a command's path scope.

`mask_command` masked every token with a `/` to one `<path>`, so `pytest tests/ -q` (the whole suite) and
`pytest tests/test_x.py -q` (one file) were one category, and a whole `sh -c '<string>'` was one `<path>` token. The
samples a category pools must be exchangeable (the 1/(n + 1) argument for `min_samples`; RFC 6298 keeps one estimator
per path), so the category keeps the shape of each path (a directory, a file and its suffix, a node id), the count of
path arguments, and the words of a shell's `-c` string.
"""
from __future__ import annotations

import pytest

from seldon.core import check_limits as CL
from seldon.core.events import make_event

HAND = 1800.0
CFG = CL.load_config(None)
FILE_CMD = "python -m pytest tests/test_x.py -q"
DIR_CMD = "python -m pytest tests/ -q"


def _gate_event(command: str, seconds: float, i: int) -> dict:
    ev = make_event("stop_gate", "cc", "accepted",
                    {"task_id": "t", "parts": [{"part": "A", "checks": [
                        {"command": command, "outcome": "pass", "exit": 0, "seconds": seconds}]}]})
    ev["timestamp"] = f"2026-11-{1 + i // 24:02d}T{i % 24:02d}:00:00Z"
    return ev


def test_sel108_whole_directory_check_is_not_stopped_at_twice_a_single_files_longest_pass():
    """F-06 as run on the reviewed snapshot: 22 single-file passes at 5 s gave the directory command stop_s 10.0."""
    history = CL.store_history([_gate_event(FILE_CMD, 5.0, i) for i in range(22)], "proj")
    lim = CL.limit_for(DIR_CMD, repository="proj", hand_s=HAND, cfg=CFG, history=history)
    assert lim["n"] == 0 and lim["basis"] == "hand"
    assert lim["stop_s"] >= HAND
    # The single-file command still pools its own 22 passes (R50: two files of one shape are one category).
    own = CL.limit_for("python -m pytest tests/test_y.py -q", repository="proj", hand_s=HAND, cfg=CFG,
                       history=history)
    assert own["n"] == 22 and own["basis"] == "computed"


@pytest.mark.parametrize("a, b", [
    ("python -m pytest tests/ -q", "python -m pytest tests/test_x.py -q"),          # directory vs file
    ("python -m pytest tests/test_x.py -q", "python -m pytest tests/test_x.py::test_a -q"),  # file vs node id
    ("grep -q x docs/a.md", "grep -q x seldon/a.py"),                              # a file's kind is its suffix
    ("pytest tests/test_a.py -q", "pytest tests/test_a.py tests/test_b.py -q"),    # the count of path arguments
])
def test_sel108_path_shapes_and_counts_are_different_categories(a, b):
    assert CL.category("r", a) != CL.category("r", b)


@pytest.mark.parametrize("a, b", [
    ("python -m pytest tests/test_a.py -q", "python -m pytest tests/test_b.py -q"),
    ("python -m pytest tests/test_a.py::test_x -q", "python -m pytest tests/test_b.py::TestY::test_z -q"),
    ("python -m pytest tests/sel/ -q", "python -m pytest tests/other/ -q"),
    ("test -f cc_tasks/2026-11-27_SEL-056_x_RESULT.md", "test -f cc_tasks/2026-11-28_SEL-062_y_RESULT.md"),
])
def test_sel108_paths_of_one_shape_are_still_one_category(a, b):
    assert CL.category("r", a) == CL.category("r", b)


def test_sel108_sh_c_strings_running_different_commands_are_different_categories():
    a = CL.category("r", "sh -c 'cd tests/ && python -m pytest tests/ -q'")
    b = CL.category("r", "sh -c '! git diff --name-only main...HEAD | grep -q .'")
    assert a != b
    # The string is re-split and its words masked, so two runs of one command on different files are one category.
    assert CL.category("r", "bash -c 'grep -q 3599df8e docs/a.md'") == \
        CL.category("r", "bash -c 'grep -q 0ce7f383 docs/b.md'")
    assert CL.mask_command("/bin/sh -ec 'test -f docs/a.md && pytest tests/'") == \
        "<path> -ec 'test -f <file.md> && pytest <dir>'"


def test_sel108_mask_command_shapes():
    assert CL.mask_command("python -m pytest tests/ tests/test_a.py tests/test_b.py::test_c -q") == \
        "python -m pytest <dir> <file.py> <node> -q"
    assert CL.mask_command("/opt/anaconda3/bin/python x.py --record=docs/a.yaml") == \
        "<path> <file.py> --record=<file.yaml>"
    # A string with spaces is not a path: a `python -c` program is kept, with its ids, hashes and dates masked.
    assert CL.mask_command("python -c 'import os; os.path.getsize(\"/tmp/a\")'") == \
        "python -c 'import os; os.path.getsize(\"/tmp/a\")'"
    # A URL is not a path.
    assert CL.mask_command("curl https://example.org/a.json") == "curl https://example.org/a.json"
