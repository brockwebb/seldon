"""SEL-250: the push fold keeps a `record: rehit` line as a re-hit, not as an unknown record.

`cc_tasks/2026-12-13_SEL-250_the_push_fold_keeps_a_rehit_line.md`. Factory's W19 has its reader write a
`record: rehit` line, with the same fields as a push line, at each later match of a key whose lesson was already
pushed in the session (factory DN-029 H1). `fold_pushes` carries those lines as `rehits` (a count) and `rehit` (the
lines' `PUSH_FIELDS`) beside `pushed` and `lessons`; a file with no rehit line folds exactly as before.
"""
from __future__ import annotations

import json

from seldon.core import recall as RC

from tests.test_the_context_managers_thin_callers_in_seldon import FAILURE, PUSH, _config, _launch, _stand_in

REHIT_1 = {**PUSH, "record": "rehit", "at": "2026-12-13T17:05:00.000+00:00", "tool_use_id": "t5"}
REHIT_2 = {**PUSH, "record": "rehit", "at": "2026-12-13T17:09:00.000+00:00", "tool_use_id": "t9"}
UNKNOWN = {"at": "2026-12-13T17:10:00.000+00:00", "record": "something_new", "session_id": "s1"}


def _fold(tmp_path, rows):
    lines = "\n".join(json.dumps(r) for r in rows) + "\n"
    ctx = _launch(tmp_path, _config(_stand_in(tmp_path, pushes=lines)))
    return RC.fold_pushes(ctx, task_id="T", child_session_id="child-1")


def test_rehit_lines_are_folded_beside_the_pushes(tmp_path):
    out = _fold(tmp_path, [PUSH, REHIT_1, REHIT_2, UNKNOWN])
    assert out["pushed"] == 1
    assert out["rehits"] == 2
    assert out["rehit"] == [{k: r[k] for k in RC.PUSH_FIELDS} for r in (REHIT_1, REHIT_2)]
    assert [row["lesson_id"] for row in out["lessons"]] == ["seldon:LESSON-002"]
    assert list(out["failures"]) == ["unknown_record"]
    assert len(out["failures"]["unknown_record"]) == 1
    assert '"something_new"' in out["failures"]["unknown_record"][0]["line"]


def test_a_file_with_no_rehit_line_folds_as_before(tmp_path):
    out = _fold(tmp_path, [PUSH, FAILURE])
    assert out["pushed"] == 1 and out["rehits"] == 0 and out["rehit"] == []
    assert out["lessons"] == [{k: PUSH[k] for k in RC.PUSH_FIELDS}]
    assert list(out["failures"]) == ["index_missing"]


def test_a_missing_push_file_has_zero_rehits(tmp_path):
    ctx = _launch(tmp_path, _config(_stand_in(tmp_path)))
    out = RC.fold_pushes(ctx, task_id="T", child_session_id="child-1")
    assert out["pushes_file_present"] is False
    assert out["rehits"] == 0 and out["rehit"] == [] and out["failures"] == {}
