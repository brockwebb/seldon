"""SEL-004: `dispatch.max_parallel: 1` reproduces the pre-SEL-004 dispatcher byte for byte.

`cc_tasks/2026-10-07_SEL-004_worktree_per_task_dispatch.md` decision 2 and Tests: the default
must change nothing in any project until it opts in. "Nothing" is tested here against a
RECORDED transcript, not against a reading of the code: the scenario below was run with the
dispatcher as it stood at main 77464f1 (before SEL-004) and its normalized transcript written to
`tests/fixtures/dispatch_serial_transcript.txt`. The test runs the same scenario on the current
code, once with no `max_parallel` key and once with `max_parallel: 1`, and compares bytes.

The transcript is everything an operator or a replay can see: each pass's output (what the
launchd wrapper logs), every line of the event store, every per-task dispatch log, the commit
subjects on main, and the graph states. Only run-to-run noise is normalized (paths, host and
pid, uuids, timestamps, shas, wall clock); `dispatch_scaffold.normalize` numbers ids by first
appearance, so ids must also recur in the same places.

To re-record (only ever against a checkout of the pre-change dispatcher):
    SELDON_RECORD_SERIAL_TRANSCRIPT=1 python -m pytest tests/test_dispatch_serial_transcript.py

**Erratum, MODEL-001 (AD-035, 2026-10-09).** The launch deliberately changed: the session is the
lock's CLI with `--output-format stream-json --verbose` and `--model <id> --settings
{"switchModelsOnFlag":false}`, its stream ends in a result line, `dispatch_launched` carries a
`model` block, `dispatch_finished` a `model_receipt`, and the blocked line names the served model.
The fixture was re-recorded on the MODEL-001 code, and the re-recording was checked to equal the
pre-change fixture byte for byte once exactly those additions are removed (the strip script and
its `True` are in `cc_tasks/2026-10-09_MODEL-001_config_driven_model_selection_RESULT.md`). Every
other line, and so the serial behaviour this test exists to hold, is unchanged.

**Erratum, PA-001 (AD-036-R8, 2026-10-09).** Effort is now a declared input: the launch command
ends `--effort medium` (the `primary` role's level), `dispatch_launched`'s `model.effort` reads
`medium` where it read `default`, and `dispatch_finished`'s `model_receipt` carries `effort`.
Re-recorded on the PA-001 code; a per-line diff against the MODEL-001 fixture showed eight changed
lines, every change one of exactly those three insertions or that one substitution.

**Erratum, SQ-010 ADDENDUM 02 D3.4 (2026-10-11).** Every candidate now carries criterion c12, free space
against the launch's measured need, so each `dispatch_launched` criteria vector gains one `"c12": {...}` block
(two in this scenario). Its `free_bytes` is the conftest fake (10**15), which `normalize` numbers as a HEX token,
so every later HEX token's number shifts by one. Re-recorded twice on the D3.4 code (byte-identical), and checked
to equal the pre-change fixture once the two c12 blocks are removed and HEX tokens renumbered by first
appearance in both. Every other line is unchanged. c12's `footprint_bytes` and `need_bytes` are masked as
`<BYTES>`: they measure the committed tree, which differs between the two parametrizations by the
`max_parallel: 1` line in seldon.yaml.

**Erratum, QC-002 (AD-037-R6, 2026-10-14).** Each `dispatch_launched` now records station (a)'s premise review
(`premises`: the dispatcher's environment premise and the task's own, none in this scenario) and R7's
`inspection_reserve`. Re-recorded on the QC-002 code; the diff is the two launch lines, and the re-recording equals
the pre-change fixture once exactly those two keys are removed from both (checked with a regex strip, `True`).
Every other line is unchanged: the stations write nothing for a session that appends no station record.

**Erratum, FRICTION-001 (AD-038-R1, 2026-10-17).** The dispatcher reconciles before c7, whoever wrote a line, and
its event-store commit subject names the writers it found and the class: `... written by desktop; reconciled by the
standing dispatcher (event_store, AD-038-R1)` where it read `... written by the standing dispatcher`. The dirty-tree
pass's refusal gains one line naming the path the reconciler would not commit (`unreconciled: notes.txt: not
machine-written governed state (untracked)`). Re-recorded on the FRICTION-001 code; `diff` against the pre-change
fixture shows exactly twelve reworded subjects (six on the passes' output, six in the `git log` section) and the one
added refusal line, nothing else.

**Erratum, FRICTION-002 (AD-034 ADDENDUM 01, 2026-10-17).** The serial pass deliberately changed where its session
runs: every task runs in `.claude/worktrees/<stem>` on branch `worktree-<stem>`, launched with `--worktree <stem>`
and per-launch `--settings` hooks, and finishes through AD-034-R5/R6's merge. Each launch's criteria vector gains
c11; `dispatch_launched` gains `mode`, `worktree`, `branch` and its command those flags; the finish lines are the
worktree finish's (`session exit=...`, `merged ...`, `sweep: removed ...`, `undeclared writes ...`), and
`dispatch_finished` carries `outcome`, `classifier_blocks`, `stop_gate` and the worktree fields; a merged task adds
`worktree_removed` and a failed one `worktree_kept`; main's log gains the merged session commit. HEX tokens renumber
accordingly. Re-recorded twice on the FRICTION-002 code (byte-identical). The four scenarios and their outcomes (one
green launch completed, one failing launch blocked, the dirty-tree refusal, the held-lease refusal) are unchanged.

**Erratum, DISP-001R Part A (AD-034 ADDENDUM 01, 2026-10-19).** The CLI names the worktree: the launch passes a bare
`--worktree` (last on the line), `dispatch_launched` records `worktree`/`branch` as null with `worktree_named_by:
cli` and `stem`, and c11 reads `{worktree_dir, named_by, ignored}`. Each session's `init` adds a
`dispatch_worktree_named` record (task, stem, path, branch, base, the `init` line), which the finish commits ahead of
the merge, so the green launch pushes one more commit. The `launching` line reads `in a worktree the CLI names`. HEX
and UUID tokens renumber accordingly. The four scenarios and their outcomes are unchanged.

**Erratum, PRUNE-002 Part B (AD-038-R6, 2026-10-21).** Each `dispatch_launched` records `instruction_context`,
the bytes of instruction context the session receives (`seldon.core.instruction_context`). Its values depend on the
machine's standards file and the test graph, so it is masked whole as `<READING>`. Re-recorded on the PRUNE-002
code; the re-recording equals the pre-change fixture once exactly the two `"instruction_context": <READING>` keys
are removed (string strip, `True`). Every other line is unchanged.

**Erratum, SEL-017 (AD-034-R13, R14, 2026-10-29).** Each `dispatch_worktree_named` records `hooks_path`, the reading
of pointing the worktree's own `core.hooksPath` at `.githooks` (two records), and the merged finish's `merge`
records `linked_by_session` (one, empty). Re-recorded on the SEL-017 code; the re-recording equals the pre-change
fixture once exactly those three keys are removed (regex strip, `True`). Every other line is unchanged.

**Erratum, SEL-042 (AD-034-R26, 2026-11-21).** t1's session runs no check, so the round runs the project's gate
command (the scaffold now declares `gate_command: true`) before it merges: the merged finish's `merge.gate` records that
run instead of null, `merge.gate_evidence` names it (`merge_gate`), and the logs section gains `t1.gate.log`.
Re-recorded on the SEL-042 code; the re-recording equals the pre-change fixture once exactly those three additions are
removed (regex strip, `True`). Every other line is unchanged.

**Erratum, SEL-041 (AD-034-R33, R35, 2026-11-21).** Every gate run is one `gate_run` record, so t1's merge gate (the
scaffold declares no slices: `tier: full`, `reason: no_slices`) appends one `gate_run` event before the finish, and the
merge's `gate` (and `gate_evidence.gate`) gains `tier`, `reason`, `seconds` and `gate_run` (the record's id). A gate's
wall seconds are masked as `<SECONDS>`. The gate log is the pre-change log, byte for byte. Re-recorded on the SEL-041
code; the re-recording equals the pre-change fixture once exactly the `gate_run` line and those four keys are removed,
the journal commit that carries the record no longer names it (`, gate_run`, one line fewer), and UUID and HEX tokens
are renumbered (`docs/evidence/sel041/transcript_check.py`, `True`). Every other line is unchanged.

**Erratum, SEL-043 (AD-037-R17, R18, R21, 2026-11-24).** Station (a)'s premise is narrowed to the window in which a
producer can change what this project reads, so each launch's `premises.environment` reads the new statement and gains
`not_holding` and `pins` (both empty here: the scaffold names no sibling), and the `gate_run` record gains its wall
clock (`started_at`, `ended_at`, `wall_seconds`, `asleep_s`; the last two masked as `<SECONDS>`). Re-recorded on the
SEL-043 code; it equals the pre-change fixture once exactly those keys are removed and the old statement put back
(`docs/evidence/sel043/transcript_check.py`, `True`; a planted change to one outcome reads `False`). Every other line
is unchanged: the lease's phases are on the lease file, which the transcript does not read.

**Erratum, SEL-052 (AD-036-R31, 2026-11-26).** `seldon hooks install` now writes the relative `.githooks` into the
checkout's own `config.worktree`, and `git worktree add` copies that file into each new worktree (git 2.50.1), so
pointing a dispatched worktree finds it already pointed: both `dispatch_worktree_named` records' `hooks_path.changed`
read `false` where they read `true`. Re-recorded on the SEL-052 code; it equals the pre-change fixture once exactly
those two values are put back (string replace, `True`). Every other line is unchanged.

**Erratum, SEL-115 (AD-038 ADDENDUM 24, 2026-12-03).** The tool gate holds the Network header, so its command line
gains ` --network-held` (both launch lines and the `limits_tried` spec), and `limits_tried`'s one untried `network` row
is replaced by the network's planted rows. Re-recorded on the SEL-115 code; it equals the pre-change fixture (commit
0bbe8f50's) once exactly those changes are undone (`docs/evidence/sel115/transcript_check.py`, `True`; a planted change
to one pass label reads unequal). Every other line is unchanged: the stub sessions run no Bash, so the egress reader
records nothing.

**Erratum, SEL-116 (SEL-105's ruling on factory filing 56b7439a, 2026-12-03).** A launch with no spend ceiling records
why: the scenario's tasks declare `**Spend:** zero model calls.` and no floor is measured when they launch, so both
`dispatch_launched` records gain `"ceiling_absent": {"estimate": 0, "reason": "zero_estimate_no_floor"}`. Re-recorded
on the SEL-116 code; it equals the pre-change fixture (commit 32b357e3's) once exactly those two keys are removed
(`docs/evidence/sel116/transcript_check.py`, `True`; a planted change to one reason reads unequal). Every other line is
unchanged.

**Erratum, SEL-136 (REVIEW-012 F-04, 2026-12-04).** The network's planted calls gain `none_mcp_resource` and
`listed_mcp_resource` (the MCP resource tools are MCP calls to the gate), so `limits_tried`'s rows gain those two
network rows. Re-recorded on the SEL-136 code with an absolute `PYTHONPATH` (the hooks run `python -P -m seldon` in the
scenario's project, where a relative one names nothing and the installed code answers); it equals the pre-change
fixture (commit 13459de8's) once exactly those two rows are removed (`docs/evidence/sel136/transcript_check.py`, `True`;
a planted change to one kept row's spelling reads unequal). Every other line is unchanged.

**Erratum, SEL-158 (factory F-079, 2026-12-06).** Passing the estimate is a look, the band the one spend stop: the
`spend_ceiling` row of `limits_tried` becomes `band` (request `{band, tokens}`) and a `spend_look` admit row follows it,
and each `dispatch_finished` gains `spend` (estimate, actual, ratio, class, passed_estimate). Re-recorded on the
SEL-158 code with an absolute `PYTHONPATH`; it equals the pre-change fixture once those rows and keys are removed and
HEX tokens are read without their numbers (`docs/evidence/sel158/transcript_check.py`, `True`). Every other line is
unchanged.

**Erratum, SEL-170 (SEL-158 ADDENDUM 01 and 02, SEL-170 ADDENDUM 01, 2026-12-10).** No session is stopped for spend
but at the kill multiple, which is off unless set: the `band` row of `limits_tried` becomes an `admit` row (refused
false), followed by `spend_kill`, `spend_kill_under` and `spend_kill_off` rows, and the controls' fingerprint carries
`spend_kill_multiple`. The base fixture also lacked keys main added after SEL-158's re-record (SEL-167's
`checks_unrunnable` and `parts_with_no_check_run` on each finish, SEL-163's `failed_files`), so this test was red on the
base. Re-recorded on the SEL-170 code with an absolute `PYTHONPATH`; it equals the pre-change fixture once those rows
and keys are removed and HEX tokens are read without their numbers (`docs/evidence/sel170/transcript_check.py`,
`True`; a planted rename of one kept row reads `False`). Every other line is unchanged.

**Erratum, SEL-279 (AD-038 ADDENDUM 31, 2026-12-23).** The network is tried with ten more plants (local tools whose
input reaches past the machine, and the same tools when it does not), so `limits_tried` gains ten rows. Re-recorded on
the SEL-279 code with an absolute `PYTHONPATH`; it equals the pre-change fixture once exactly those rows are removed
(`docs/evidence/network_gate_local_tools/transcript_check.py`, `True`; its planted control reads unequal).

**Erratum, SEL-283 (AD-034 ADDENDUM 48, 2026-12-23).** Each launch has a scratch folder: both `dispatch_launched`
records gain `scratch` (masked as `<SCRATCH>`, a path of the test session's), and the merged launch's folder goes with
its tree, so one `sweep: removed scratch` line and one `scratch_removed` record follow the tree's, and the commit that
carries the record names it. Re-recorded on the
SEL-283 code with an absolute `PYTHONPATH`; it equals the pre-change fixture once exactly those are removed and HEX and
UUID tokens are read without their numbers (`docs/evidence/task_scratch/tools/transcript_check.py`, `True`; its
planted control reads unequal).

**Erratum, SEL-287 (AD-038 ADDENDUM 32, 2026-12-24).** Every `dispatch_finished` carries `addenda_not_given`, empty in both
finishes here. Re-recorded on the SEL-287 code with an absolute `PYTHONPATH`; it equals the pre-change fixture once exactly
those two keys are removed (`docs/evidence/late_addenda/transcript_check.py`, `True`; its planted control reads unequal).

**Erratum, SEL-295 (AD-034 ADDENDUM 52, 2026-12-24).** Each launch is followed by a line naming the class that put the task
where it is, `  order: first_filed` for both launches here. Re-recorded on the SEL-295 code; `diff` against the pre-change
fixture shows exactly those two added lines.

**Erratum, SEL-298 (AD-037 ADDENDUM 19, 2026-12-25).** The launch line names `part-complete`'s `--part` option and says every
Part is owed a record. Not re-recorded: that one sentence was replaced in the fixture, in each of its six places, and the
SEL-298 code reproduces the edited fixture byte for byte.

**Erratum, SEL-302 (AD-038 ADDENDUM 33, 2026-12-25).** The launch line gains one sentence, on stopping only what the session
started, and `limits_tried` gains the `signals` control's nine rows. Re-recorded, and equal to the fixture before it once those
are removed and the HEX tokens renumbered (`docs/evidence/guard_signals/transcript_check.py`, `True`).

**Erratum, SEL-317 (AD-038 ADDENDUM 35, 2026-12-26).** `limits_tried` gains one `signals` row, the planted `unset TMPDIR`.
Re-recorded, and equal to the fixture before it by the same check (`True`).

**Erratum, SEL-320 (AD-038 ADDENDUM 36, 2026-12-26).** The guard refuses a default list of folders in every project, so
the tool gate's command line gains `--deny-path`, and `limits_tried` names the folder and gains its 32 `guard` rows.
The scenario's default is one folder that is on no machine (`GUARDED`), so the fixture holds nobody's
home directory. Re-recorded, and equal to the fixture before it once those are removed
(`docs/evidence/shared_secrets_folder/transcript_check.py`, `True`; its planted control reads unequal).

**Erratum, SEL-361 (AD-035 ADDENDUM 05, 2026-12-29).** The launch command gains `--permission-prompts none`. Re-recorded, and
equal to the fixture before it once the flag's six occurrences are removed (`True`).

**Erratum, SEL-363 (2026-12-29).** Each `dispatch_finished` carries `tests_removed_unsaid`, empty in both here, and the merge
record `merged_onto`. Re-recorded, and equal to the fixture before it once those are removed and HEX tokens are read without
their numbers (`docs/evidence/deleted_tests/transcript_check.py`, `True`; its planted control reads unequal).

**Erratum, SEL-364 (AD-034-R81, 2026-12-29).** Each `dispatch_finished` carries `left_running`, empty in both here. Re-recorded, and
equal to the fixture before it once those are removed (`docs/evidence/owned_stop/transcript_check.py`, `True`; its planted control
reads unequal).
"""
from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

from seldon.commands.dispatch import dispatch_group
from seldon.core import controls as C
from seldon.core import dispatch as D
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import (
    RESEARCH_YAML, add_task, events_dump, git, make_project, normalize, register, run_cli,
    task_states, write_stub,
)

pytestmark = pytest.mark.usefixtures("neo4j_available")

FIXTURE = Path(__file__).parent / "fixtures" / "dispatch_serial_transcript.txt"
RECORD_ENV = "SELDON_RECORD_SERIAL_TRANSCRIPT"
#: SEL-320: the scenario's guarded folder. Under no home directory, so the planted lines read the same on every machine.
GUARDED = "/nonexistent/seldon-guarded"


def _scenario(tmp_path, driver, dispatch_extra) -> str:
    """Four passes: a green launch, a failing launch, a dirty tree, a held lease."""
    domain_config = load_domain_config(RESEARCH_YAML)
    # DESK-001 made `dirty_tree` alarm on its first pass. The recorded transcript is the serial
    # dispatcher's launch path, not its alarm thresholds, so the scenario keeps the uniform
    # threshold it was recorded under; the new default has its own tests.
    p = make_project(tmp_path, real_probe=True, dispatch_extra={"stuck_after_passes_by_criterion": {},
                                               **dispatch_extra})
    for stem in ("t1", "t2", "t3"):
        add_task(p, stem)
    write_stub(p, {"t1": {"complete": True, "write": {"out/t1.txt": "one\n"}},
                   "t2": {"exit": 1, "result": False}})
    register(p, driver, domain_config, "t1", "2026-09-15T00:00:01Z")
    register(p, driver, domain_config, "t2", "2026-09-15T00:00:02Z")
    out = []

    def once(label):
        res = run_cli(p, dispatch_group, ["once"])
        out.append(f"## pass: {label}\nexit={res.exit_code}\n{res.output}")

    once("t1 green")
    once("t2 fails")
    (p / "notes.txt").write_text("operator scratch\n", encoding="utf-8")
    register(p, driver, domain_config, "t3", "2026-09-15T00:00:03Z")
    once("dirty tree")
    lease = D.Lease(p / ".seldon" / "dispatch.lock").__enter__()
    try:
        once("lease held")
    finally:
        lease.__exit__(None, None, None)

    out.append("## events\n" + events_dump(p))
    for log in sorted((p / "logs" / "dispatch").glob("*.log")):
        out.append(f"## log {log.name}\n" + log.read_text(encoding="utf-8"))
    out.append("## git log main\n" + git(p, "log", "--format=%s", "main").stdout)
    out.append("## git status\n" + git(p, "status", "--porcelain").stdout)
    out.append("## graph\n" + "\n".join(f"{k} {v}" for k, v in
                                       sorted(task_states(driver).items())))
    # c12's byte counts are the size of the committed tree, and the two parametrizations commit different
    # seldon.yaml files (one has `max_parallel: 1`), so the counts differ by exactly that line. They are the
    # measurement's inputs, not the serial behaviour this test holds; masked the way wall clock is.
    text = re.sub(r'"(footprint_bytes|need_bytes)": \d+', r'"\1": <BYTES>', "\n".join(out))
    # PRUNE-002's instruction-context reading measures the machine's standards file and the go output against
    # the test graph, neither of which is the serial behaviour this test holds; its tests are
    # tests/test_prune002_go_generated.py. The reading is a flat object, masked whole.
    text = re.sub(r'"instruction_context": \{[^{}]*\}', '"instruction_context": <READING>', text)
    # SEL-041 (AD-034-R33): a gate run's wall seconds, in its `gate_run` record and the merge's `gate`, are wall clock.
    text = re.sub(r'"seconds": [0-9.]+', '"seconds": <SECONDS>', text)
    # SEL-043 (AD-037-R21): the record's wall seconds and the power log's sleep are wall clock too.
    text = re.sub(r'"(wall_seconds|asleep_s)": (?:[0-9.]+|null)', r'"\1": <SECONDS>', text)
    # SEL-094: the machine's load and CPU count on gate, launch and finish records, and each gate
    # run's id (its record's `run_id` and the log's `gate run` line), are the machine's and the clock's, not the
    # serial behaviour this test holds.
    text = re.sub(r'"(load1|load1_start|load1_end)": (?:[0-9.]+|null)', r'"\1": <LOAD>', text)
    text = re.sub(r'"cpu_count": (?:\d+|null)', '"cpu_count": <CPUS>', text)
    text = re.sub(r'\d{8}T\d{6}Z-[0-9a-f]{8}', '<RUN>', text)
    # SEL-283: a launch's scratch folder is under the test session's own temporary folder (`tests/conftest.py`).
    text = re.sub(r'[^\s"]*/scratch_home/[^\s"]+', "<SCRATCH>", text)
    return normalize(text, p) + "\n"


@pytest.mark.parametrize("dispatch_extra", [{}, {"max_parallel": 1}],
                         ids=["no_key", "max_parallel_1"])
def test_max_parallel_1_reproduces_the_recorded_serial_transcript(
        tmp_path, neo4j_driver, clean_test_db, monkeypatch, dispatch_extra):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    defaults = tmp_path / "guard_defaults.yaml"
    defaults.write_text(f"deny_paths: [{GUARDED}]\n", encoding="utf-8")
    monkeypatch.setattr(C, "GUARD_DEFAULTS_FILE", defaults)
    transcript = _scenario(tmp_path, neo4j_driver, dispatch_extra)
    if os.getenv(RECORD_ENV) == "1":
        if dispatch_extra:
            pytest.skip("recording uses the no-key run only")
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(transcript, encoding="utf-8")
        pytest.skip(f"recorded {FIXTURE}")
    assert transcript == FIXTURE.read_text(encoding="utf-8")
