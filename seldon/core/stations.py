"""AD-037-R6's four inspection stations for a dispatched session: premise review, first article, milestone with
earned value, and andon with huddle (QC-002). Pure or filesystem-local: no Neo4j, no launch.

**What each station reads and writes** (record names are the event types below; every record carries `task_id`):

* **(a) premise review**, before launch: the task's `**Premises:**` block, plus one premise the dispatcher adds to
  every task (`environment_in_flight`). A false `check:` premise refuses the launch as `dispatch_refused` with reason
  `premise_false`; `judgment:` premises are listed in `dispatch_launched` and not evaluated (QC-003 supplies the
  calibrated checker, AD-037-R3 and R5).
* **(b) first article**: the session appends `first_article` after the first unit of a loop the task declares in
  `**First article:**`; the station runs the declared check over that output and writes `first_article_pass` or a
  `session_stop`.
* **(c) milestone**: the session appends `part_complete` at each Part boundary; the station runs the Part's
  `check:` criteria, computes CPI (earned value over actual cost; PMI 2003, ANSI/EIA-748) and writes `milestone`. A
  failed check writes a `session_stop`; CPI below the configured line writes a `huddle` and does not stop.
* **(d) andon and huddle** (AD-032 FC-28, FC-29): any station, the session or the operator writes `session_stop`; the
  session halts at its next boundary and writes `andon_halted`. A hard stop (the spend kill point, SEL-170, or the
  disk ceiling, or an operator's
  `--hard` for FC-32's toxic tier) that is not answered by `andon_halted` within the reap interval is reaped by the
  lease holder, which writes `andon_reaped`. A `huddle` stays open until `huddle_closed` names its cause and gate.

The prior art each piece is taken from: SAE AS9102B (first article: objective evidence before production); earned
value management (CPI = EV / AC; PMI, "Earned value: the good, the bad, and the ugly", 2003); jidoka and the andon
cord (Ohno 1988) for "any station stops the line, the stop waits on nobody"; Wheeler's individuals (XmR) chart for
R8's chart, drawn only from `qc.chart_min_points` points on (FC-15). See
`docs/design/AD-037_in_process_quality_control_for_dispatched_sessions.md` section 2.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shlex
import shutil
import statistics
import subprocess
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

import yaml

from seldon.core import criteria
from seldon.core import workspace_port as WP
from seldon.core.timestamps import parse_ts as _parse_ts  # SEL-077 (REVIEW-004 F-07): the one parser, UTC

# ------------------------------------------------------------------------------------------- the records

EVENT_PART_COMPLETE = "part_complete"
#: SEL-386 (AD-037-R39): a session says a declared Part was left undone on purpose, why, and which task carries it.
EVENT_PART_LEFT = "part_left"
EVENT_MILESTONE = "milestone"
EVENT_FIRST_ARTICLE = "first_article"
EVENT_FIRST_ARTICLE_PASS = "first_article_pass"
EVENT_SESSION_STOP = "session_stop"
EVENT_ANDON_HALTED = "andon_halted"
EVENT_ANDON_REAPED = "andon_reaped"
EVENT_HUDDLE = "huddle"
EVENT_HUDDLE_CLOSED = "huddle_closed"
#: FRICTION-002 Part C: what the Stop hook found when the session tried to end (the milestone station reads it).
EVENT_STOP_GATE = "stop_gate"
#: FRICTION-002 Part D: one action the auto-mode classifier blocked, from the session's `PermissionDenied` hook.
EVENT_CLASSIFIER_BLOCK = "classifier_block"
#: SEL-072 (REVIEW-003 F-14, AD-037-R9 as read by AD-037 ADDENDUM 09): the parallel supervisor's inspector ran on its
#: session, recorded once per launch at its first inspection (`dispatch_worktree.recorded_inspector`), with the error
#: that inspection recorded, if any. `stations_live()['worktree']` reads the code path; this is the run on record, which
#: `seldon dispatch status` shows (`supervisor_inspection`).
EVENT_SUPERVISOR_INSPECTED = "supervisor_inspected"
#: SEL-072 (REVIEW-003 F-20, AD-038-R27 as amended by AD-038 ADDENDUM 21): one pass's premise checks that timed out,
#: with each one's consecutive count (`premise_timeout_streaks`); an empty `counts` ends every streak of the task.
EVENT_PREMISE_TIMED_OUT = "premise_timed_out"
#: SEL-158 (factory F-079, answering FAC-280's filing of 2026-12-05): a session's tokens passed its `**Spend:**`
#: estimate times `spend_ceiling_factor`. A measurement (estimate, tokens, ratio, class) and a point to look, written
#: once per launch by the inspector and rung down the notifier the held alarm uses; it stops nothing. Prior art:
#: Shewhart 1931 (a limit from observed variation triggers a look for a cause, not a stop); the SRE book's ticket
#: against page (factory `docs/evidence/fac280/prior_art.md`).
EVENT_SPEND_ESTIMATE_PASSED = "spend_estimate_passed"
#: SEL-170 (SEL-158 ADDENDUM 02 items 1 and 2): the first time a session passes a spend point other than the factor
#: look, one record and nothing else: `point` is `sd2` or `sd3` (two and three standard deviations of the logarithm
#: of actual over estimate above its mean, `qc.spend_points`, computed by `seldon qc spend-points`) or `band` (the
#: machine's `job_token_cap_default` through `dispatch.standing_band_ref`, which SEL-158 kept as a hard stop and
#: SEL-170 made a record). The records are there to be charted (Shewhart 1931: a point outside a limit computed from
#: the process's own variation calls for a look for a cause, not a stop).
EVENT_SPEND_POINT_PASSED = "spend_point_passed"
#: The point names `spend_point_passed` carries. The factor look keeps its own record, `spend_estimate_passed`.
SPEND_POINT_SD = ("sd2", "sd3")
SPEND_POINT_BAND = "band"
#: SEL-170 ADDENDUM 01: the one spend stop. A session whose tokens pass `dispatch.stations.spend_kill_multiple` times
#: its own estimate (over the measured floor, as the look is) is stopped hard with this reason, and the record below is
#: written; its finish files one read-only investigation (`seldon.core.spend_investigation`). Off when the key is
#: absent.
STOP_REASON_SPEND_KILL = "spend_kill"
EVENT_SPEND_KILLED = "spend_killed"
#: How many of the stopped session's last tool calls the kill record keeps: what it was doing when it was stopped, for
#: the investigation to start from (enough to see a loop of the same call, bounded so the record stays small).
KILL_LAST_ACTIONS = 10
#: How much of each kept tool call's input the kill record keeps.
KILL_ACTION_INPUT_CHARS = 300
#: How much of a blocked tool call's input `classifier_block` keeps: enough to judge a false positive by, bounded so a
#: blocked heredoc does not grow the tracked event store by its size.
CLASSIFIER_INPUT_CHARS = 500
#: The CLI's own text when its auto-mode breaker trips in a headless session (3 consecutive or 20 total blocks;
#: CLI 2.1.302: `Agent aborted: too many classifier denials in headless mode`). Read from the session's log.
CLASSIFIER_BREAKER_TEXT = "too many classifier denials in headless mode"


def breaker_in_cli_record(lines) -> str | None:
    """SEL-165 (filing dc4c5ad8): where the CLI itself recorded its breaker in one session's log lines, or None.

    Read only from the CLI's own channels, never from conversation (`docs/evidence/sel165/record.md`):

    * ``result.errors``: a `result` record's `errors` list. CLI 2.1.337 throws the breaker as an error, and a turn
      that throws ends in the run's `result` record, subtype `error_during_execution`, carrying the message there.
      A `result` record's `result` field is not read: it is the final assistant text, which may quote anything.
    * ``stderr``: a line that is not stream-json, after the CLI's first record. The CLI's stderr is merged into the
      log (`dispatch_worktree._run`); the plain lines before its first record are `_run`'s header and the launch
      prompt it quotes, which are the dispatcher's.

    A `user` record (a tool result, which holds whatever file or command output the session read) and an `assistant`
    record (the model's text) are payload. SEL-110 read `stations.py`, which holds this text, and its finish was
    recorded `classifier_breaker` from it. Control information is read from the producer's status channel only."""
    seen_record = False
    for ln in lines:
        if not ln.strip() or ln.startswith("=== ") or ln.startswith("EXIT="):
            continue
        if not ln.startswith("{"):
            if seen_record and CLASSIFIER_BREAKER_TEXT in ln:
                return "stderr"
            continue
        try:
            obj = json.loads(ln)
        except json.JSONDecodeError:
            # A line that opens like a record and is not one is neither a record nor stderr the CLI wrote whole.
            continue
        if not isinstance(obj, dict):
            continue
        seen_record = True
        if obj.get("type") == "result":
            errors = obj.get("errors")
            if isinstance(errors, list) and any(CLASSIFIER_BREAKER_TEXT in str(e) for e in errors):
                return "result.errors"
    return None
#: Station (a)'s refusal reasons, written on `dispatch_refused` (`seldon.core.dispatch.EVENT_REFUSED`).
REFUSED_PREMISE_FALSE = "premise_false"
REFUSED_ENVIRONMENT_IN_FLIGHT = "environment_in_flight"

#: The records that make each station live, by AD-037-R6 letter. AD-037-R9's opt-in precondition reads this
#: (`stations_live`), and `tests/test_dispatch_parallel_held.py` drives each through the code path.
STATION_RECORDS = {
    "a": ("dispatch_refused:" + REFUSED_PREMISE_FALSE, "dispatch_refused:" + REFUSED_ENVIRONMENT_IN_FLIGHT),
    "b": (EVENT_FIRST_ARTICLE, EVENT_FIRST_ARTICLE_PASS, EVENT_SESSION_STOP),
    "c": (EVENT_PART_COMPLETE, EVENT_MILESTONE),
    "d": (EVENT_SESSION_STOP, EVENT_ANDON_HALTED, EVENT_ANDON_REAPED, EVENT_HUDDLE, EVENT_HUDDLE_CLOSED),
}

#: The session-side exit code meaning "a stop is written: halt at this boundary". Distinct from 1 (error) and 2
#: (click usage), so a session's shell can tell a halt from a mistake.
HALT_EXIT = 3

#: Stop kinds. `line` is a station's or the session's stop; `andon` the operator's; `hard` the dispatcher's
#: enforced stop, the only kind that is ever reaped.
STOP_KINDS = ("line", "andon", "hard")

# ------------------------------------------------------------------------------------------- the config

#: `dispatch.stations` defaults. Each value's basis is stated, and each is overridable per project, so installing
#: this build changes no config file.
STATIONS_DEFAULTS = {
    # AD-037-R7: inspection costs at most 10% of the task's estimate. No measured basis; the actual share is charted.
    "inspection_reserve_share": 0.10,
    # The judgment sampler's rate with a full reserve. ASSUMPTION, inert until QC-003 calibrates a checker: no
    # judgment output is read before then (AD-037-R3, R5). The rate falls linearly with the reserve (R7).
    "judgment_sample_rate": 0.25,
    # QC-002 Part C step 1: "nothing within three polls is a huddle". The task's number.
    "first_article_polls": 3,
    # QC-002 Part C step 2: a hard stop is reaped only when no `andon_halted` came within one poll interval.
    "reap_after_intervals": 1,
    # SEL-158 (factory F-079): where the LOOK is taken, as a multiple of the task's declared estimate: a session past
    # it writes one `spend_estimate_passed` and runs on. It is not where a session is stopped (SEL-170: nothing about
    # spend stops a session but `spend_kill_multiple`). The key keeps its name because the launch record, the controls'
    # fingerprint and four
    # consumers' configurations read it. INHERITED, no measured basis: every QC and SQ task's stop condition was the
    # estimate plus 20% (QC-002: 1.5M, stop at 1.8M; SQ-015 the same).
    "spend_ceiling_factor": 1.2,
    # SEL-170 ADDENDUM 01 (the operator's words of 2026-12-07 06:51 EST): the one spend stop, as a multiple of the
    # task's own `**Spend:**` estimate (over the measured floor, as the look is). A placeholder the operator chose on
    # 2026-12-07, at 10, to be tightened from the record; its range is computed the way SEL-158 ADDENDUM 01 computes the
    # deviation points (the long-run record of actual over estimate, with a recent window beside it for drift), and
    # `seldon qc spend-points --kill-multiple <m>` prints where a value sits in that distribution. A kill writes
    # `spend_killed`, and the finish files one read-only investigation. None, the default, is OFF: no session is
    # stopped for spend at any multiple. Code first, setting second (SEL-176, SEL-174R ADDENDUM 02): the key is set in
    # seldon.yaml only after the release that reads it is promoted, since the running release refuses a key it does
    # not know.
    "spend_kill_multiple": None,
    # SEL-170 ADDENDUM 01 section 2 item 2: the model role the kill's investigation task runs on. `judge` is the role
    # the read-only diagnoses (DIAG-001 to DIAG-005) run on; models/registry.yaml holds no role named for root cause.
    "spend_investigation_model": "judge",
    # DISP-001R Part B step 1: the spend ceiling's floor is the median token reading at the first inspection over
    # this many of the repository's most recent finished launches. The window is the task's number; the floor
    # itself is measured, never configured (`spend_floor`).
    "floor_launches": 10,
    # How long one `check:` command may run before it is a failure. ASSUMPTION: the longest single check in
    # this portfolio's tasks is a full seldon suite, about 15 minutes; twice that.
    "check_timeout_s": 1800,
    # FRICTION-002 Part C: how long the Stop hook may run all of a session's declared Parts' checks before the CLI
    # kills it (the hook's `timeout`, seconds). ASSUMPTION: two `check_timeout_s`, since a task's Parts rarely
    # carry more than two suite-sized checks; a killed hook lets the session end, and its milestones then wait
    # unanswered, which `seldon dispatch inspect` shows.
    "stop_gate_timeout_s": 3600,
    # LOOP-001 Part A (AD-034 ADDENDUM 04): what a Stop round's fingerprint masks before it is hashed, so two rounds
    # compare equal when only a volatile span differs. pytest prints its run time on its summary line ("1 failed in
    # 0.42s") on every run, so without the duration mask two identical pytest failures never match and the
    # no-progress rule could not fire on the commonest check; timestamps, addresses and temporary paths are the
    # same class. Each is a regular expression replaced by `<v>`. A pattern too broad hides real progress (the
    # session is let go a round early and is not merged); one too narrow leaves the CLI's own cap as the backstop.
    "no_progress_volatile": [
        r"\b\d+(?:\.\d+)?\s?(?:s|ms|sec|secs|seconds)\b",
        r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?",
        r"\b0x[0-9a-fA-F]+\b",
        r"pytest-\d+",
        r"\btmp[A-Za-z0-9_]{6,}\b",
        # SEL-257 (filing 9cdae1cd, icsp_notebook ICSP-019): pip's temporary directories, `tempfile.mkdtemp(prefix=
        # f"pip-{kind}-")` (pip/_internal/utils/temp_dir.py), the kinds pip names, then mkdtemp's 8 characters from
        # `[a-z0-9_]`. A passing `make ci-local` printed a new `pip-build-env-<8>` each round and no round repeated.
        r"\bpip-(?:build-env-install|build-env|build-tracker|ephem-wheel-cache|req-build|req-tracker|modern-metadata"
        r"|metadata|uninstall|install|unpack|download|wheel|target)-[a-z0-9_]{8}\b",
        # SEL-257 (ADDENDUM 01, factory DIAG-028): pytest's summary prints the duration twice, `in 92.45s (0:01:32)`
        # (`_pytest.terminal.format_session_duration`, a `timedelta`, with `N day(s), ` past a day); the seconds
        # form is masked above, this is the clock form.
        r"\((?:\d+ days?, )?\d+:\d{2}:\d{2}(?:\.\d+)?\)",
    ],
    # SEL-257 (filing 9cdae1cd ADDENDUM 01): a Stop round's row with no `output_sha256` (the scoped gate's, kept as
    # the gate output's last 300 characters by `dispatch_stations._stop_gate_plan`; the gate's tree, merge, section
    # and answers rows) is fingerprinted as its `tail` masked with `no_progress_volatile`, then cut to its last this
    # many characters. The cut is after the mask, so a longer duration that moved the 300-character window by a
    # character moves nothing inside this one. ASSUMPTION: two thirds of the gate row's 300 characters; the
    # remaining 100 is the room the masked spans may shrink by (DIAG-028's summary spans are under 20 characters).
    # A smaller window sees less of a red gate's output (fewer failing test names); a larger one, at or over 300,
    # brings the shift back. No measured basis of seldon's own.
    "no_progress_tail_chars": 200,
    # SEL-070 (REVIEW-002 F-02, AD-038-R27 as amended by ADDENDUM 20): how long a launch premise may wait before it is
    # a false premise with its Issue, counted from the later of the wait's first record and the date the premise
    # names. Airflow's `BaseSensorOperator.timeout` default, 60 * 60 * 24 * 7 seconds: the prior art R27's wait cites
    # fails at its timeout, and seven days is that sensor's own default. No measured basis of seldon's own.
    "premise_wait_timeout_s": 7 * 24 * 3600,
    # SEL-072 (REVIEW-003 F-20, AD-038-R27 as amended by AD-038 ADDENDUM 21): consecutive passes on which a premise's
    # check timed out (no reading) before station (a) records it `unrunnable`, with its Issue; fewer is a wait. One slow
    # pass under load is not a defect a person must resolve. Kubernetes' probe `failureThreshold` default, 3 ("when a
    # probe fails, Kubernetes tries failureThreshold times before giving up"): the same question, a check that gave no
    # answer in time. No measured basis of seldon's own.
    "premise_timeouts_before_unrunnable": 3,
    # Where the projects this task's environment includes are named (premise `environment_in_flight`): a
    # `path#key` reference to a list of sibling repository names (squiddy: `squiddy/kit.yaml#environment_packages`).
    # Unset means `decisions.repositories` in this project's seldon.yaml.
    "environment_ref": None,
    # STATION-001 (AD-037-R15): the python a check's `pytest`, `seldon` and `python` run as, and whose `bin` a check
    # and the dispatched session get first on PATH. A path relative to the project's primary checkout (squiddy:
    # `.venv/bin/python`, PEP 405), resolved and checked at load. Unset means the dispatcher's own interpreter
    # (`sys.executable`), which is right for a project whose environment IS the dispatcher's, as seldon's is.
    "interpreter": None,
    # SEL-095 (AD-034 ADDENDUM 23, factory DN-013): the constants of the computed check limit, a mapping validated by
    # `check_limits.load_config` over `check_limits.CHECK_LIMIT_DEFAULTS` (each constant's basis is stated there).
    # Unset means those defaults. The Stop gate and the re-gate run each check under its computed point to look and
    # point to stop; `check_timeout_s` above is the hand limit a command with no recorded pass starts from.
    "check_limit": None,
}

#: Keys an earlier build read that are withdrawn, with why. The loader names the ruling, so a seldon.yaml that still
#: carries one is refused with its reason rather than as an unknown key.
WITHDRAWN_KEYS = {
    "stop_hook_block_cap": "withdrawn by LOOP-001 (AD-034 ADDENDUM 04): the Stop hook lets a session go when two "
                           "consecutive rounds make no progress, not at a count; the CLI's own cap is the backstop",
    "cpi_huddle_below": "withdrawn by SEL-204 (AD-037-R36, AD-037 ADDENDUM 15): a CPI reading is a `milestone` row for "
                        "R8's chart and opens no huddle; the launch's spend signal is SEL-158's "
                        "`spend_estimate_passed`",
}

#: A `**Parts:**` header's shares must sum to 1 within this. Two-decimal shares of four Parts round to within 0.01.
PARTS_SUM_TOLERANCE = 0.011

#: Issue states in which a `premise_false` Issue still holds its task (seldon/domain/research.yaml, Issue).
ISSUE_OPEN_STATES = ("open", "in_progress", "blocked")


class StationsConfigError(ValueError):
    """A `dispatch.stations` value is malformed."""


def load_stations_config(cfg: dict, project_dir: Path | None = None) -> dict:
    """`dispatch.stations` over `STATIONS_DEFAULTS`, validated. Unknown keys refuse: a misspelt ceiling would
    otherwise be silently the default. A relative `interpreter` resolves against `project_dir`'s primary checkout (`resolve_interpreter`, SEL-018);
    `load_dispatch_config` passes it and writes the absolute path back, so every later load sees the resolved one."""
    block = (cfg or {}).get("stations") or {}
    if not isinstance(block, dict):
        raise StationsConfigError(f"dispatch.stations must be a mapping, got {block!r}")
    withdrawn = sorted(set(block) & set(WITHDRAWN_KEYS))
    if withdrawn:
        raise StationsConfigError("; ".join(f"dispatch.stations.{k} is {WITHDRAWN_KEYS[k]}" for k in withdrawn))
    unknown = sorted(set(block) - set(STATIONS_DEFAULTS))
    if unknown:
        raise StationsConfigError(f"dispatch.stations has unknown key(s) {unknown}; known: {sorted(STATIONS_DEFAULTS)}")
    out = {**STATIONS_DEFAULTS, **block}
    for key in ("inspection_reserve_share", "judgment_sample_rate", "spend_ceiling_factor",
                "check_timeout_s", "premise_wait_timeout_s"):
        v = out[key]
        # SEL-065 (factory bd6d853d): IEEE 754 NaN compares false with everything, so `nan <= 0` is False and a YAML
        # `.nan` passed this check; `.inf` passed too. A non-finite ceiling never binds and a non-finite timeout lets a
        # check hang the gate, so both are refused here as any other bad value is.
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
            raise StationsConfigError(f"dispatch.stations.{key} must be a positive finite number, got {v!r}")
    for key in ("first_article_polls", "reap_after_intervals", "stop_gate_timeout_s", "floor_launches",
                "premise_timeouts_before_unrunnable", "no_progress_tail_chars"):
        v = out[key]
        if isinstance(v, bool) or not isinstance(v, int) or v < 1:
            raise StationsConfigError(f"dispatch.stations.{key} must be a whole number of at least 1, got {v!r}")
    kill = out["spend_kill_multiple"]
    # SEL-170 ADDENDUM 01: absent (None) is off; a value is a positive finite multiple. A malformed one refuses here
    # rather than reading as off, so a typo never silently removes the one stop the operator set.
    if kill is not None and (isinstance(kill, bool) or not isinstance(kill, (int, float)) or not math.isfinite(kill)
                             or kill <= 0):
        raise StationsConfigError(f"dispatch.stations.spend_kill_multiple must be a positive finite multiple of the "
                                  f"task's estimate, or absent (off), got {kill!r}")
    model = out["spend_investigation_model"]
    if not isinstance(model, str) or not model.strip():
        raise StationsConfigError(f"dispatch.stations.spend_investigation_model must be a model role name, got "
                                  f"{model!r}")
    vol = out["no_progress_volatile"]
    if not isinstance(vol, list) or not all(isinstance(x, str) for x in vol):
        raise StationsConfigError(f"dispatch.stations.no_progress_volatile must be a list of regular expressions, "
                                  f"got {vol!r}")
    for x in vol:
        try:
            re.compile(x)
        except re.error as exc:
            raise StationsConfigError(f"dispatch.stations.no_progress_volatile: {x!r} does not compile: {exc}") from exc
    out["interpreter"] = resolve_interpreter(out["interpreter"], project_dir)
    from seldon.core import check_limits as CL
    try:
        out["check_limit"] = CL.load_config(out["check_limit"])
    except CL.CheckLimitConfigError as exc:
        raise StationsConfigError(str(exc)) from exc
    return out


def resolve_interpreter(value, project_dir: Path | None) -> str | None:
    """`dispatch.stations.interpreter` as an absolute path, or None when undeclared. A declared path that is not an
    executable file refuses here, never later as a silent fall back to the dispatcher's own python (AD-037-R15). The
    path is not resolved through symlinks: a venv's `bin/python` is a link, and its `bin` is what PATH needs."""
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise StationsConfigError(f"dispatch.stations.interpreter must be a non-empty path string, got {value!r}")
    path = Path(value).expanduser()
    if not path.is_absolute():
        if project_dir is None:
            raise StationsConfigError(f"dispatch.stations.interpreter {value!r} is relative and no project directory "
                                      f"was given to resolve it against")
        # SEL-018: against the primary checkout, where the operator's venv is; a linked worktree has none.
        from seldon.core import worktree as WT
        path = WT.anchor(Path(project_dir)).absolute() / path
    if not path.exists():
        raise StationsConfigError(f"dispatch.stations.interpreter {value!r} does not exist (looked for {path})")
    if not path.is_file() or not os.access(path, os.X_OK):
        raise StationsConfigError(f"dispatch.stations.interpreter {value!r} is not an executable file ({path})")
    return str(path)


def interpreter_kw(scfg: dict) -> dict:
    """`{"interpreter": <path>}` for a station's `run`, or `{}` when undeclared, so an undeclared project's call is
    today's call exactly."""
    return {"interpreter": scfg["interpreter"]} if scfg.get("interpreter") else {}


def interpreter_env(interpreter: str, env: dict) -> dict:
    """What a process under `interpreter` gets so that its children resolve the same python: the interpreter's `bin`
    first on `PATH`, and `VIRTUAL_ENV` its parent (what a venv's `activate` sets, PEP 405)."""
    bin_dir = Path(interpreter).parent
    rest = [x for x in (env.get("PATH") or "").split(os.pathsep) if x and x != str(bin_dir)]
    return {"PATH": os.pathsep.join([str(bin_dir), *rest]), "VIRTUAL_ENV": str(bin_dir.parent)}


# ------------------------------------------------------------------------------------------- the task file

_PARTS_RE = re.compile(r"^\s*\*\*Parts:\*\*\s*(?P<v>.+?)\s*$", re.MULTILINE)
_PART_ITEM_RE = re.compile(r"^(?:Part\s+)?(?P<name>[A-Za-z0-9][A-Za-z0-9_-]*)\s*[:=]?\s+(?P<share>\d*\.?\d+)$")
#: A Part's heading: `## Part A: title`, `## Part A. title`, `## Part A — title`, or `## Part A` alone on its line.
#: SEL-065 (factory b251a249): the bare form was not matched, so critical-thinking-ai CTAI-023's `## Part A` had no
#: section, its four checks were read by no station, and the Stop gate passed it with `checks: []`.
_PART_HEADING_RE = re.compile(r"^(?P<hashes>#{1,6})[ \t]+Part[ \t]+(?P<name>[A-Za-z0-9][A-Za-z0-9_-]*?)[ \t]*(?:[:.—-]|$)",
                              re.MULTILINE)
_ANY_HEADING_RE = re.compile(r"^(?P<hashes>#{1,6})\s", re.MULTILINE)
_PREMISES_HEADER_RE = re.compile(r"^\s*\*\*Premises:\*\*\s*(?P<rest>.*)$")
_PREMISE_RE = re.compile(r"^\s*(?:[-*]\s+)?premise:\s*(?P<statement>.+?)\s*\|\s*(?P<kind>check|judgment):\s*(?P<rest>.+?)\s*$")
#: SEL-040 Part D (AD-038-R27): a premise line's optional last field, `| at: launch`.
_PREMISE_AT_RE = re.compile(r"\s*\|\s*at:\s*(?P<at>[A-Za-z_]+)\s*$")
#: The `at:` values a premise may carry. `launch`: registration records the premise unevaluated and station (a)
#: evaluates it before the session starts. A premise with no `at:` is evaluated at both, as before.
PREMISE_AT_VALUES = ("launch",)
_FIRST_ARTICLE_RE = re.compile(r"^\s*\*\*First article:\*\*\s*(?P<loop>[^,]+?)\s*,\s*(?P<rest>.+?)\s*$", re.MULTILINE)
_BACKTICK_RE = re.compile(r"`([^`]+)`")


def parse_parts(text: str) -> dict:
    """The `**Parts:**` header: `{declared, parts: [{name, share}], error}`. Shares must sum to 1.

    `A 0.35, B 0.25, C 0.25, D 0.15.` is the form; `Part A: 0.35` and `A=0.35` read the same."""
    m = _PARTS_RE.search(text)
    if not m:
        return {"declared": False, "parts": [], "error": None}
    raw = m.group("v").strip().rstrip(".").strip()
    parts, bad = [], []
    for item in (s.strip() for s in raw.split(",")):
        im = _PART_ITEM_RE.match(item)
        if not im:
            bad.append(item)
            continue
        parts.append({"name": im.group("name"), "share": float(im.group("share"))})
    if bad or not parts:
        return {"declared": True, "parts": [], "error": f"Parts entries do not parse as `<name> <share>`: {bad or raw!r}"}
    names = [p["name"] for p in parts]
    if len(set(names)) != len(names):
        return {"declared": True, "parts": [], "error": f"Parts names repeat: {names}"}
    total = sum(p["share"] for p in parts)
    if abs(total - 1.0) > PARTS_SUM_TOLERANCE:
        return {"declared": True, "parts": [], "error": f"Parts shares sum to {total:.3f}, not 1"}
    return {"declared": True, "parts": parts, "error": None}


#: SEL-017 Part C (AD-034-R15): the one Part a task with no `**Parts:**` header is read as, by `part-complete` and
#: the stations. The same default `returns.py` writes into a return's task file.
DEFAULT_PARTS = ({"name": "A", "share": 1.0},)


def task_parts(text: str) -> dict:
    """`parse_parts` for the session side and the stations: a task with no header is one Part, `A 1.00`, with
    `defaulted` True, so `part-complete` can run and CPI is computed over that one Part.

    Only absence defaults. A header that is present and does not parse keeps its error: a wrong header is the
    author's to fix, not one to guess at. Registration does not call this; it still refuses a new file without the
    header (`parts_registration_refusal`, SEL-011), so the default reaches only tasks registered before that gate,
    whose base file is immutable."""
    parsed = parse_parts(text)
    if parsed["declared"]:
        return {**parsed, "defaulted": False}
    return {"declared": False, "parts": [dict(p) for p in DEFAULT_PARTS], "error": None, "defaulted": True}


def part_section(text: str, name: str) -> str | None:
    """The text of `## Part <name>: ...` up to the next heading of the same or a higher level."""
    for m in _PART_HEADING_RE.finditer(text):
        if m.group("name") != name:
            continue
        level = len(m.group("hashes"))
        end = len(text)
        for h in _ANY_HEADING_RE.finditer(text, m.end()):
            if len(h.group("hashes")) <= level:
                end = h.start()
                break
        return text[m.start():end]
    return None


def check_command(criterion: str) -> str | None:
    """The command of a criterion marked `check:` (AD-037-R1), or None for any other criterion.

    The forms in use: `` `check: CMD` rest ``, `` `check:` `CMD` rest ``, and a bare `check: CMD`. A backtick span is
    the command; with none, the rest of the line is."""
    c = criterion.strip()
    if c.startswith("`check:`"):
        m = _BACKTICK_RE.search(c[len("`check:`"):])
        return m.group(1).strip() if m else None
    if c.startswith("`check:"):
        end = c.find("`", 1)
        cmd = c[len("`check:"):end if end > 0 else None].strip()
        return cmd or None
    if c.startswith("check:"):
        rest = c[len("check:"):].strip()
        m = _BACKTICK_RE.match(rest)
        return (m.group(1).strip() if m else rest) or None
    return None


def judgment_criterion(criterion: str) -> str | None:
    c = criterion.strip()
    for lead in ("`judgment:`", "`judgment:", "judgment:"):
        if c.startswith(lead):
            return c[len(lead):].strip(" `") or None
    return None


#: SEL-058 (AD-037-R22): a marked line standing on its own at the start of a line in a Part, outside an Acceptance list.
_BARE_MARK_RE = re.compile(r"^`?(?:check|judgment):")
#: SEL-224: the same mark opening a column-0 list item with no Acceptance label above it (SEL-215's form,
#: ``- `check: CMD` passes.``). `- premise: ... | check: ...` opens with `premise:`, so it is not one.
_LIST_MARK_RE = re.compile(r"^(?:[-*]|\d+[.)])\s+(?P<item>`?(?:check|judgment):.*)$")


def bare_marked_lines(section: str) -> list[str]:
    """The Part's marked lines outside a fenced block, at column 0: written on their own (`check: CMD`,
    `` `check: CMD` ``, `judgment: why`; HB-221's form, directly under `## Part A:`, SEL-058), or opening a list item
    with no Acceptance label above it (``- `check: CMD` passes.``; SEL-215's form, SEL-224). SEL-058 chose to read a
    marked line an author wrote rather than refuse it, and the list form is read for the same reason: an absent check
    denies (AD-034-R26), so a check nobody reads is a defect. An indented item is not read here: a nested list quotes
    or explains (this task's own step 2 quotes the form), and a labelled list is `criteria.acceptance_criteria`'s.
    A column-0 item under a label is read by both; the callers keep each command once."""
    out, fenced = [], False
    for line in section.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        if _BARE_MARK_RE.match(line):
            out.append(line.strip())
            continue
        m = _LIST_MARK_RE.match(line)
        if m:
            out.append(m.group("item").strip())
    return out


def part_criteria(text: str, name: str) -> dict:
    """A Part's marked criteria: `{checks: [command], judgments: [why], section_found}`.

    SEL-058 (AD-037-R22): both forms are read, each command once, in order: the criteria under an Acceptance label
    (AD-037-R1) and a marked line standing on its own in the Part. hazbrief HB-221 and HB-222 wrote the second form
    under every Part, as SEL-042's return told them to ("give each Part a `check:` line"), and the Stop gate recorded
    `checks: []`, so the merge round ran the full gate as their evidence. SEL-224: the second form includes a column-0
    list item that opens with the mark under no label (SEL-215's two checks were recorded `checks: []` the same way)."""
    section = part_section(text, name)
    if section is None:
        return {"checks": [], "judgments": [], "section_found": False}
    found = [c for _, c in criteria.acceptance_criteria(section)] + bare_marked_lines(section)

    def once(items):
        seen = []
        for item in items:
            if item and item not in seen:
                seen.append(item)
        return seen
    return {"checks": once(check_command(c) for c in found),
            "judgments": once(judgment_criterion(c) for c in found),
            "section_found": True}


#: SEL-065 (factory b251a249): registration's refusal of a file whose declared Part has no section while the file
#: carries `check:` criteria no found Part section owns: those checks would be run by no station.
PARTS_SECTION_MISSING = "parts_section_missing"


def unowned_checks(text: str, names: list) -> dict:
    """`{missing: [Part names with no section], checks: [commands no found section owns]}` for the given Parts.

    A check is owned when it sits in a found Part's section (the reading `part_criteria` gives the stations). One in an
    Acceptance list or on a bare line outside every found section is run by nobody: the Stop gate reads Parts only.
    Parts missing with no unowned check is not a defect: a task whose Parts are named in prose and carries no check
    loses nothing (43 of 456 November task files across six repositories, measured 2026-11-29 for SEL-065)."""
    missing = [n for n in names if part_section(text, n) is None]
    if not missing:
        return {"missing": [], "checks": []}
    owned = {c for n in names if n not in missing for c in part_criteria(text, n)["checks"]}
    every = [check_command(c) for _, c in criteria.acceptance_criteria(text)] + \
        [check_command(c) for c in bare_marked_lines(text)]
    seen = []
    for c in every:
        if c and c not in owned and c not in seen:
            seen.append(c)
    return {"missing": missing, "checks": seen}


def parts_section_refusal(text: str) -> str | None:
    """`parts_section_missing` when a declared Part has no section and the file's checks would be run by no station
    (`unowned_checks`), else None. Fail-safe defaults (AD-034-R26): an absent check denies, so a check nobody runs is
    refused where its author can still fix it, not found at the merge round (AD-037-R24)."""
    parsed = parse_parts(text)
    if not parsed["declared"] or parsed["error"]:
        return None
    found = unowned_checks(text, [p["name"] for p in parsed["parts"]])
    if not found["checks"]:
        return None
    return (f"{PARTS_SECTION_MISSING}: Part(s) {', '.join(found['missing'])} declared in `**Parts:**` have no section "
            f"(a heading `## Part <name>: <title>` or `## Part <name>` alone on its line), so {len(found['checks'])} "
            f"check(s) in this file would be run by no station: "
            + "; ".join(f"`{c}`" for c in found["checks"][:5])
            + ". Put each Part's Acceptance list under its own Part heading (AD-037-R1, R24).")


#: SEL-110 (factory 8f17ed37, AD-037-R24 as amended; SEL-146 in every project): registration's refusal of a check whose meaning needs a shell. A check runs
#: by exec with no shell (`check_argv`; a premise likewise, AD-038-R5), so the shell syntax in it reaches argv
#: literally and the check can never mean what its author wrote.
CHECK_NEEDS_SHELL = "check_needs_shell"

#: POSIX Shell Command Language §2.3 rule 6 / §2.10: the characters an unquoted operator is made of. `(` and `)` are
#: §2.9.4's subshell operators, the same class (shlex's own `punctuation_chars` set).
_SHELL_OPERATOR_CHARS = "&|;<>()"
#: §2.5.2's special parameters, expanded after `$` like a name (§2.6.2).
_SHELL_SPECIAL_PARAMS = "@*#?-$!0123456789"
#: §2.2.3: inside double quotes a backslash escapes only these.
_DQUOTE_ESCAPABLE = '$`"\\\n'
#: Programs whose `-c` operand is a shell script (POSIX `sh`, and the shells that accept its `-c`). That word reaches
#: the shell as written, since `check_argv`'s shlex.split expands nothing, and the shell reads it: the form a
#: `check_needs_shell` refusal tells its author to use, so nothing in it is named.
_SHELL_PROGRAMS = ("sh", "bash", "dash", "zsh", "ksh")
#: §2.9.1 / XBD 3.235: a variable assignment before a command name is a word whose unquoted characters before its
#: first `=` form a name (§2.10.2 rule 7). Under exec that word is the program (SEL-146, REVIEW-013 F-03).
_SHELL_NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


#: SEL-167 (§2.9.2): what a command's first word may follow for a `!` there to be the reserved word: the start
#: (None), a list or pipeline separator, or a subshell's `(`. After a redirection operator the next word is a file.
_BANG_FOLLOWS = (None, ";", "&&", "||", "|", "(")
#: The two ways out of a `bang` refusal (SEL-167; filing 61723744).
BANG_WAYS_OUT = ("a leading `!` negates only under a shell: put the command under one, `sh -c \"! ...\"`, or "
                 "use an inverted test whose exit itself says absence (`test ! -f a`, or a check that passes when "
                 "the thing is absent)")


def _is_shell_script_word(words: list) -> bool:
    """Whether the word after `words` is a shell's `-c` script: the first word is a shell and the one before is a
    single-dash option cluster holding `c` (`-c`, `-ec`, `-lc`)."""
    if len(words) < 2 or os.path.basename(words[0]) not in _SHELL_PROGRAMS:
        return False
    prev = words[-1]
    return prev.startswith("-") and not prev.startswith("--") and "c" in prev[1:]


def _expansion_at(command: str, i: int) -> bool:
    """Whether the `$` at `i` begins a parameter expansion or a command substitution (§2.6.2, §2.6.3): followed by a
    name's first character, a special parameter, `{` or `(`. A `$` before anything else is a literal dollar."""
    nxt = command[i + 1:i + 2]
    return bool(nxt) and (nxt.isalpha() or nxt == "_" or nxt in "{(" or nxt in _SHELL_SPECIAL_PARAMS)


def shell_syntax(command: str) -> list:
    """The words in `command` whose meaning needs a shell: `[{word, kind}]`, empty when its argv is what it says.

    One reader for every check and premise (SEL-110). It scans the command as POSIX shell token recognition does
    (§2.3), keeping each character's quoting, and names:

    * `operator`: an unquoted control or redirection operator (§2.3, §2.10: `&&`, `||`, `;`, `|`, `&`, `>`, `>>`, `<`,
      `>&`, `(`, `)`); `a 2>&1` names `>&`;
    * `parameter expansion` / `command substitution`: a `$NAME`, `${...}`, `$(...)` or a backtick that is unquoted or
      inside double quotes (§2.6.2, §2.6.3); single quotes make it literal;
    * `pattern`: an unquoted `*`, `?`, or a `[` that a later unquoted `]` in the same word closes (§2.13; a lone `[`,
      the `test` command, is a literal);
    * `tilde`: a word beginning with an unquoted `~` (§2.6.1 tilde expansion): `test -f ~/x` (SEL-146);
    * `comment`: an unquoted `#` beginning a word, named with the rest of its line, which a shell discards (§2.3 rule
      9): `pytest tests/ # slow`; a `#` inside a word (`a#b`) is a literal (SEL-146);
    * `assignment`: a word `NAME=...` (unquoted name, unquoted `=`) before a command's name (§2.9.1): `FOO=1 pytest`
      execs a program named `FOO=1`. The same word as a later argument (`env PYTHONPATH=. pytest`) is the argv it
      says and is not named (SEL-146).
    * `bang`: an unquoted `!` that is a command's first word, at the start or after `;`, `&&`, `||`, `|` or `(`
      (§2.9.2: the reserved word that negates a pipeline's exit status). Under exec it is a program named `!`, exit
      127 (SEL-167, factory FAC-228). A `!` that is an argument (`test ! -f a`) is the argv it says and is not named.

    A quoted character is one argv character for its program and is never named, so `grep -q "a|b" f` and
    `sh -c "ls x_*.json"` pass. The `-c` script of a shell (`_SHELL_PROGRAMS`) is never named either, though §2.6.2
    expands a `$` inside double quotes: `check_argv`'s shlex.split expands nothing, so `sh -c "test $(cmd) -le 2"`
    hands `sh` the script as written and sh expands it, which is the meaning its author wrote (seldon's task files carry 63
    `sh -c` checks with shell syntax in their script; naming a double-quoted `$` in them would have refused 7 more
    files, every one a check that runs; `docs/evidence/sel110/`). `shlex.shlex(posix=True, punctuation_chars=True)` was the task's suggestion and was
    not used: in POSIX mode it drops the quotes it reads, so a quoted `*` and an unquoted one are the same token, and
    its non-POSIX mode splits a word mixing quoted and unquoted parts (`a"b c"d`) in two. An unterminated quote is not
    this reader's to report: it is read to the end."""
    return _scan_shell(command)[0]


def _scan_shell(command: str) -> tuple:
    """`shell_syntax`'s scan: `(found, pieces)`. `pieces` is every token in order, `("word", text)` with its quotes
    removed or `("op", text)`, which `_script_commands` groups into simple commands (SEL-278)."""
    found, word, flags, words = [], [], [], []
    pieces = []
    quoted = []              # per character of `word`: whether it was quoted or escaped (§2.2)
    i, n = 0, len(command)
    bracket_open = None      # index in `word` of an unquoted `[` not yet closed
    started = False          # whether a word has begun (`""` is a word)
    assigning = True         # whether every word of this command so far is an assignment (§2.9.1)
    after = None             # the operator this command follows, None at the start (SEL-167: where `!` is reserved)

    def is_assignment(text: str) -> bool:
        eq = text.find("=")
        return eq > 0 and not any(quoted[:eq + 1]) and _SHELL_NAME_RE.fullmatch(text[:eq]) is not None

    def end_word():
        nonlocal bracket_open, started, assigning
        text = "".join(word)
        if started and not _is_shell_script_word(words):
            kinds = []
            if word and word[0] == "~" and not quoted[0]:
                kinds.append("tilde")
            if assigning and is_assignment(text):
                kinds.append("assignment")
            if text == "!" and not quoted[0] and not words and after in _BANG_FOLLOWS:
                kinds.append("bang")
            for kind in dict.fromkeys(kinds + flags):
                found.append({"word": text, "kind": kind})
        if started:
            assigning = assigning and is_assignment(text)
            words.append(text)
            pieces.append(("word", text))
        word.clear()
        quoted.clear()
        flags.clear()
        bracket_open = None
        started = False

    def take(chars: str, is_quoted: bool):
        word.extend(chars)
        quoted.extend([is_quoted] * len(chars))

    while i < n:
        c = command[i]
        if c == "#" and not started:
            # §2.3 rule 9: an unquoted `#` beginning a word begins a comment, to the end of its line.
            j = command.find("\n", i)
            j = n if j < 0 else j
            found.append({"word": command[i:j], "kind": "comment"})
            i = j
            continue
        if c not in " \t\n" and c not in _SHELL_OPERATOR_CHARS:
            started = True
        if c == "\\":
            take(command[i + 1:i + 2], True)
            i += 2
            continue
        if c == "'":
            j = command.find("'", i + 1)
            j = n if j < 0 else j
            take(command[i + 1:j], True)
            i = j + 1
            continue
        if c == '"':
            i += 1
            while i < n and command[i] != '"':
                d = command[i]
                if d == "\\" and command[i + 1:i + 2] and command[i + 1] in _DQUOTE_ESCAPABLE:
                    take(command[i + 1], True)
                    i += 2
                    continue
                if d == "$" and _expansion_at(command, i):
                    flags.append("command substitution" if command[i + 1] == "(" else "parameter expansion")
                elif d == "`":
                    flags.append("command substitution")
                take(d, True)
                i += 1
            i += 1
            continue
        if c in " \t\n":
            end_word()
            i += 1
            continue
        if c in _SHELL_OPERATOR_CHARS:
            end_word()
            j = i
            while j < n and command[j] in _SHELL_OPERATOR_CHARS:
                j += 1
            found.append({"word": command[i:j], "kind": "operator"})
            pieces.append(("op", command[i:j]))
            words.clear()          # the next word begins a new command (§2.9.1)
            assigning = True
            after = command[i:j]
            i = j
            continue
        if c == "$" and _expansion_at(command, i):
            flags.append("command substitution" if command[i + 1] == "(" else "parameter expansion")
        elif c == "`":
            flags.append("command substitution")
        elif c in "*?":
            flags.append("pattern")
        elif c == "[":
            bracket_open = len(word)
        elif c == "]" and bracket_open is not None and len(word) > bracket_open + 1:
            flags.append("pattern")
        take(c, False)
        i += 1
    end_word()
    return found, pieces


def file_checks(text: str) -> list:
    """Every `check:` command a task file carries for its stations: each Part's (`part_criteria`), the Acceptance
    lines and the bare marked lines anywhere in the file (`unowned_checks`'s reading), once each, in order."""
    parsed = parse_parts(text)
    names = [p["name"] for p in parsed["parts"]] if parsed["declared"] and not parsed["error"] else []
    every = [c for name in names for c in part_criteria(text, name)["checks"]]
    every += [check_command(c) for _, c in criteria.acceptance_criteria(text)]
    every += [check_command(c) for c in bare_marked_lines(text)]
    return list(dict.fromkeys(c for c in every if c))


def check_shell_refusal(commands: list, what: str = "check") -> str | None:
    """`check_needs_shell` naming each command whose meaning needs a shell and the words in it, else None (SEL-110,
    AD-037-R24 as amended). Fail-safe defaults (AD-034-R26): a check that cannot mean what it says is refused where its author
    can still fix it; the spec cannot be corrected after registration (AD-038-R48)."""
    bad, bang = [], False
    for cmd in dict.fromkeys(commands):
        hits = shell_syntax(cmd)
        bang = bang or any(h["kind"] == "bang" for h in hits)
        if hits:
            words = ", ".join(f"`{h['word']}` ({h['kind']})" for h in hits)
            bad.append(f"`{cmd}`: {words}")
    if not bad:
        return None
    return (f"{CHECK_NEEDS_SHELL}: {len(bad)} {what}(s) in this file use shell syntax, which a check never sees: "
            f"checks and premises run by exec with no shell (`stations.check_argv`: shlex.split, then exec), so the "
            f"word reaches the program literally and the check cannot mean what it says. " + "; ".join(bad)
            + ". Two forms run: one check per command (split `a && b` into two checks), or the whole command quoted "
              "under a shell, `sh -c \"...\"`. Nothing is expanded for a check (SEL-110, SEL-146, AD-037-R24)"
            + (f". For `!` (SEL-167): {BANG_WAYS_OUT}" if bang else ""))


def checks_registration_refusal(text: str) -> str | None:
    """`check_needs_shell` for a task file any `check:` of which needs a shell (`file_checks`), else None.

    SEL-146 (REVIEW-013 F-02, AD-037-R24 as amended): registration's own static check, in every project. SEL-110 ran
    it inside `parts_registration_refusal`, which returns first in a project naming no `qc.parts_baseline`, so factory,
    whose filing 8f17ed37 asked for the rule, never got it. Registration's only: the dispatcher never re-reads a
    registered task for it (AD-038-R48), so `dispatch.static_checks` calls it with `registration` alone."""
    return check_shell_refusal(file_checks(text))


def parse_premises(text: str) -> dict:
    """The `**Premises:**` block: `{declared, premises: [{line, statement, kind, command|why}], errors}`.

    Each line is `premise: <statement> | check: <command>` or `premise: <statement> | judgment: <why>`; the block
    runs from the header to the first blank line or heading. A line inside it that does not parse is an error, and
    station (a) refuses on it: a premise nobody can read is not a premise that holds."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not _PREMISES_HEADER_RE.match(line):
            continue
        out, errors = [], []
        rest = _PREMISES_HEADER_RE.match(line).group("rest").strip()
        body = ([(i + 1, rest)] if rest else []) + [(j + 1, lines[j]) for j in range(i + 1, len(lines))]
        for n, raw in body:
            if not raw.strip() or _ANY_HEADING_RE.match(raw):
                if n != i + 1:
                    break
                continue
            m = _PREMISE_RE.match(raw)
            if not m:
                errors.append({"line": n, "text": raw.strip()})
                continue
            value = m.group("rest").strip()
            at = _PREMISE_AT_RE.search(value)
            if at:
                if at.group("at") not in PREMISE_AT_VALUES:
                    errors.append({"line": n, "text": raw.strip(),
                                   "error": f"`at: {at.group('at')}` is not one of {', '.join(PREMISE_AT_VALUES)}"})
                    continue
                value = value[:at.start()].strip()
            span = _BACKTICK_RE.fullmatch(value)
            row = {"line": n, "statement": m.group("statement").strip(), "kind": m.group("kind")}
            row["command" if row["kind"] == "check" else "why"] = span.group(1).strip() if span else value
            if at:
                row["at"] = at.group("at")
            out.append(row)
        return {"declared": True, "premises": out, "errors": errors}
    return {"declared": False, "premises": [], "errors": []}


def parse_first_articles(text: str) -> list:
    """`**First article:** <loop name>, <check command>` lines: `[{loop, command}]`. The command may be in backticks;
    `{output}` in it is replaced by the first unit's output path, which is also in `SELDON_FIRST_ARTICLE_OUTPUT`."""
    out = []
    for m in _FIRST_ARTICLE_RE.finditer(text):
        rest = m.group("rest").strip().rstrip(".")
        span = _BACKTICK_RE.search(rest)
        out.append({"loop": m.group("loop").strip(), "command": (span.group(1) if span else rest).strip()})
    return out


# ------------------------------------------------------------------------------------------- tokens

#: The header line `seldon.commands.dispatch._run` writes before each session's output in its log.
_LOG_HEADER_RE = re.compile(r"^=== \S+ \| dispatch \|")


def session_tokens(log_path: Path) -> dict:
    """Tokens the latest session in a dispatch log has used, from the CLI's stream-json `usage` (QC-002 Part A).

    `tokens` is input plus cache writes plus output, the measure every QC and SQ RESULT reports against its estimate
    (SQ-015 RESULT line 3); cache reads are reported separately and not counted. Each assistant message's usage is
    counted once, by message id (stream-json repeats a message's usage on each of its content blocks). Only the
    output after the log's last `=== ... | dispatch |` header is read: a relaunch appends to the same log."""
    if not log_path.is_file():
        return {"tokens": None, "cache_read": None, "messages": 0, "error": f"no log at {log_path}"}
    usage: dict[str, dict] = {}
    with log_path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if _LOG_HEADER_RE.match(line):
                usage = {}
                continue
            if not line.startswith("{"):
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            msg = obj.get("message") if obj.get("type") == "assistant" else None
            if isinstance(msg, dict) and isinstance(msg.get("usage"), dict):
                usage[msg.get("id") or obj.get("uuid") or str(len(usage))] = msg["usage"]
    tokens = sum(int(u.get("input_tokens") or 0) + int(u.get("cache_creation_input_tokens") or 0)
                 + int(u.get("output_tokens") or 0) for u in usage.values())
    cache = sum(int(u.get("cache_read_input_tokens") or 0) for u in usage.values())
    return {"tokens": tokens, "cache_read": cache, "messages": len(usage), "error": None}


def launch_tokens(log_path: Path, launch_payload: dict) -> int | None:
    """`session_tokens` for the launch, plus the tokens its task's interrupted sessions spent before it (SEL-040,
    AD-034-R22: "Tokens already spent count toward the task's cap"). None while the log holds no reading."""
    from seldon.core.interruption import launch_prior_tokens
    tokens = session_tokens(log_path)["tokens"]
    return None if tokens is None else tokens + launch_prior_tokens(launch_payload)


_LOG_HEADER_TS_RE = re.compile(r"^=== (?P<ts>\S+) \| dispatch \|")


def _usage_tokens(u: dict) -> int:
    return (int(u.get("input_tokens") or 0) + int(u.get("cache_creation_input_tokens") or 0)
            + int(u.get("output_tokens") or 0))


def tokens_at(log_path: Path, launched_at: str, within_s: float) -> int | None:
    """Tokens (as `session_tokens` counts them) the session launched at `launched_at` had used `within_s` seconds
    after its log header: the reading its first inspection saw (DISP-001R Part B step 1).

    The session is the log's first segment whose `=== <ts> | dispatch |` header is at or after `launched_at` (the
    header is written after `dispatch_launched`, and a relaunch appends a later segment). An assistant record is
    counted when its own `timestamp` is within the window. None when the log or the segment is absent.
    """
    if not Path(log_path).is_file():
        return None
    start = _parse_ts(launched_at)
    if start is None:
        # SEL-072 (F-21): no launch time to find the session's segment by, so no reading (never a guessed one).
        return None
    header, usage = None, {}
    with Path(log_path).open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = _LOG_HEADER_TS_RE.match(line)
            if m:
                if header is not None:
                    break
                ts = _parse_ts(m.group("ts"))
                if ts is not None and ts >= start:
                    header = ts
                continue
            if header is None or not line.startswith("{"):
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            msg = obj.get("message") if obj.get("type") == "assistant" else None
            if not (isinstance(msg, dict) and isinstance(msg.get("usage"), dict) and obj.get("timestamp")):
                continue
            at = _parse_ts(obj["timestamp"])
            if at is not None and (at - header).total_seconds() <= within_s:
                usage[msg.get("id") or obj.get("uuid") or str(len(usage))] = msg["usage"]
    if header is None:
        return None
    return sum(_usage_tokens(u) for u in usage.values())


def spend_floor(project_dir: Path, events: list, within_s: float, launches: int, until: str | None = None,
                exclude_session: str | None = None) -> dict:
    """The spend ceiling's floor, measured (DISP-001R Part B step 1): the median of the token reading at the first
    inspection (`within_s` after launch) over the repository's last `launches` finished launches.

    A launch counts once it has a `dispatch_finished` (any outcome: DISP-001's reaped session is a data point) and
    its log yields a positive reading; a launch that never reached the model reads zero and says nothing about the
    cost of loading a session. `until` cuts the history at a timestamp (the weekly chart). `exclude_session` leaves
    out the session being inspected. Returns `{value, n, window, within_s, launches: [...]}`; `value` is None
    with no data point, and the ceiling is then the estimate's alone.
    """
    finished = {(e.get("payload") or {}).get("child_session_id") for e in events
                if e.get("event_type") == "dispatch_finished" and (until is None or _ts(e) <= until)}
    candidates = [e for e in events if e.get("event_type") == "dispatch_launched"
                  and (e.get("payload") or {}).get("child_session_id") in finished
                  and (e.get("payload") or {}).get("child_session_id") != exclude_session
                  and (e.get("payload") or {}).get("log_path")]
    points = []
    for e in reversed(candidates):
        if len(points) >= launches:
            break
        p = e["payload"]
        tokens = tokens_at(Path(project_dir) / p["log_path"], p.get("launched_at") or _ts(e), within_s)
        if tokens:
            points.append({"task_id": p.get("task_id"), "source_file": p.get("source_file"),
                           "child_session_id": p.get("child_session_id"), "launched_at": p.get("launched_at"),
                           "tokens": tokens})
    points.reverse()
    value = int(statistics.median([pt["tokens"] for pt in points])) if points else None
    return {"value": value, "n": len(points), "window": launches, "within_s": within_s, "launches": points}


#: SEL-116: why a launch has no spend ceiling (`spend_ceiling`'s `ceiling_absent.reason`).
CEILING_ABSENT_UNREADABLE = "estimate_unreadable"
CEILING_ABSENT_ZERO_NO_FLOOR = "zero_estimate_no_floor"


def spend_ceiling(estimate: int | None, factor: float, floor: dict | None) -> dict:
    """The token point to LOOK at a session (SEL-158; until then, of a hard stop; DISP-001R Part B step 1): never
    below the cost of loading a session. The name is kept for its callers; `ceiling` in the result is the look point.

    `ceiling = max(estimate, floor) x factor`. The task wrote `max(estimate x factor, floor)`; a ceiling AT the
    median first-inspection reading would stop about half the sessions whose estimate is below it at their first
    inspection, which is DISP-001's defect again, so the factor's margin applies to whichever term binds.

    SEL-116 (SEL-105's ruling on factory filing `56b7439a`): a Spend that reads as zero (`dispatch.spend_tokens`
    returns 0 for `zero model calls`) is an estimate below the floor, not an absent one: a session spends tokens to
    load before it does any work, so the floor binds. The ceiling is absent only when the estimate is unreadable
    (`None`, which registration's c4 already refuses) or is zero with no floor measured yet; the result then carries
    `ceiling_absent` with its reason, which the `stop_gate` and `dispatch_launched` records copy. Fail-safe defaults
    (Saltzer and Schroeder 1975): an absent limit is never silent.
    """
    value = (floor or {}).get("value")
    if estimate is None or not (estimate or value):
        reason = CEILING_ABSENT_UNREADABLE if estimate is None else CEILING_ABSENT_ZERO_NO_FLOOR
        return {"ceiling": None, "estimate": estimate, "factor": factor, "binding": None,
                "ceiling_absent": {"reason": reason, "estimate": estimate}}
    binding = "floor" if value and value > estimate else "estimate"
    out = {"ceiling": int(max(estimate, value or 0) * factor), "estimate": estimate, "factor": factor,
           "binding": binding}
    if binding == "floor":
        out["floor"] = {k: floor[k] for k in ("value", "n", "window", "within_s", "launches")}
    return out


#: SEL-158: the class a task without a `**Kind:**` header or a numbered file name is recorded under.
CLASS_UNNUMBERED = "unnumbered"
#: SEL-225: the class of a return (`seldon cc return`'s task, found by its `**Returns:**` header). Before, a return was
#: classed under its repository's file prefix, beside that repository's build tasks (HB's median actual 303k against
#: a return's ~100k; SEL-216's RESULT). Flyvbjerg 2006 step 1: the class must be "narrow enough to be truly comparable".
CLASS_RETURN = "return"


def task_class(text: str, source_file: str | None) -> str:
    """The task's class as seldon can read it (SEL-158): `return` when its header block carries a `**Returns:**`
    header (SEL-225), else its `**Kind:**` header (a filing) when it has one, else the prefix of the number its file
    name carries (`SEL`, `FAC`, `OODA`), else `unnumbered`.

    Only returns changed class in SEL-225 (OODA-372's decision): factory's OODA, REVIEW and DIAG already have their
    own prefix. A finish records the class this gives at that time, so factory's FAC-324 table reads `return` from
    the date SEL-225 merged; earlier finishes keep the prefix they were recorded under.

    Factory's own classes (`scripts/lessons.py` `task_class`, by its configured rules) are factory's; the record also
    carries `source_file`, from which a consumer applies its own."""
    from seldon.core.dispatch import _header_value
    from seldon.core.numbering import file_token
    from seldon.core.returns import HEADER_RETURNS
    returns = _header_value(text or "", HEADER_RETURNS)
    if returns and returns.strip():
        return CLASS_RETURN
    kind = _header_value(text or "", "Kind")
    if kind and kind.strip():
        return kind.strip().split()[0].strip(".,;").lower()
    tok = file_token(source_file) if source_file else None
    return tok.prefix if tok else CLASS_UNNUMBERED


def spend_measure(estimate: int | None, tokens: int | None) -> dict:
    """`{estimate, actual, ratio, passed_estimate}`: the pair factory charts to predict better (SEL-158, F-079 item
    1). `ratio` and `passed_estimate` are None unless both are read and the estimate is positive: none is invented."""
    ratio = round(tokens / estimate, 4) if (tokens is not None and estimate) else None
    return {"estimate": estimate, "actual": tokens, "ratio": ratio,
            "passed_estimate": None if ratio is None else ratio > 1}


def finish_spend(project_dir: Path, source_file: str, log_path: Path | None, launch_payload: dict | None) -> dict:
    """What every `dispatch_finished` carries about spend (SEL-158): the task's `**Spend:**` estimate, the tokens its
    launch used (`launch_tokens`, as the inspector reads them), their ratio and the task's class, whether or not the
    session passed its estimate."""
    from seldon.core.dispatch import spend_tokens, parse_headers, HEADER_SPEND
    task_file = Path(project_dir) / source_file
    text = task_file.read_text(encoding="utf-8", errors="surrogateescape") if task_file.is_file() else ""
    estimate = spend_tokens(parse_headers(text)[HEADER_SPEND]) if text else None
    tokens = launch_tokens(Path(log_path), launch_payload or {}) if log_path and Path(log_path).is_file() else None
    m = spend_measure(estimate, tokens)
    return {"estimate": m["estimate"], "actual": m["actual"], "ratio": m["ratio"],
            "class": task_class(text, source_file), "passed_estimate": m["passed_estimate"]}


def last_actions(log: Path, n: int = KILL_LAST_ACTIONS) -> list:
    """The last `n` tool calls a session's log records, oldest first: `[{tool, input}]`, each input cut to
    `KILL_ACTION_INPUT_CHARS` (SEL-170 ADDENDUM 01 section 2 item 1: the kill record carries what the session last
    did). Read from the CLI's `assistant` records' `tool_use` blocks only; a line that is not a record is skipped. An
    unreadable log gives an empty list, never an error: the kill must still be recorded."""
    try:
        lines = Path(log).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    out: list = []
    for ln in reversed(lines):
        if len(out) >= n:
            break
        if not ln.startswith("{") or '"tool_use"' not in ln:
            continue
        try:
            obj = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict) or obj.get("type") != "assistant":
            continue
        content = ((obj.get("message") or {}).get("content")) or []
        for block in reversed(content if isinstance(content, list) else []):
            if isinstance(block, dict) and block.get("type") == "tool_use" and len(out) < n:
                out.append({"tool": block.get("name"),
                            "input": json.dumps(block.get("input"), sort_keys=True)[:KILL_ACTION_INPUT_CHARS]})
    out.reverse()
    return out


def floor_by_week(project_dir: Path, events: list, within_s: float, launches: int) -> list:
    """`spend_floor` as it stood at the end of each ISO week with a finished launch (`seldon qc chart`, DISP-001R
    Part B step 1). `[{week, value, n}]`, oldest first."""
    weeks: dict[str, str] = {}
    for e in events:
        at = _parse_ts(_ts(e)) if e.get("event_type") == "dispatch_finished" else None
        if at is not None:
            y, w, _ = at.isocalendar()
            key = f"{y}-W{w:02d}"
            weeks[key] = max(weeks.get(key, ""), _ts(e))
    out = []
    for week in sorted(weeks):
        f = spend_floor(project_dir, events, within_s, launches, until=weeks[week])
        out.append({"week": week, "value": f["value"], "n": f["n"]})
    return out


def cpi(parts: list, completed: list, tokens: int | None, estimate: int | None) -> dict:
    """Earned value over actual cost, both as shares of the task's estimate (AD-037-R6 c).

    Earned is the planned share of the completed Parts (which Parts are complete at a reading is the caller's:
    `complete_by`, AD-037-R36); actual is tokens used over the estimate. CPI above 1 is
    under budget. `None` when the estimate is zero or unknown, or no token has been counted: no ratio is invented."""
    shares = {p["name"]: p["share"] for p in parts}
    unknown = [c for c in completed if c not in shares]
    earned = round(sum(shares[c] for c in set(completed) if c in shares), 6)
    actual = (tokens / estimate) if (tokens and estimate) else None
    return {"earned": earned, "actual": None if actual is None else round(actual, 6),
            "cpi": None if not actual else round(earned / actual, 4), "unknown_parts": unknown}


# ------------------------------------------------------------------------------------------- running a check

#: A usage error is the command not running, not the command reporting a defect: POSIX utilities, argparse and
#: click exit 2 with a `usage:` line; pytest exits 4 with `ERROR: usage:`. 126 and 127 are the shell's "not
#: executable" and "not found". Such a check has produced no reading (an inspection-equipment failure, in MSA's
#: terms), so it is recorded `unrunnable` and opens a huddle; it never counts as a pass.
_USAGE_LINE_RE = re.compile(r"^(?:error:\s*)?usage:", re.IGNORECASE | re.MULTILINE)
UNRUNNABLE_EXITS = (126, 127)
_TAIL_CHARS = 1500


#: Commands a check names that run as `<this python> -m <module>` (AD-037 ADDENDUM 02). `pytest`, so a check runs
#: against the interpreter the dispatcher runs in, not whichever `pytest` is first on launchd's PATH; `seldon`, so a
#: check runs the code of the tree it runs in: the console script imports the primary checkout's code (seldon is
#: installed editable from it), and a branch that changed the code its check depends on could never pass its own
#: gate (PA-002's Part B, 2026-10-19). STATION-001 (AD-037-R15): `<this python>` is the project's declared
#: interpreter when it declares one.
MODULE_COMMANDS = ("pytest", "seldon")
#: First words that ARE the interpreter, replaced by a declared one (AD-037-R15). Undeclared, they are left to PATH,
#: as AD-037 ADDENDUM 02 left them.
PYTHON_COMMANDS = ("python", "python3")


def check_argv(command: str, interpreter: str | None = None) -> list:
    """The command as argv, with a `MODULE_COMMANDS` first word run as `<interpreter> -m <it>` (the dispatcher's own
    `sys.executable` when undeclared), and, when an interpreter is declared, a `PYTHON_COMMANDS` first word replaced
    by it."""
    argv = shlex.split(command)
    if argv and argv[0] in MODULE_COMMANDS:
        argv = [interpreter or sys.executable, "-m", argv[0], *argv[1:]]
    elif argv and interpreter and argv[0] in PYTHON_COMMANDS:
        argv = [interpreter, *argv[1:]]
    return argv


def tree_path(cwd: Path, env: dict) -> str:
    """`PYTHONPATH` for a check run in `cwd`: the tree first, then whatever the environment already carried. A child
    the check starts (a git hook, a test's subprocess) inherits it, so it imports the tree's code too; `python -m`
    alone puts the tree on the check's own path and on no child's (AD-037 ADDENDUM 02)."""
    rest = [x for x in (env.get("PYTHONPATH") or "").split(os.pathsep) if x and x != str(cwd)]
    return os.pathsep.join([str(cwd), *rest])


def output_fingerprint(exit_code, stdout: str, stderr: str, volatile: list | tuple = ()) -> str:
    """sha256 over a check's exit code, stdout and stderr, each with the `volatile` patterns replaced by `<v>`
    (LOOP-001 Part A). Two runs with the same fingerprint told the session nothing new."""
    def mask(text: str) -> str:
        for pat in volatile:
            text = re.sub(pat, "<v>", text)
        return text
    body = json.dumps([exit_code, mask(stdout or ""), mask(stderr or "")], ensure_ascii=False)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


#: SEL-043 (AD-037-R21): the host's power log, read for the seconds a gate slept. macOS's `pmset -g log` lists every
#: Sleep, DarkWake and Wake with its local time and offset; no other platform's is read (asleep is then unknown).
POWER_LOG_ARGV = ("pmset", "-g", "log")
#: Seconds `pmset -g log` is given (it printed about 33,000 lines in under two seconds on this host, 2026-11-24).
POWER_LOG_TIMEOUT_S = 30
#: The power log is read only when wall seconds exceed monotonic seconds by more than this: `time.monotonic()` stops
#: while macOS sleeps, so a smaller gap is clock jitter, not sleep, and costs no read.
ASLEEP_PROBE_MIN_S = 2.0
_POWER_STAMP_RE = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} [+-]\d{4}) ")
_POWER_LINE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} [+-]\d{4}) (Sleep|Wake|DarkWake)\s+\t")


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def power_log_text() -> str | None:
    """The host's power log (`POWER_LOG_ARGV`), or None when this host has none or it cannot be read."""
    if sys.platform != "darwin" or shutil.which(POWER_LOG_ARGV[0]) is None:
        return None
    try:
        r = subprocess.run(list(POWER_LOG_ARGV), capture_output=True, text=True, timeout=POWER_LOG_TIMEOUT_S)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def asleep_seconds(start: str, end: str, log_text: str | None) -> float | None:
    """Seconds between `start` and `end` (ISO times) the host spent asleep, by its power log: each `Sleep` line until
    the next `Wake` or `DarkWake` (monotonic time runs again in a dark wake), clipped to the window. None when there is
    no power log or it does not reach back to `start` (macOS rotates it: on this host it began 2026-11-17 when read on
    2026-11-24), never a guessed zero."""
    if log_text is None:
        return None
    a, b = _parse_ts(start), _parse_ts(end)
    if a is None or b is None:
        return None     # SEL-072 (F-21): no window to clip to
    first = None
    marks = []
    for line in log_text.splitlines():
        stamp = _POWER_STAMP_RE.match(line)
        if stamp and first is None:
            first = datetime.strptime(stamp.group(1), "%Y-%m-%d %H:%M:%S %z")
        m = _POWER_LINE_RE.match(line)
        if m:
            marks.append((datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S %z"), m.group(2)))
    if first is None or first > a:
        return None
    marks.sort(key=lambda x: x[0])
    total, asleep_from = 0.0, None
    for at, kind in marks:
        if kind == "Sleep":
            asleep_from = asleep_from or at
        elif asleep_from is not None:
            lo, hi = max(a, asleep_from), min(b, at)
            total += max(0.0, (hi - lo).total_seconds())
            asleep_from = None
    if asleep_from is not None:
        total += max(0.0, (b - max(a, asleep_from)).total_seconds())
    return round(total, 1)


def wall_fields(started_at: str, ended_at: str, monotonic_s: float) -> dict:
    """What a gate record carries beside its monotonic `seconds` (AD-037-R21): wall-clock start and end, wall seconds,
    and `asleep_s` from the power log, read only when the two clocks disagree by more than `ASLEEP_PROBE_MIN_S`."""
    start, end = _parse_ts(started_at), _parse_ts(ended_at)
    if start is None or end is None:
        # SEL-072 (F-21): no wall reading, so neither seconds nor sleep is claimed.
        return {"started_at": started_at, "ended_at": ended_at, "wall_seconds": None, "asleep_s": None}
    wall = round((end - start).total_seconds(), 3)
    asleep = 0.0 if wall - monotonic_s <= ASLEEP_PROBE_MIN_S else \
        asleep_seconds(started_at, ended_at, power_log_text())
    return {"started_at": started_at, "ended_at": ended_at, "wall_seconds": wall, "asleep_s": asleep}


def _streamed(argv: list, cwd: Path, env: dict, timeout_s: float, log: Path, header: str, command: str):
    """Run `argv`, appending each line it prints to `log` as it is printed (AD-037-R20), stderr merged into stdout.
    Returns `(returncode or None when it timed out, text)`. The log gets a `=== <time> | <header> | <command>` line
    first and an `EXIT=` line last, as the gate runner's log does (`gate_plan.run`)."""
    import threading
    log = Path(log)
    log.parent.mkdir(parents=True, exist_ok=True)
    chunks: list = []
    with log.open("a", encoding="utf-8") as fh:
        fh.write(f"=== {_iso_now()} | {header} | {command}\n")
        fh.flush()
        proc = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, errors="replace", bufsize=1,
                                start_new_session=True)

        def pump():
            for line in proc.stdout:
                chunks.append(line)
                fh.write(line)
                fh.flush()
        t = threading.Thread(target=pump, daemon=True)
        t.start()
        try:
            code = proc.wait(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            # The whole group: a gate is a shell, a pytest and its workers.
            import signal
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
            code = None
        t.join(timeout=10)
        fh.write(f"\nEXIT={code if code is not None else 'timeout'}\n")
    return code, "".join(chunks)


def run_check(command: str, cwd: Path, timeout_s: float, env: dict | None = None,
              output: str | None = None, volatile: list | tuple | None = None, interpreter: str | None = None,
              stream_to: Path | None = None, stream_header: str = "check", limit: dict | None = None,
              on_look: Callable[[str, dict], None] | None = None, progress: dict | None = None) -> dict:
    """Run one `check:` command in `cwd`, with `cwd` first on `PYTHONPATH` (`tree_path`). `outcome` is `pass`
    (exit 0), `fail`, or `unrunnable` (no reading). The row names the interpreter and the path it ran with, and
    carries `output_sha256` (`output_fingerprint`, masking `volatile`; the configured default when None).

    `interpreter` is the project's declared python (AD-037-R15): the check's `pytest`, `seldon` and `python` run as
    it, its `bin` is first on `PATH` and `VIRTUAL_ENV` is set (`interpreter_env`), and the row records it and the
    `pytest` that `PATH` now resolves. None is today's check: the dispatcher's interpreter, its PATH, today's row.

    SEL-043: `stream_to` appends the output to that log line by line while the command runs (AD-037-R20; stderr is
    then merged into stdout, so the fingerprint is over the merged text), and every row carries its wall-clock
    `started_at`, `ended_at`, `wall_seconds` and `asleep_s` (AD-037-R21) beside the monotonic `seconds`.

    SEL-095 (AD-034 ADDENDUM 23): `limit` is the check's computed limit (`check_limits.limit_for`). With one, the
    check runs under `_run_watched`: `timeout_s` is not read, a look is taken at the point to look and the check is
    stopped at the point to stop (or earlier as a hang), and `on_look(event_type, payload)` receives each
    `limit_look` row and the closing `limit_outcome` row. The row carries `limit` and, for a stop, `limit_reason`.

    SEL-144 (AD-034-R55): `progress`, with a `limit`, says what counts as progress for the hang stop
    (`_run_watched`): `masks`, a line equal to the line before it once these patterns are masked is not progress (a
    timer's heartbeat repeating the same count), and `paths`, files whose change is progress though nothing is
    printed. None is every output line, the Stop gate's rule."""
    if volatile is None:
        volatile = STATIONS_DEFAULTS["no_progress_volatile"]
    from seldon.core import host_load
    started_at = _iso_now()
    # SEL-094: the machine's load around the check (`load1_start`, `load1_end`, `cpu_count`).
    # Not part of the round's fingerprint, which is over `output_sha256` and the exit (LOOP-001).
    load = host_load.start()
    row = _run_check(command, cwd, timeout_s, env, output, volatile, interpreter, stream_to, stream_header,
                     limit, on_look, progress)
    return {**row, **wall_fields(started_at, _iso_now(), row.get("seconds") or 0.0), **host_load.end(load)}


def _run_check(command, cwd, timeout_s, env, output, volatile, interpreter, stream_to, stream_header,
               limit=None, on_look=None, progress=None) -> dict:
    started = time.monotonic()
    run_env = dict(os.environ if env is None else env)
    run_env["PYTHONPATH"] = tree_path(Path(cwd), run_env)
    row = {"command": command, "interpreter": interpreter or sys.executable, "pythonpath": run_env["PYTHONPATH"]}
    if interpreter:
        run_env.update(interpreter_env(interpreter, run_env))
        row["pytest"] = shutil.which("pytest", path=run_env["PATH"])
    try:
        argv = check_argv(command.replace("{output}", output) if output else command, interpreter)
    except ValueError as exc:
        return {**row, "outcome": "unrunnable", "exit": None, "seconds": 0.0, "tail": f"does not parse: {exc}"}
    for var in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        run_env.pop(var, None)
    if output:
        run_env["SELDON_FIRST_ARTICLE_OUTPUT"] = output
    if limit is not None:
        return _limited_row(row, argv, cwd, run_env, limit, on_look, volatile, stream_to, stream_header, command,
                            started, progress)
    try:
        if stream_to is not None:
            code, merged = _streamed(argv, cwd, run_env, timeout_s, stream_to, stream_header, command)
            if code is None:
                # SEL-070 (F-02): `timed_out` says the check gave no reading; a premise reads it as unrunnable.
                return {**row, "outcome": "fail", "exit": None, "seconds": round(time.monotonic() - started, 3),
                        "timed_out": True,
                        "tail": f"timed out after {timeout_s}s; output so far in {stream_to}: "
                                f"{merged[-_TAIL_CHARS // 2:]}"}
            stdout, stderr = merged, ""
        else:
            proc = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=timeout_s, env=run_env)
            code, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
    except FileNotFoundError as exc:
        return {**row, "outcome": "unrunnable", "exit": 127, "seconds": round(time.monotonic() - started, 3),
                "tail": str(exc)}
    except subprocess.TimeoutExpired:
        return {**row, "outcome": "fail", "exit": None, "seconds": round(time.monotonic() - started, 3),
                "timed_out": True, "tail": f"timed out after {timeout_s}s"}
    text = (stdout or "") + (stderr or "")
    if code == 0:
        outcome = "pass"
    elif code in UNRUNNABLE_EXITS or (code in (2, 4) and _USAGE_LINE_RE.search(text)):
        outcome = "unrunnable"
    else:
        outcome = "fail"
    return {**row, "outcome": outcome, "exit": code, "seconds": round(time.monotonic() - started, 3),
            "tail": text[-_TAIL_CHARS:],
            "output_sha256": output_fingerprint(code, stdout, stderr, volatile)}


def _outcome_of(code, text: str) -> str:
    """`pass`, `unrunnable` or `fail` from an exit code and its output, as `_run_check` reads them."""
    if code == 0:
        return "pass"
    if code in UNRUNNABLE_EXITS or (code in (2, 4) and _USAGE_LINE_RE.search(text)):
        return "unrunnable"
    return "fail"


def _run_watched(argv: list, cwd: Path, env: dict, limit: dict, on_look=None, log: Path | None = None,
                 header: str = "check", command: str = "", progress: dict | None = None) -> dict:
    """SEL-095 Part B (factory DN-013 4.3): run `argv` under its computed `limit`, with a look before a stop.

    At the point to look (`limit["look_s"]`) the runner reads the check's signs of life: its process alive, and the
    age of its last output line. Alive and moving: keep waiting, the next look after `backoff` times the previous
    wait (RFC 6298 section 5.5), until the point to stop, where a check still moving is stopped (`limit_stop`). Alive
    and not moving (no output line for `gap_stop_s` or longer): stopped as a hang (`limit_hang`). Dead (it ended
    between the wait and the look): its exit is its reading. Each look is handed to `on_look` as a `limit_look` row,
    and when at least one look was taken the end is handed on as a `limit_outcome` row, which closes the look.

    The whole process group is stopped (a check is a shell, a pytest and its workers). With `log`, every line is
    appended to it as it is printed and stderr is merged into stdout (AD-037-R20), as `_streamed` does.

    SEL-144 (AD-034-R55, the watchdog's "no activity" timeout): the hang stop is not left to the next look. The
    runner also wakes when the time since the last progress reaches `gap_stop_s`, and stops the check then (a look
    row with reason `limit_hang`). What is progress: every output line, unless `progress` narrows it (`masks`: a line
    equal to its predecessor once the patterns are masked is a heartbeat, not progress) or widens it (`paths`: a
    change of any of these files' size or modification time, read at each wake, counts from when it is seen). With
    `gap_stop_s` equal to `stop_s` and no `progress` (the Stop gate) the extra wake is never before the point to
    stop, so nothing changes for it.

    Returns `{code (None when stopped), stdout, stderr, seconds, looks, reason, max_gap_s, max_progress_gap_s,
    started_at}`."""
    import signal
    import threading
    from seldon.core import check_limits as CL
    from seldon.core import host_load
    backoff = limit.get("backoff") or CL.CHECK_LIMIT_DEFAULTS["backoff"]
    fh = None
    if log is not None:
        log = Path(log)
        log.parent.mkdir(parents=True, exist_ok=True)
        fh = log.open("a", encoding="utf-8")
        fh.write(f"=== {_iso_now()} | {header} | {command}\n")
        fh.flush()
    out_chunks: list = []
    err_chunks: list = []
    masks = [re.compile(m) for m in ((progress or {}).get("masks") or [])]
    paths = [Path(x) for x in ((progress or {}).get("paths") or [])]
    state = {"last_at": None, "last_line": "", "max_gap": 0.0, "progress_at": None, "masked": None,
             "max_progress_gap": 0.0}
    lock = threading.Lock()
    started = time.monotonic()
    started_at = _iso_now()
    try:
        proc = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT if fh else subprocess.PIPE, text=True, errors="replace",
                                bufsize=1, start_new_session=True)
    except BaseException:
        if fh:
            fh.close()
        raise

    def progressed(at: float) -> None:
        # Under `lock`. The longest wait for progress is kept: the record DN-013 4.4's gap stop is sized from.
        prev = state["progress_at"] if state["progress_at"] is not None else started
        state["max_progress_gap"] = max(state["max_progress_gap"], at - prev)
        state["progress_at"] = at

    def pump(stream, chunks):
        for line in stream:
            now = time.monotonic()
            with lock:
                prev = state["last_at"] if state["last_at"] is not None else started
                state["max_gap"] = max(state["max_gap"], now - prev)
                state["last_at"], state["last_line"] = now, line.rstrip("\n")[-200:]
                masked = line.strip()
                for m in masks:
                    masked = m.sub("<v>", masked)
                if not masks or masked != state["masked"]:
                    progressed(now)
                state["masked"] = masked
                chunks.append(line)
                if fh:
                    fh.write(line)
                    fh.flush()
    threads = [threading.Thread(target=pump, args=(proc.stdout, out_chunks), daemon=True)]
    if not fh:
        threads.append(threading.Thread(target=pump, args=(proc.stderr, err_chunks), daemon=True))
    for t in threads:
        t.start()

    def stamps() -> tuple:
        out = []
        for f in paths:
            try:
                st = f.stat()
                out.append((st.st_size, st.st_mtime_ns))
            except OSError:
                out.append(None)    # absent is a state too: the file's appearance is a change
        return tuple(out)

    look_s, stop_s, gap_stop_s = float(limit["look_s"]), float(limit["stop_s"]), float(limit["gap_stop_s"])
    wait = look_s
    next_at = started + min(look_s, stop_s)
    looks: list = []
    code, reason = None, None
    seen = stamps()
    while True:
        with lock:
            progress_ref = state["progress_at"] if state["progress_at"] is not None else started
        # The hang stop's own wake (SEL-144), a hair after the gap is due so the age read below has reached it.
        due = min(next_at, progress_ref + gap_stop_s + _HANG_WAKE_SLACK_S)
        try:
            code = proc.wait(timeout=max(0.0, due - time.monotonic()))
            break
        except subprocess.TimeoutExpired:
            pass
        now = time.monotonic()
        if paths:
            now_seen = stamps()
            if now_seen != seen:
                seen = now_seen
                with lock:
                    progressed(now)
        elapsed = now - started
        alive = proc.poll() is None
        with lock:
            last_line, progress_at = state["last_line"], state["progress_at"]
        age = now - (progress_at if progress_at is not None else started)
        if alive and now < next_at and age < gap_stop_s:
            continue    # an early wake for the hang stop, and progress came since: not a look
        if not alive:
            verdict, action = CL.VERDICT_DEAD, CL.ACTION_ENDED
        elif age >= gap_stop_s:
            verdict, action, reason = CL.VERDICT_NOT_MOVING, CL.ACTION_STOPPED, CL.REASON_LIMIT_HANG
        elif elapsed >= stop_s:
            verdict, action, reason = CL.VERDICT_MOVING, CL.ACTION_STOPPED, CL.REASON_LIMIT_STOP
        else:
            verdict, action = CL.VERDICT_MOVING, CL.ACTION_KEPT
        row = {"look": len(looks) + 1, "at": _iso_now(), "repository": limit["category"].split("|", 1)[0],
               "kind": limit.get("kind"), "category": limit["category"], "limit": limit.get("name"),
               "site": WATCH_SITE, "command": command, "elapsed_s": round(elapsed, 3), "look_s": look_s,
               "stop_s": stop_s, "gap_stop_s": gap_stop_s, "n": limit.get("n"), "srtt": limit.get("srtt"),
               "rttvar": limit.get("rttvar"), "basis": limit.get("basis"), "pid": proc.pid, "alive": alive,
               "last_output_age_s": round(age, 3), "last_output_line": last_line, "load1": host_load.load1(),
               "verdict": verdict, "action": action}
        if reason:
            row["reason"] = reason
        looks.append(row)
        if on_look is not None:
            on_look(CL.EVENT_LIMIT_LOOK, row)
        if action == CL.ACTION_ENDED:
            code = proc.wait()
            break
        if action == CL.ACTION_STOPPED:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
            code = None
            break
        wait *= backoff
        next_at = min(now + wait, started + stop_s)
    for t in threads:
        t.join(timeout=10)
    seconds = round(time.monotonic() - started, 3)
    if fh:
        fh.write(f"\nEXIT={code if code is not None else reason}\n")
        fh.close()
    with lock:
        last_at, progress_at = state["last_at"], state["progress_at"]
        end = time.monotonic()
        max_gap = max(state["max_gap"], end - (last_at if last_at is not None else started))
        max_progress_gap = max(state["max_progress_gap"], end - (progress_at if progress_at is not None else started))
    return {"code": code, "stdout": "".join(out_chunks), "stderr": "".join(err_chunks), "seconds": seconds,
            "looks": looks, "reason": reason, "max_gap_s": round(max_gap, 3),
            "max_progress_gap_s": round(max_progress_gap, 3), "started_at": started_at}


#: SEL-144: how long after a hang stop falls due the runner wakes to read it. Only so the age read at the wake has
#: reached the gap (a wake exactly at it can read a hair under it and sleep again); not a tunable of the rule.
_HANG_WAKE_SLACK_S = 0.01
#: Where the look rows say the limit is held (`file:line`, DN-013 4.3).
WATCH_SITE = f"seldon/core/stations.py:{_run_watched.__code__.co_firstlineno}"


def _limited_row(row: dict, argv, cwd, env, limit, on_look, volatile, stream_to, stream_header, command,
                 started, progress=None) -> dict:
    """`_run_check`'s row for a check run under its computed limit (`_run_watched`)."""
    from seldon.core import check_limits as CL
    try:
        w = _run_watched(argv, cwd, env, limit, on_look, stream_to, stream_header, command, progress)
    except FileNotFoundError as exc:
        return {**row, "outcome": "unrunnable", "exit": 127, "seconds": round(time.monotonic() - started, 3),
                "tail": str(exc), "limit": limit}
    stdout, stderr, code = w["stdout"], w["stderr"], w["code"]
    text = stdout + stderr
    out = {**row, "limit": limit, "seconds": w["seconds"]}
    if code is None:
        # A stop by the computed limit: a failure (`check_failed` where the record names one), never a sample
        # (Karn), with the reason saying whether it was slow or hung.
        what = "made no progress" if w["reason"] == CL.REASON_LIMIT_HANG else "was still running"
        out.update(outcome="fail", exit=None, timed_out=True, limit_reason=w["reason"],
                   # LOOP-001: the round fingerprint reads this; a stop's tail carries its seconds and output so far,
                   # which differ each round, so the fingerprint is over what the stop says (its reason and
                   # category), as the hand limit's constant "timed out after N s" tail was.
                   output_sha256=output_fingerprint(None, f"{w['reason']} {limit['category']}", "", volatile),
                   tail=(f"stopped by the computed check limit ({w['reason']}): it {what} at {w['seconds']}s "
                         f"(look {limit['look_s']}s, stop {limit['stop_s']}s, gap stop {limit['gap_stop_s']}s, "
                         f"n={limit['n']}, basis {limit['basis']}, category {limit['category']!r})"
                         + (f"; output so far in {stream_to}" if stream_to else "") + ": "
                         + text[-_TAIL_CHARS // 2:]))
    else:
        out.update(outcome=_outcome_of(code, text), exit=code, tail=text[-_TAIL_CHARS:],
                   output_sha256=output_fingerprint(code, stdout, stderr, volatile))
    if w["looks"]:
        out["looks"] = len(w["looks"])
        if on_look is not None:
            closed = (CL.OUTCOME_STOPPED if code is None else
                      CL.OUTCOME_PASSED if code == 0 else CL.OUTCOME_FAILED)
            on_look(CL.EVENT_LIMIT_OUTCOME, {
                "category": limit["category"], "kind": limit.get("kind"), "limit": limit.get("name"),
                "site": WATCH_SITE, "command": command, "outcome": closed, "reason": w["reason"], "exit": code,
                "seconds": w["seconds"], "looks": len(w["looks"]), "max_gap_s": w["max_gap_s"],
                "max_progress_gap_s": w["max_progress_gap_s"],
                "look_s": limit["look_s"], "stop_s": limit["stop_s"], "n": limit.get("n"),
                "started_at": w["started_at"], "ended_at": _iso_now()})
    return out


#: A huddle's reason when a check names a file its tree lacks and the session's branch holds (AD-038-R4): the station
#: ran in the wrong tree, which is the dispatcher's defect, and `seldon.core.redrive` answers it without a person.
REASON_WRONG_TREE = "check_unrunnable_wrong_tree"
#: The same, when no branch holds the file either: the check names something that does not exist anywhere.
REASON_MISSING_FILE = "check_unrunnable_missing_file"
#: Commands whose purpose is to test for a file: a missing file is their reading, not an unrunnable check.
_EXISTENCE_TESTS = ("test", "[")
#: A token is a path when it has a directory part or one of these suffixes (after any pytest `::node` id).
_PATH_SUFFIXES = (".py", ".md", ".yaml", ".yml", ".json", ".jsonl", ".txt", ".toml", ".sh", ".csv")


#: `test`'s primaries that read whether a file is there or what it is like (POSIX `test`, OPERANDS).
_FILE_PRIMARIES = frozenset("-" + c for c in "bcdefghLprSsuwx")
#: Commands whose first operand is a pattern unless `-e` or `-f` gives one (POSIX `grep`, SYNOPSIS).
_PATTERN_COMMANDS = ("grep", "egrep", "fgrep")
#: SEL-278: what `_scan_shell` may find in a script that is still read as simple commands. Any other kind (an
#: expansion, a glob, a tilde, a comment) means the script's words are not yet the words its commands get.
_SCRIPT_KINDS_READ = frozenset({"operator", "assignment", "bang"})
#: First words that end the reading: the reserved words of POSIX 2.4 but `!` (a compound command), and commands that
#: move the directory names are read from or run another command in their own way.
_SCRIPT_WORDS_NOT_READ = frozenset({
    "{", "}", "case", "do", "done", "elif", "else", "esac", "fi", "for", "if", "in", "then", "until", "while",
    "[[", "function", "select", "time", "cd", "pushd", "popd", "command", "eval", "exec"})
#: Redirections whose word is a file the script writes, and the one whose word is a file it reads (POSIX 2.7).
_REDIRECT_OUT = (">", ">>", ">|", ">&", "&>", "&>>")
_REDIRECT_IN = "<"
_ASSIGNMENT_WORD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")


def _program(word: str) -> str:
    return word.rsplit("/", 1)[-1]


def _shell_script_index(argv: list) -> int | None:
    """Where the script of a shell's `-c` is in `argv`, else None. The shell may follow other words (`env X=1 sh -c`).
    POSIX `sh`: `-c` takes no argument of its own; the script is the first operand after every option."""
    for i, word in enumerate(argv):
        if _program(word) not in _SHELL_PROGRAMS:
            continue
        j, is_script = i + 1, False
        while j < len(argv) and argv[j][:1] in ("-", "+") and len(argv[j]) > 1:
            option = argv[j]
            j += 1
            if option == "--":
                break
            if option.startswith("--"):
                continue
            is_script = is_script or (option[0] == "-" and "c" in option)
            if option.endswith("o"):
                j += 1              # `-o pipefail`: the option's name
        if is_script and j < len(argv):
            return j
    return None


def _script_commands(script: str) -> dict | None:
    """A shell script as `{commands: [argv], reads: [path], writes: [path]}`, or None when it cannot be split with
    confidence (SEL-278): an expansion, a glob, a comment, a here-document, a compound command, a change of directory
    or more than one line. `reads` and `writes` are the files its redirections name."""
    if "\n" in script:
        return None
    try:
        shlex.split(script)
    except ValueError:
        return None                 # an unterminated quote
    found, pieces = _scan_shell(script)
    if any(f["kind"] not in _SCRIPT_KINDS_READ for f in found):
        return None
    out: dict = {"commands": [], "reads": [], "writes": []}
    words: list = []
    target = None                   # the list the next word goes to: a redirection's file
    for kind, text in [*pieces, ("op", ";")]:
        if kind == "word":
            (words if target is None else target).append(text)
            target = None
        elif text in _REDIRECT_OUT:
            target = out["writes"]
        elif text == _REDIRECT_IN:
            target = out["reads"]
        elif "<" in text or ">" in text:
            return None             # a here-document, a process substitution, a form not read here
        else:
            target = None
            while words and (words[0] == "!" or _ASSIGNMENT_WORD_RE.match(words[0])):
                words.pop(0)
            if words:
                if words[0] in _SCRIPT_WORDS_NOT_READ:
                    return None
                out["commands"].append(words)
            words = []
    return out


def _file_words(argv: list) -> list:
    """The words of one simple command that read as file paths, in order, a pytest node id's `::...` removed. Not a
    path: an option, a URL, a `NAME=value`, a word with whitespace (a program or a pattern, as SEL-108 reads it), or
    `grep`'s pattern."""
    operands = list(argv[1:])
    if argv and _program(argv[0]) in _PATTERN_COMMANDS:
        given = False
        for i, word in enumerate(operands[:-1]):
            if re.fullmatch(r"-[A-Za-z]*[ef]", word):
                given = True
                if word.endswith("e"):
                    operands[i + 1] = "-"
        if not given:
            # A bare number is an option's (`-A 3`), not the pattern.
            first = next((i for i, w in enumerate(operands) if not w.startswith("-") and not w.isdigit()), None)
            if first is not None:
                operands[first] = "-"
    out = []
    for word in operands:
        if (word.startswith("-") or "://" in word or "{" in word or re.search(r"\s", word)
                or _ASSIGNMENT_WORD_RE.match(word)):
            continue
        path = word.split("::", 1)[0]
        if "/" in path or path.endswith(_PATH_SUFFIXES):
            out.append(path)
    return out


def _files_of(argv: list) -> tuple:
    """`(named, tested)` for a command: the files it names, and the files an existence test in it asks about. A
    shell's `-c` script is read as a script (SEL-278): the plain rule on each of its simple commands. One that cannot
    be split with confidence names nothing, so the check's own exit decides: a wrong `fail` is seen at once by the
    session that can correct it, and a wrong `unrunnable` merges."""
    if not argv:
        return [], []
    if _program(argv[0]) in _EXISTENCE_TESTS:
        return [], [w for op, w in zip(argv[1:], argv[2:]) if op in _FILE_PRIMARIES]
    at = _shell_script_index(argv)
    if at is None:
        return _file_words(argv), []
    script = _script_commands(argv[at])
    if script is None:
        return [], []
    named, tested = _file_words(argv[:at]), []
    for words in script["commands"]:
        n, t = _files_of(words)
        named += n
        tested += t
    named += [p for p in script["reads"] if "/" in p or p.endswith(_PATH_SUFFIXES)]
    return [p for p in dict.fromkeys(named) if p not in script["writes"]], tested


def named_paths(command: str) -> list:
    """The file paths a check command names, in order (`_files_of`). Empty for an existence test, and for a `sh -c`
    script that cannot be split with confidence."""
    try:
        return _files_of(shlex.split(command))[0]
    except ValueError:
        return []


def missing_file_reading(command: str, cwd: Path, branch: str | None) -> dict | None:
    """AD-038-R4: when a check names a file absent from the tree it ran in, the check could not be run as written.

    Returns None when every named file is present; otherwise `{missing, reason, branch}`, with `reason`
    `REASON_WRONG_TREE` when the session's `branch` holds every missing file (`git cat-file -e <branch>:<path>`),
    else `REASON_MISSING_FILE`. None too when an existence test in a `sh -c` script asks about an absent file: the
    absence is that test's reading, and it may be what decided the exit (SEL-278).
    """
    try:
        named, tested = _files_of(shlex.split(command))
    except ValueError:
        return None
    missing = [p for p in named if not (Path(cwd) / p).exists()]
    if not missing or any(not (Path(cwd) / p).exists() for p in tested):
        return None
    on_branch = bool(branch) and all(
        subprocess.run(["git", "-C", str(cwd), "cat-file", "-e", f"{branch}:{p}"], capture_output=True).returncode == 0
        for p in missing)
    return {"missing": missing, "reason": REASON_WRONG_TREE if on_branch else REASON_MISSING_FILE, "branch": branch}


def read_missing_files(row: dict, command: str, cwd: Path, branch: str | None) -> dict:
    """AD-038-R4 on a check's row: one that did not pass and names a file its tree lacks is `unrunnable` (a huddle),
    never `fail` (a stop). A check its limit stopped keeps the limit's failure, whatever files it names (SEL-278):
    it ran, and was stopped."""
    if row.get("outcome") == "pass" or row.get("timed_out"):
        return row
    miss = missing_file_reading(command, Path(cwd), branch)
    if miss is None:
        return row
    return {**row, "outcome": "unrunnable", "reason": miss["reason"], "missing": miss["missing"], "cwd": str(cwd)}


def run_station_check(command: str, cwd: Path, timeout_s: float, branch: str | None = None,
                      run: Callable[..., dict] = run_check, **run_kw) -> dict:
    """`run_check`, then AD-038-R4 (`read_missing_files`). A genuinely failing check, whose files are all present,
    still fails. `run_kw` (the Stop gate's `volatile`) is passed to `run` only when given."""
    return read_missing_files(run(command, cwd, timeout_s, **run_kw), command, cwd, branch)


# ------------------------------------------------------------------------------------------- the event store

def _ts(event: dict) -> str:
    return event.get("timestamp") or ""


def last_launch(events: list, task_id: str) -> dict | None:
    """The task's most recent `dispatch_launched` event."""
    hits = [e for e in events if e.get("event_type") == "dispatch_launched"
            and (e.get("payload") or {}).get("task_id") == task_id]
    return hits[-1] if hits else None


def launch_for_session(events: list, session_id: str | None) -> dict | None:
    """The `dispatch_launched` event whose `child_session_id` is this session's (`SELDON_SESSION_ID`)."""
    if not session_id:
        return None
    hits = [e for e in events if e.get("event_type") == "dispatch_launched"
            and (e.get("payload") or {}).get("child_session_id") == session_id]
    return hits[-1] if hits else None


def task_records(events: list, task_id: str, since: str = "") -> list:
    """This task's station records written at or after `since` (the launch's timestamp)."""
    return [e for e in events if (e.get("payload") or {}).get("task_id") == task_id and _ts(e) >= since]


#: SEL-111 (AD-034-R41 as amended by AD-034 ADDENDUM 25): the finish outcomes that say a launch's branch landed on main.
#: `merged` is the ordinary one; `return_unfiled` and `parts_not_in_merge` are merges whose completion waits.
#: SEL-135 (REVIEW-012 F-01): this is the one definition of "this finish landed on main". The sweeps
#: (`dispatch_worktree.sweep`, `sweep_stale_kept`), the hold (`optimistic.LANDED_OUTCOMES`) and the write-set reading
#: (`edge_writes.measured_writes`) import it; `completion_gate.MERGED_FINISH_OUTCOMES` is a named subset of it (what
#: lands is not what completes, AD-034 ADDENDUM 25). Before, four copies were kept in step by hand and SEL-111's
#: `parts_not_in_merge` reached only this one, so no sweep ever removed such a tree.
LANDED_OUTCOMES = ("merged", "return_unfiled", "parts_not_in_merge")


def finish_landed(payload: dict | None) -> bool:
    """Whether a `dispatch_finished` payload says its launch's branch landed on main (:data:`LANDED_OUTCOMES`)."""
    return (payload or {}).get("outcome") in LANDED_OUTCOMES


def parts_in_merge(events: list, task_id: str, child_session_id: str | None, parts: list,
                   contained: Callable[[str], bool], branch: str | None = None) -> dict:
    """SEL-111 Part A: which of the task's declared Parts the merge that just landed carries.

    The merging launch is the `dispatch_launched` whose `child_session_id` is the finish's: for a finish the pass made
    for a dead supervisor (`finished_by: pass`, AD-037-R30, SEL-111 ADDENDUM 01) that is the dead launch, never the
    pass, which launched nothing. When `branch` is given and that launch's `dispatch_worktree_named` names another
    branch, the launch is not the one that merged and is not identified. A `part_complete` counts when it was
    recorded in the merging launch's window (from its `dispatch_launched` up to the task's next one), or in an earlier
    launch whose branch landed: its finish outcome is one of :data:`LANDED_OUTCOMES`, or `contained(branch)` says main
    contains the branch the record names. A Part recorded only by a launch whose branch was kept (HB-246 round one)
    does not count. An unidentified merging launch has no Parts of its own, so the reading fails closed.

    Prior art: two-phase commit (Gray and Reuter, *Transaction Processing*, 1993, ch. 7): a participant's vote, here
    `part_complete` on a branch, is not the commit; the merge is.

    Returns `{declared, in_launch, earlier, missing, launch_child_session_id}`, Part names in header order."""
    names = [p["name"] for p in parts]
    mine = [e for e in events if (e.get("payload") or {}).get("task_id") == task_id]
    launches = sorted((e for e in mine if e.get("event_type") == "dispatch_launched"), key=_ts)
    named = {}
    for e in mine:
        p = e.get("payload") or {}
        if e.get("event_type") == "dispatch_worktree_named" and p.get("branch") and not p.get("error"):
            named[p.get("child_session_id")] = p["branch"]
    merging = next((e for e in launches if child_session_id
                    and (e.get("payload") or {}).get("child_session_id") == child_session_id), None)
    if merging is not None and branch and named.get(child_session_id) not in (None, branch):
        merging = None
    start = _ts(merging) if merging is not None else None
    end = next((_ts(e) for e in launches if start is not None and _ts(e) > start), None)

    def launch_of(ts: str):
        before = [e for e in launches if _ts(e) <= ts]
        return before[-1] if before else None

    landed_children = {(e.get("payload") or {}).get("child_session_id") for e in mine
                       if e.get("event_type") == "dispatch_finished"
                       and (e.get("payload") or {}).get("outcome") in LANDED_OUTCOMES}
    in_launch, earlier = set(), set()
    for e in mine:
        if e.get("event_type") != EVENT_PART_COMPLETE:
            continue
        p, ts = e.get("payload") or {}, _ts(e)
        if start is not None and ts >= start and (end is None or ts < end):
            in_launch.add(p.get("part"))
            continue
        if start is not None and ts >= start:
            continue                       # a later launch's record is not in this merge
        owner = launch_of(ts)
        child = (owner.get("payload") or {}).get("child_session_id") if owner is not None else None
        rec_branch = p.get("branch") or named.get(child)
        if (child is not None and child in landed_children) or (rec_branch and contained(rec_branch)):
            earlier.add(p.get("part"))
    return {"declared": names, "in_launch": [n for n in names if n in in_launch],
            "earlier": [n for n in names if n in earlier and n not in in_launch],
            "missing": [n for n in names if n not in in_launch and n not in earlier],
            "launch_child_session_id": child_session_id if merging is not None else None}


def parts_left(events: list, task_id: str, child_session_id: str | None) -> dict:
    """SEL-386 (AD-037-R39): the Parts this launch's session said it left undone on purpose, `{part: {reason,
    carried_by}}`, the newest `part_left` record of each. Read in the launch's own window, as `parts_in_merge` reads
    `part_complete`: what an earlier launch left says nothing of what a redrive did. It never makes a Part complete."""
    out: dict = {}
    within = False
    for e in sorted((e for e in events if (e.get("payload") or {}).get("task_id") == task_id), key=_ts):
        p = e["payload"]
        if e.get("event_type") == "dispatch_launched":
            within = bool(child_session_id) and p.get("child_session_id") == child_session_id
        elif within and e.get("event_type") == EVENT_PART_LEFT:
            out[p.get("part")] = {"reason": p.get("reason"), "carried_by": p.get("carried_by")}
    return out


def log_growth_s(log: Path | None, now: datetime) -> float | None:
    """Seconds since the session's log last grew (its mtime), or None with no log to read."""
    if log is None or not Path(log).is_file():
        return None
    return (now - datetime.fromtimestamp(Path(log).stat().st_mtime, timezone.utc)).total_seconds()


def pending_hard_stop(records: list) -> dict | None:
    """The first hard `session_stop` in `records` not yet answered by `andon_halted` or `andon_reaped`: what the
    PreToolUse gate delivers at the session's next tool call (DISP-001R Part B step 2)."""
    return pending_stop([e for e in records if e.get("event_type") != EVENT_SESSION_STOP
                         or (e.get("payload") or {}).get("kind") == "hard"])


def pending_stop(records: list) -> dict | None:
    """The first `session_stop` not yet answered by `andon_halted` or `andon_reaped`."""
    answered = {(e.get("payload") or {}).get("stop_event_id") for e in records
                if e.get("event_type") in (EVENT_ANDON_HALTED, EVENT_ANDON_REAPED)}
    for e in records:
        if e.get("event_type") == EVENT_SESSION_STOP and e.get("event_id") not in answered:
            return e
    return None


# ------------------------------------------------------------------ a terminal task stops its session (SEL-034 A)

#: SEL-034 Part A (AD-037-R16): the ResearchTask states in which a running session's work is no longer wanted. A task
#: moved to one of them by another hand while its session runs has its session refused at the next tool boundary.
#: hazbrief HB-140 was withdrawn five minutes after launch and its session ran on for ninety (SEL-030).
TERMINAL_TASK_STATES = ("withdrawn", "superseded", "rejected", "verified")
#: The reason a terminal task's hard stop and its `andon_halted` carry.
STOP_REASON_TASK_TERMINAL = "task_terminal"
EVENT_STATE_CHANGED = "artifact_state_changed"


def _state_change(event: dict) -> tuple:
    """`(artifact_id, from_state, to_state)` of an `artifact_state_changed` line, current or legacy (flat) shape."""
    p = event.get("payload") or {}
    return (p.get("artifact_id") or event.get("artifact_id"), p.get("from_state") or event.get("from_state"),
            p.get("to_state") or event.get("to_state"))


def terminal_transition(events: list, task_id: str, own_session: str | None) -> dict | None:
    """The task's newest state change when it moved the task into `TERMINAL_TASK_STATES` by another hand, else None.

    Another hand is any writer but the session itself: the session's own events carry its `SELDON_SESSION_ID` as
    their `session_id` (`seldon.config.get_current_session`), so a session that withdraws its own task (its premise
    turned out false) is not halted by its own act. The event log is read, not the graph: the graph is its projection
    (AD-038-R1), and every terminal transition (CLI, MCP, the dispatcher) appends its line before it projects."""
    last = None
    for e in events:
        if e.get("event_type") == EVENT_STATE_CHANGED and _state_change(e)[0] == task_id:
            last = e
    if last is None:
        return None
    _, before, state = _state_change(last)
    if state not in TERMINAL_TASK_STATES or (own_session and last.get("session_id") == own_session):
        return None
    return {"state": state, "from_state": before, "actor": last.get("actor"), "event_id": last.get("event_id"),
            "session_id": last.get("session_id"), "at": _ts(last)}


def terminal_stop_due(events: list, task_id: str) -> dict | None:
    """The hard `session_stop` payload to write for a running session whose task went terminal, or None.

    Due when the task's newest launch has no `dispatch_finished` after it (the session is still the dispatcher's),
    the task is terminal by a hand other than that session's, and no `task_terminal` stop was written since the
    launch. `seldon task withdraw|supersede` (via `artifacts.transition_task`) write it at once, the signal; the
    holder's inspection writes it when a transition came another way. Its reap is the backstop to the tool gate."""
    launch = last_launch(events, task_id)
    if launch is None:
        return None
    since, lp = _ts(launch), launch.get("payload") or {}
    for e in events:
        p = e.get("payload") or {}
        if p.get("task_id") != task_id or _ts(e) < since:
            continue
        if e.get("event_type") == "dispatch_finished":
            return None
        if e.get("event_type") == EVENT_SESSION_STOP and p.get("reason") == STOP_REASON_TASK_TERMINAL:
            return None
    term = terminal_transition(events, task_id, lp.get("child_session_id"))
    if term is None:
        return None
    return {"task_id": task_id, "station": "dispatcher", "kind": "hard", "reason": STOP_REASON_TASK_TERMINAL,
            "by": term["actor"] or "unknown", "reading": term}


def signal_terminal(project_dir: Path, task_id: str, actor: str) -> dict | None:
    """Write the `task_terminal` hard stop now, when one is due (`terminal_stop_due`). Returns the event or None.

    Called after a ResearchTask moves into a terminal state from `in_progress`. Never raises on its bookkeeping: the
    transition already landed, and the holder's inspection writes the same stop if this could not."""
    from seldon.core.events import append_event, make_event, read_events
    try:
        payload = terminal_stop_due(read_events(project_dir), task_id)
        if payload is None:
            return None
        ev = make_event(event_type=EVENT_SESSION_STOP, actor=actor, authority="accepted", payload=payload)
        append_event(project_dir, ev)
        return ev
    except (OSError, ValueError) as exc:
        import logging
        logging.getLogger(__name__).warning("task_terminal stop for %s not written: %s; the holder's inspection "
                                            "writes it", task_id[:8], exc)
        return None


def open_huddles(events: list) -> list:
    """Huddles with no `huddle_closed` and a reading, cause or gate still missing (FC-29: a huddle names all
    three). Each row is the huddle's payload plus its timestamp."""
    closed = {(e.get("payload") or {}).get("huddle_id") for e in events if e.get("event_type") == EVENT_HUDDLE_CLOSED}
    out = []
    for e in events:
        if e.get("event_type") != EVENT_HUDDLE:
            continue
        p = e.get("payload") or {}
        if p.get("huddle_id") in closed or (p.get("reading") and p.get("cause") and p.get("gate")):
            continue
        out.append({**p, "opened_at": _ts(e)})
    return out


def huddle_payload(task_id: str | None, reading: str, opened_by: str, cause: str | None = None,
                   gate: str | None = None, **extra) -> dict:
    return {"task_id": task_id, "huddle_id": str(uuid.uuid4()), "opened_by": opened_by, "reading": reading,
            "cause": cause, "gate": gate, **extra}


# ------------------------------------------------------------------------------------------- the inspection pass

Emit = Callable[[str, dict], dict | None]


def judgment_plan(judgments: list, reserve_left_share: float, base_rate: float, judge: Callable[[], str]) -> dict:
    """R7's sampler: which `judgment:` outputs a reading judge would read at this boundary, and whether it may.

    The rate is `base_rate` scaled by the share of the inspection reserve still unspent, so it falls first when the
    reserve runs low; `check:` commands are never in its scope. `judge()` resolves the calibrated checker
    (`seldon.models.resolve_judge`); until QC-003 supplies a passing report it refuses, and the plan is recorded as
    deferred with zero calls."""
    rate = round(max(0.0, min(1.0, base_rate * max(0.0, reserve_left_share))), 4)
    k = min(len(judgments), int(round(rate * len(judgments) + 0.4999))) if judgments and rate > 0 else 0
    sampled = judgments[:k]
    try:
        judge_id = judge() if sampled else None
        status = "would_read" if sampled else "none_sampled"
    except Exception as exc:                                        # noqa: BLE001 - recorded, never swallowed
        judge_id, status = None, f"deferred: {type(exc).__name__}: {exc}"
    return {"rate": rate, "items": len(judgments), "sampled": len(sampled), "judge": judge_id, "status": status,
            "model_calls": 0}


def scoped_gate_timeout(gate_timeout_s: float, stop_gate_timeout_s: int) -> int:
    """SEL-041: the scoped gate's timeout inside the Stop hook, within the hook's configured timeout so a slow scoped
    gate is recorded red (`timeout`) rather than killed unrecorded. The one expression `_stop_gate_plan` runs it
    under and `stop_hook_limit`'s sum counts (SEL-095)."""
    return min(gate_timeout_s, max(60, int(stop_gate_timeout_s * 0.8)))


def task_check_stops(project_dir: Path, scfg: dict, text: str, events: list) -> list:
    """SEL-095: `(command, stop_s)` for every `check:` of every Part of the task, each at its computed stop
    (`check_limits.limits_for`): what the Stop hook runs at most, which `check_limits.stop_hook_limit` sums."""
    from seldon.core import check_limits as CL
    cmds = [c for part in task_parts(text)["parts"] for c in part_criteria(text, part["name"])["checks"]]
    limits = CL.limits_for(cmds, project_dir=Path(project_dir), scfg=scfg, events=events) if cmds else {}
    return [(c, limits[c]["stop_s"]) for c in cmds]


def look_rows(emit: Emit | None, **context) -> Callable[[str, dict], None] | None:
    """SEL-095: a check runner's `on_look` that appends each `limit_look` and `limit_outcome` row through `emit`,
    with `context` (task, Part, call site) on each, so a reader can join a look to the record of the check. None
    when nothing is recorded (`emit` None)."""
    if emit is None:
        return None

    def on_look(event_type: str, payload: dict) -> None:
        emit(event_type, {**context, **payload})
    return on_look


def tail_fingerprint(tail: str, volatile: list | tuple, tail_chars: int) -> str:
    """sha256 of a row's `tail` with the `volatile` patterns replaced by `<v>`, then cut to its last `tail_chars`
    characters (SEL-257). The tail is already a window of the output (the scoped gate's last 300 characters); a
    volatile span of a different length moves where that window starts, so the window is cut again after the mask,
    narrower than the first, and the shift falls outside it. A tail shorter than `tail_chars` is hashed whole."""
    text = str(tail or "")
    for pat in volatile:
        text = re.sub(pat, "<v>", text)
    return hashlib.sha256(text[-tail_chars:].encode("utf-8")).hexdigest()


def round_fingerprint(parts: list, volatile: list | tuple | None = None, tail_chars: int | None = None) -> str:
    """sha256 over every check a Stop round ran: part, command, outcome, exit and output (`output_sha256`; for a row
    without one, the scoped gate's row, the gate's own tree, merge and answers rows, a check that never produced
    output or a stubbed runner, its exit and `tail_fingerprint` of its `tail`). Equal fingerprints in consecutive
    refused rounds are LOOP-001's no progress. `volatile` and `tail_chars` are `no_progress_volatile` and
    `no_progress_tail_chars`, the configured defaults when None.

    SEL-257 (filing 9cdae1cd): a passing check's output still counts, masked: what a passing check prints is
    information too (a passing check that starts printing a warning is a change), and a fingerprint over the failing
    checks alone would not answer the filing's second instance, where the failing row was the volatile one."""
    volatile = STATIONS_DEFAULTS["no_progress_volatile"] if volatile is None else volatile
    tail_chars = STATIONS_DEFAULTS["no_progress_tail_chars"] if tail_chars is None else tail_chars
    rows = sorted([part["part"] or "", r.get("command") or "", r.get("outcome"), r.get("exit"),
                   r.get("output_sha256") or tail_fingerprint(r.get("tail"), volatile, tail_chars)]
                  for part in parts for r in part["checks"])
    return hashlib.sha256(json.dumps(rows).encode("utf-8")).hexdigest()


#: `no_progress.by` of a round let go because it changed nothing, though its checks printed something else (SEL-392).
BY_UNCHANGED_TREE = "unchanged_tree"
#: The rounds' rows whose `tail` the gate itself wrote (it names paths, commits or a header): no command's output, so a
#: difference in one is a difference in the work. The scoped gate's row is read by its failed files instead.
_OWN_WORDS = ("sections", "tree", "answers", "merges")


def rows_fingerprint(parts: list, gate: dict | None, volatile: list | tuple, tail_chars: int) -> str:
    """SEL-392 (AD-034-R11 as amended, filing de071b38): sha256 over which rows a Stop round ran and how each ended,
    without what a check printed: part, command, outcome and exit. A random temp root, a shuffled test order or another
    count of passed tests changes `round_fingerprint` on every run and leaves this one as it was.

    Every row is in it, not the failing ones alone, so a Part recorded since the last round is seen as progress though
    the tree does not show it. The scoped gate's row is its failed files: its command holds the plan's own counts, which
    the budget changes from run to run (SEL-387R). A red gate that names no file (a crash, a timeout) is not known to be
    the same failure twice, so its masked tail stands in, as it does in `round_fingerprint`."""
    rows = []
    for part in parts:
        name = part["part"] or ""
        rows.append([name, "", None, None, None])
        for r in part["checks"]:
            if name == "gate":
                files = sorted((gate or {}).get("failed_files") or [])
                said = files if files or r.get("outcome") == "pass" else tail_fingerprint(r.get("tail"), volatile,
                                                                                          tail_chars)
                rows.append([name, "", (gate or {}).get("outcome"), r.get("exit"), said])
            else:
                rows.append([name, r.get("command") or "", r.get("outcome"), r.get("exit"),
                             r.get("tail") if name in _OWN_WORDS else None])
    return hashlib.sha256(json.dumps(sorted(rows, key=json.dumps)).encode("utf-8")).hexdigest()


def changed_nothing(before: dict, now: dict) -> bool:
    """SEL-392: whether the refused round `now` ended as `before` did on a tree the session has not changed since.

    Unchanged is one commit in a tree read as clean both times (`dirt` is an empty list): a commit does not say what an
    uncommitted file holds, so with one the rounds are compared by their output alone. So are a round an earlier release
    recorded, which holds no commit, and a tree that is no repository."""
    return (bool(now.get("commit")) and before.get("commit") == now["commit"]
            and before.get("dirt") == [] and now.get("dirt") == []
            and before.get("rows_fingerprint") == now["rows_fingerprint"])


def answers_section_reading(project_dir: Path, task_text: str, cwd: Path, source_file: str,
                            task_id: str) -> dict:
    """SEL-124 (AD-036 ADDENDUM 25): whether an answering session's RESULT, in its own tree, holds the `## For
    <consumer>` section the merged finish writes its return from.

    Read with the finish's own reader and judgment (`returns.answering_section`: `resolve_all`, `consumer_names`,
    `consumer_section`, `judge_return`), so a session this lets go is one the finish can file. SEL-335 (AD-036
    ADDENDUM 35): that judgment includes the consumer's own registration checks over the return as it would be
    written, so a header the section sets that the consumer refuses is a `fail` naming it. `outcome` is:

    * `skip`: the check does not apply (no `**Answers:**` header, or no RESULT yet, which what requires the RESULT
      judges);
    * `pass` or `fail`, with `consumer`, and on `fail` a `message` naming the section and the protocol line;
    * `unrunnable`, with `error`, when the Answers header does not resolve, or the graph, the consumer's checkout or
      its configuration cannot be read. Like any check that could not run, it never holds the session; the merged
      finish still judges the section.
    """
    from seldon.config import load_project_config
    from seldon.core import returns as RT

    rel = Path(source_file)
    result_path = Path(cwd) / rel.with_name(f"{rel.stem}_RESULT.md")
    try:
        reading = RT.answering_section(Path(project_dir), load_project_config(Path(project_dir)), task_text,
                                       result_path, task_rel=source_file, task_id=task_id)
    except Exception as exc:                                        # noqa: BLE001 - recorded as unrunnable, not lost
        return {"outcome": "unrunnable", "error": f"{type(exc).__name__}: {exc}"[:500]}
    if reading is None:
        return {"outcome": "skip"}
    if reading["refusal"] is None:
        return {"outcome": "pass", "consumer": reading["consumer"]}
    return {"outcome": "fail", "consumer": reading["consumer"],
            "message": f"the RESULT {reading['refusal'].rstrip('.')}. Correct the section before ending; as it stands "
                       f"the merged finish blocks the task `return_unfiled` ({RT.PROTOCOL_LINE})."}


class DirtWatch:
    """SEL-134: the session tree's dirt read around each step the Stop gate takes (the scoped gate, each check), with
    `read` the merge round's own predicate (`dispatch_stations._session_dirt`). `now` is the last reading; a path
    absent from the reading before a step and present after it is that step's (`attributed`). A reading that fails
    (None) keeps the previous one, so a step is never blamed for a path it was not seen to write. With no `read`, or
    no first reading (the tree is not judged), it records nothing."""

    def __init__(self, before: list | None, read: Callable[[], list | None] | None):
        self.now = list(before) if before is not None else None
        self._read = read if before is not None else None
        self._steps: list = []

    def step(self, part: str, command: str) -> None:
        if self._read is None:
            return
        after = self._read()
        if after is None:
            return
        new = sorted(set(after) - set(self.now))
        if new:
            self._steps.append({"part": part, "command": command, "paths": new})
        self.now = sorted(after)

    def attributed(self) -> list:
        """Each step's paths still dirty at the last reading; a step whose paths a later step cleaned is dropped."""
        still = set(self.now or ())
        out = []
        for s in self._steps:
            paths = [p for p in s["paths"] if p in still]
            if paths:
                out.append({**s, "paths": paths})
        return out


#: How many merge commits a refusal names in full; the rest are counted.
MERGE_COMMITS_SHOWN = 5


def merge_commit_refusal(merges: list, main: str) -> str:
    """SEL-143 (AD-037-R31): the one message the Stop gate and `seldon dispatch part-complete` give a session whose
    branch carries a merge commit past its fork from `main` (`worktree.branch_merge_commits`)."""
    shown = ", ".join(f"{m['short']} \"{m['subject']}\"" for m in merges[:MERGE_COMMITS_SHOWN])
    more = f" (+{len(merges) - MERGE_COMMITS_SHOWN} more)" if len(merges) > MERGE_COMMITS_SHOWN else ""
    return (f"this branch carries {len(merges)} merge commit(s) past its fork from {main}: {shown}{more}. The merge "
            f"round rebases with a plain `git rebase`, which drops a merge commit and replays the merged commits one "
            f"by one, so a conflict the merge resolved is met again and the task is blocked rebase_conflict "
            f"(AD-037-R31, SEL-143). Bring the work in as replayed or squashed commits instead: `git reset --hard` to "
            f"the commit before the merge, then `git cherry-pick` the merged branch's commits (or `git merge --squash "
            f"<branch>` and commit), resolving any conflict once in those commits")


def unrecorded_parts_message(missing: list) -> str:
    """SEL-298 (AD-037-R38): what the Stop gate says once to a session ending with a RESULT and unrecorded Parts."""
    commands = ", ".join(f"`seldon dispatch part-complete --part {name}`" for name in missing)
    return (f"SEL-298 stop gate: this session has a RESULT, and Part(s) {', '.join(missing)} of the task's **Parts:** "
            f"header have no `part_complete` record. Every declared Part is owed one, also when there is only one; "
            f"without it the task is blocked `parts_not_in_merge` after the merge (SEL-111). For each Part that is "
            f"finished, run its command from here: {commands}. If a Part is not finished, or this session was to stop "
            f"before it, do not record it as complete: say why in the RESULT and commit that. When a redrive of this "
            f"task would meet the same stop, also record the Part as left: `seldon dispatch part-left --part <name> "
            f"--reason \"<why>\"`, with `--carried-by <task>` when a registered task of this repository does the rest. "
            f"When it waits only for an answer, record nothing. Then end again. This is asked once; the next Stop does "
            f"not ask again.")


def stop_gate(project_dir: Path, launch: dict, events: list, scfg: dict, cwd: Path, branch: str | None, *,
              run: Callable[..., dict] = run_check, stop_hook_active: bool = False,
              floor: dict | None = None, gate: dict | None = None, dirt: list | None = None,
              read_dirt: Callable[[], list | None] | None = None, emit: Emit | None = None,
              merges: list | None = None, main: str | None = None, unrecorded: list | None = None,
              unsaid: list | None = None) -> dict:
    """FRICTION-002 Part C: the Stop hook's decision for a dispatched session that is trying to end.

    Runs the `check:` criteria of every Part the session has declared complete (`part_complete` since its launch)
    in the session's own tree (`cwd`, its worktree), and decides:

    * every check of every recorded Part passes, and no owed Part is left to ask for: the session may end
      (`verdict: pass`). The negative control (AD-038-R6): a correct session ends on its first Stop.
    * a check fails: the end is refused (`verdict: block`) with the failing commands in `reason`, which the CLI hands
      back to the model as the next instruction.

    SEL-170 (SEL-158 ADDENDUM 02 item 1): the gate fails no session for spend and has no token ceiling. Until SEL-158
    a failing session at 1.2 times its estimate could end with a `spend_ceiling` hard stop, and SEL-158 moved that to
    the band; both are gone. The estimate times `spend_ceiling_factor` is still recorded as `look_at`, and the tokens
    as `tokens`, for the chart. The one spend stop, `spend_kill_multiple`, is off until it is set (AD-037 ADDENDUM
    18); a session past it is stopped by the inspector and halted at its next tool boundary, not here.

    * a check fails and this round's checks produced exactly what the previous refused round's
      did (`round_fingerprint`): the session may end (`verdict: no_progress`, with `no_progress: {rounds: [n-1,
      n]}`). LOOP-001 Part A (AD-034 ADDENDUM 04): each refused Stop is a round, a round that repeats its
      predecessor carried no new information, and there is no count and no cap; the finish reads the verdict as
      `stop_gate_unpassed`, so the branch is not merged. The CLI's own refusal cap stays as the backstop.
    * a check fails, this round's rows ended as the previous refused round's did, and the session has committed nothing
      since in a clean tree (`changed_nothing`, SEL-392): the same verdict, with `by: unchanged_tree`. What the checks
      printed does not matter: for a check that shuffles its tests or prints a random path no two outputs are alike.
      The record holds `commit`, the tree's HEAD, and `rows_fingerprint`.

    A check that could not run (`unrunnable`) never blocks: a defective command would hold the session forever.
    The milestone station opens its huddle from this record. Prior art: Claude Code's Stop hook as a completion
    gate ("give Claude a pass/fail check"), docs/research/2026-10-17_vendor_survey_codex_claude_code.html section 1;
    for the no-progress rule, the vendor's loop pattern (code.claude.com/docs/en/workflows: "keep fixing until a
    check passes ... or two rounds in a row make no progress") and Reflexion (Shinn et al. 2023).

    SEL-041 (AD-034-R35): `gate` is the project's scoped gate for the session's tree, when the project declares
    slices (`dispatch_stations._stop_gate_plan`): a red or timed-out one is a failure like a failing check, under the
    same no-progress rule, and the record carries it as `gate`. A full plan is not run here (`deferred`).

    SEL-052: `dirt` is what the merge round would refuse as `uncommitted_changes` in the session's tree
    (`dispatch_stations._session_dirt`); a non-empty one is a failure like a failing check, under the same no-progress
    rule, so the session that left a stray path removes or commits it instead of a person after the
    merge refused it. Judged whether or not a Part was declared: the merge refuses dirt either way. None: not judged.

    SEL-134 (factory filing bc29d19c): `dirt` is the reading taken before the gate and the checks ran; `read_dirt`,
    when given, reads the same predicate again after the scoped gate and after each check, and the tree is judged on
    the last reading. A path clean before a step and dirty after it is attributed to that step (`dirt_by_check`),
    and the failure names the check and the path: squiddy REVIEW-006-F1's check appended to a tracked ledger after
    the gate had read the tree, and the merge round was the first to see it. A post-condition is read after the
    action it guards (Hoare; Meyer, design by contract), as a build system diffs `git status` around a step that may
    write its sources. Dirt already present before the checks is reported as SEL-052 reports it, naming no check.

    SEL-124 (AD-036 ADDENDUM 25): a task carrying `**Answers:**` whose RESULT, in the session's tree, has no `## For
    <consumer>` section the merged finish could file its return from is a failure like a failing check, under the
    same no-progress rule (`answers_section_reading`; recorded as `answers_section`). Five answering
    sessions ended without one in two days, and each merge was then blocked `return_unfiled (merged)`.

    SEL-143 (AD-037-R31, factory filing a9104ae4): `merges` is `worktree.branch_merge_commits` of the session's
    tree against `main`, the merge round's own range. A non-empty one is a failure like a failing check, under the
    same no-progress rule, judged whether or not a Part was declared: the round's plain `git rebase`
    drops a merge commit and meets the conflict it resolved again, so the session is told while it can still replay
    or squash (`merge_commit_refusal`). Recorded as `merge_commits`. None: not judged (no dispatched worktree).

    SEL-298 (AD-037-R38, factory filing ad943b1d): `unrecorded` is the declared Parts the finish would find missing
    (`dispatch_stations._unrecorded_parts`, the finish's own reading). When it names any, and no Stop of this launch
    has asked yet, the end is refused once with each Part's command (`unrecorded_parts_message`). It is a reminder,
    not a failed check: it leaves `verdict` alone, so it is not a no-progress round and never makes the finish read
    `stop_gate_unpassed`, and the next Stop does not repeat it, so a session told to stop after Part A can end.
    Recorded as `parts_unrecorded` (`missing`, `asked`). None: not judged.

    `unsaid` (SEL-363) is `removed_tests.unsaid` of the session's branch: the tests it removed or newly skips that its
    texts do not say by name. Told once per launch in the same way, and never a failed check. Recorded as
    `tests_removed_unsaid` (`tests`, `asked`). None: not judged.

    SEL-095 (AD-034 ADDENDUM 23, factory DN-013): each check runs under its computed limit (`check_limits`), not
    `check_timeout_s` alone; `emit`, when given, appends each `limit_look` and `limit_outcome` row as it happens.

    Returns ``{"record": <stop_gate payload>, "block": bool, "reason": str | None, "hard_stop": payload | None}``.
    """
    from seldon.core import removed_tests as RT
    from seldon.core.dispatch import spend_tokens, parse_headers, HEADER_SPEND
    from seldon.core.worktree import rev

    lp = launch["payload"]
    task_id = lp["task_id"]
    since = _ts(launch)
    records = task_records(events, task_id, since)
    task_file = Path(project_dir) / lp["source_file"]
    text = task_file.read_text(encoding="utf-8", errors="surrogateescape") if task_file.is_file() else ""
    declared: dict[str, list] = {}
    for e in records:
        if e.get("event_type") == EVENT_PART_COMPLETE:
            declared.setdefault((e.get("payload") or {}).get("part"), []).append(e["event_id"])
    parts, failed = [], []
    # SEL-095 (AD-034 ADDENDUM 23): each check runs under its computed point to look and point to stop, from its
    # category's recorded passes; its looks and its outcome are rows in the event store (`emit`).
    from seldon.core import check_limits as CL
    crits = {name: part_criteria(text, name) for name in declared}
    limits = CL.limits_for([c for crit in crits.values() for c in crit["checks"]], project_dir=Path(project_dir),
                           scfg=scfg, events=events, tree=Path(cwd))
    # SEL-134: the tree as it stands before each step, so what a step leaves dirty is attributed to it.
    dirt_before = sorted(dirt) if dirt is not None else None
    watch = DirtWatch(dirt_before, read_dirt)
    if gate and gate.get("outcome"):
        watch.step("gate", f"seldon gate run (scoped; {gate.get('reason')})")
    for name, answers in declared.items():
        crit = crits[name]
        results = []
        for cmd in crit["checks"]:
            results.append(run_station_check(cmd, cwd, scfg["check_timeout_s"], branch, run=run,
                                             volatile=scfg["no_progress_volatile"], limit=limits[cmd],
                                             on_look=look_rows(emit, task_id=task_id, part=name,
                                                               call_site="stop_gate",
                                                               child_session_id=lp.get("child_session_id")),
                                             **interpreter_kw(scfg)))
            watch.step(name, cmd)
        parts.append({"part": name, "answers": answers, "checks": results, "section_found": crit["section_found"]})
        failed += [{"part": name, **r} for r in results if r["outcome"] == "fail"]
    # SEL-065 (factory b251a249, AD-037-R24): a declared-complete Part whose section is not found while the file holds
    # checks no found section owns is a defect, not a pass with zero checks: CTAI-023's four checks were run by nobody.
    orphans = unowned_checks(text, list(declared)) if text else {"missing": [], "checks": []}
    if orphans["checks"]:
        row = {"command": f"part_section (Part {', '.join(orphans['missing'])})", "exit": 1, "outcome": "fail",
               "tail": (f"no section found for Part {', '.join(orphans['missing'])}; {len(orphans['checks'])} check(s) "
                        f"in the task file are run by no station: " + "; ".join(orphans["checks"][:5]))}
        parts.append({"part": "sections", "answers": [], "checks": [row], "section_found": False})
        failed.append({"part": "sections", **row})
    rounds = list(parts)
    if gate and gate.get("outcome"):
        row = {"command": f"seldon gate run (scoped; {gate.get('reason')})", "exit": gate.get("exit_code"),
               "outcome": "pass" if gate["outcome"] == "pass" else "fail", "tail": gate.get("tail") or ""}
        rounds.append({"part": "gate", "checks": [row]})
        if row["outcome"] == "fail":
            failed.append({"part": "gate", **row})
    dirt = watch.now
    by_check = watch.attributed()
    written = {p for w in by_check for p in w["paths"]}
    unnamed = [p for p in (dirt or []) if p not in written]
    if unnamed:
        shown = ", ".join(sorted(unnamed)[:10]) + (f" (+{len(unnamed) - 10} more)" if len(unnamed) > 10 else "")
        row = {"command": "git status --porcelain (the merge round refuses uncommitted_changes)", "exit": 1,
               "outcome": "fail", "tail": f"commit or remove before ending: {shown}"}
        rounds.append({"part": "tree", "checks": [row]})
        failed.append({"part": "tree", **row})
    for w in by_check:
        shown = ", ".join(w["paths"][:10]) + (f" (+{len(w['paths']) - 10} more)" if len(w["paths"]) > 10 else "")
        row = {"command": f"{w['command']} (left the tree dirty)", "exit": 1, "outcome": "fail",
               "tail": f"Part {w['part']}'s check `{w['command']}` wrote {shown}, which the merge round refuses as "
                       f"uncommitted_changes. A check must only read: commit what it wrote and make its next run "
                       f"write nothing, or remove what it wrote, before ending"}
        rounds.append({"part": "tree", "checks": [row]})
        failed.append({"part": "tree", **row})
    answers = answers_section_reading(project_dir, text, Path(cwd), lp["source_file"], task_id) if text else None
    if answers is not None and answers["outcome"] != "skip":
        row = {"command": f"the RESULT's `## For {answers.get('consumer') or '<consumer>'}` section (AD-036-R16)",
               "exit": 1 if answers["outcome"] == "fail" else (0 if answers["outcome"] == "pass" else None),
               "outcome": answers["outcome"], "tail": answers.get("message") or answers.get("error") or ""}
        rounds.append({"part": "answers", "checks": [row]})
        if row["outcome"] == "fail":
            failed.append({"part": "answers", **row})
    if merges:
        row = {"command": f"git log --merges $(git merge-base HEAD {main})..HEAD (the merge round's rebase drops a "
                          f"merge commit)", "exit": 1, "outcome": "fail",
               # The row's tail is cut to its last 300 characters in `reason`; the commits lead the full message,
               # which `reason` carries whole below.
               "tail": " ".join(m["short"] for m in merges[:MERGE_COMMITS_SHOWN])}
        rounds.append({"part": "merges", "checks": [row]})
        failed.append({"part": "merges", **row})
    estimate = spend_tokens(parse_headers(text)[HEADER_SPEND]) if text else None
    log = Path(project_dir) / lp["log_path"] if lp.get("log_path") else None
    tokens = launch_tokens(log, lp) if log and log.is_file() else None
    # DISP-001R Part B step 1: `floor` is `spend_floor`'s measurement; the look point is never below it. Recorded
    # only: SEL-170, the gate has no spend ceiling.
    limit = spend_ceiling(estimate, scfg["spend_ceiling_factor"], floor)
    verdict = "pass" if not failed else "block"
    # LOOP-001 Part A: this session's earlier rounds (its refused Stops since the launch), and whether this one
    # repeats the last of them.
    prior = [(e.get("payload") or {}) for e in records if e.get("event_type") == EVENT_STOP_GATE
             and (e.get("payload") or {}).get("child_session_id") == lp.get("child_session_id")]
    refused = [g for g in prior if g.get("verdict") == "block"]
    fingerprint = round_fingerprint(rounds, scfg["no_progress_volatile"], scfg["no_progress_tail_chars"])
    did = {"commit": rev(Path(cwd), "HEAD"), "dirt": sorted(dirt)[:20] if dirt is not None else None,
           "rows_fingerprint": rows_fingerprint(rounds, gate, scfg["no_progress_volatile"],
                                                scfg["no_progress_tail_chars"])}
    rnd, no_progress = len(refused) + 1, None
    if verdict == "block" and prior and prior[-1].get("verdict") == "block":
        same_output = prior[-1].get("fingerprint") == fingerprint
        if same_output or changed_nothing(prior[-1], did):
            verdict = "no_progress"
            no_progress = {"rounds": [prior[-1].get("round") or len(refused), rnd],
                           **({} if same_output else {"by": BY_UNCHANGED_TREE})}
    record = {"task_id": task_id, "child_session_id": lp.get("child_session_id"), "cwd": str(cwd), "branch": branch,
              # AD-037 ADDENDUM 02: what a check's `seldon` and `pytest` ran as, and the tree they imported; the
              # project's declared interpreter when it declares one (AD-037-R15).
              "interpreter": scfg.get("interpreter") or sys.executable, "path": tree_path(Path(cwd), dict(os.environ)),
              "parts": parts, "failed": [f["command"] for f in failed], "tokens": tokens,
              "look_at": limit["ceiling"], "verdict": verdict, "stop_hook_active": bool(stop_hook_active),
              "round": rnd, "fingerprint": fingerprint, "commit": did["commit"],
              "rows_fingerprint": did["rows_fingerprint"]}
    if "ceiling_absent" in limit:
        record["ceiling_absent"] = limit["ceiling_absent"]
    if gate is not None:
        record["gate"] = gate
    if dirt is not None:
        record["dirt"] = did["dirt"]
        record["dirt_before"] = (dirt_before or [])[:20]
        record["dirt_by_check"] = [{**w, "paths": w["paths"][:20]} for w in by_check]
    if answers is not None and answers["outcome"] != "skip":
        record["answers_section"] = answers
    if merges is not None:
        record["merge_commits"] = merges[:20]
    if no_progress:
        record["no_progress"] = no_progress
    # SEL-298: asked once per launch, and not on the round that lets a stuck session go.
    ask = bool(unrecorded) and verdict != "no_progress" and not any(
        (g.get("parts_unrecorded") or {}).get("asked") for g in prior)
    if unrecorded is not None:
        record["parts_unrecorded"] = {"missing": list(unrecorded), "asked": ask}
    tell = bool(unsaid) and verdict != "no_progress" and not any(
        (g.get(RT.FIELD) or {}).get("asked") for g in prior)
    if unsaid is not None:
        record[RT.FIELD] = {"tests": list(unsaid), "asked": tell}
    reason, hard = None, None
    if verdict == "block":
        reason = ("FRICTION-002 stop gate: this session may not end while a declared Part's check fails"
                  + (" or its tree holds what the merge round refuses" if dirt else "")
                  + (" or its RESULT has no section its return can be filed from"
                     if answers is not None and answers["outcome"] == "fail" else "")
                  + (" or its branch carries a merge commit the merge round's rebase drops" if merges else "") + ". "
                  + " ".join(f"Part {f['part']}: `{f['command']}` exit {f['exit']}"
                             # SEL-335: this row's tail is a sentence naming the header first, not a command's output,
                             # so it is carried whole.
                             + (f" ({(f['tail'] if f['part'] == 'answers' else f['tail'][-300:]).strip()})"
                                if f.get("tail") else "") + "."
                             for f in failed)
                  + (f" Merge commits: {merge_commit_refusal(merges, main or 'main')}." if merges else "")
                  + f" Fix the work so the check passes, then end the session again (round {rnd}; {tokens} tokens "
                    f"used). If it cannot be made to pass, write the RESULT saying why, commit it and end twice: "
                    f"when the same rows end as they did in the round before, and you have committed nothing since in "
                    f"a clean tree (or the checks print the same again), the session is let go (`no_progress`). Its "
                    f"branch is NOT merged then: the dispatcher gates it again, and merges it only if that passes.")
    if ask:
        reason = " ".join(filter(None, (reason, unrecorded_parts_message(unrecorded))))
    if tell:
        reason = " ".join(filter(None, (reason, RT.ask(unsaid))))
    return {"record": record, "block": verdict == "block" or ask or tell, "reason": reason, "hard_stop": hard}


def gate_reading(records: list, part_event_id: str) -> dict | None:
    """The newest `stop_gate` part entry that answers `part_event_id`, or None while no Stop has run its checks."""
    for e in reversed(records):
        if e.get("event_type") != EVENT_STOP_GATE:
            continue
        for part in (e.get("payload") or {}).get("parts") or []:
            if part_event_id in (part.get("answers") or []):
                return {**part, "stop_gate_event_id": e["event_id"]}
    return None


def complete_by(part_records: list, record: dict) -> list:
    """The Parts complete at `record`'s reading (AD-037-R36, SEL-204): every Part whose `part_complete` of the launch
    carries a token count no higher than `record`'s. This is earned value at a status date (ANSI/EIA-748: the work
    complete by the date is earned, against the actual cost through the same date), so Parts recorded together get one
    reading. `part_records` are the launch's `part_complete` records in the order written. A record with no token count
    has no status date and earns what was written up to it, the rule before SEL-204; its CPI is None anyway."""
    tokens = (record.get("payload") or {}).get("tokens")
    if tokens is None:
        upto = part_records[:part_records.index(record) + 1]
        return [(e.get("payload") or {}).get("part") for e in upto]
    return [(e.get("payload") or {}).get("part") for e in part_records
            if (e.get("payload") or {}).get("tokens") is not None and e["payload"]["tokens"] <= tokens]


def inspect(project_dir: Path, task_id: str, events: list, scfg: dict, poll_interval_s: float, emit: Emit, *,
            run: Callable[..., dict] = run_check, judge: Callable[[], str] | None = None,
            disk: Callable[[], dict] | None = None, now: datetime | None = None, band: int | None = None,
            points: dict | None = None, exited: bool = False) -> dict:
    """One inspection of an in-flight task: stations (b), (c) and (d). Idempotent: every record it answers is keyed
    by the answered record's event id, so two inspectors (the holder's loop and a later pass) never answer twice.

    SEL-158 (factory F-079): spend past the estimate times `spend_ceiling_factor` (over the measured floor) writes
    one `spend_estimate_passed` per launch (`looks` in the result) and stops nothing.

    SEL-170 (SEL-158 ADDENDUM 01 and 02): spend past each deviation point of `points` (`qc.spend_points`, resolved for
    the task's class by `qc.points_for`) and past `band` (the machine's token cap) writes one `spend_point_passed`
    per point per launch (`points_passed`), and stops nothing. `points` None writes no deviation record (`band` None no
    band record). SEL-170 ADDENDUM 01: the one spend stop is `spend_kill_multiple` times the estimate (over the floor),
    read from `scfg`; past it the inspector writes `spend_killed` and the hard stop `spend_kill` (`kills`). Absent is
    off.

    SEL-204 (AD-037-R36): `exited` is the one inspection taken after the session has exited and before its merge
    round (`dispatch_stations.inspect_after_exit`). It answers the milestones (c) and takes the spend look, and it
    writes no `session_stop` of any kind and reaps nothing: the session is gone, and a stop written now would only
    reclassify its finish (`dispatch_worktree.launch_hard_stops` and the interruption reading). First articles (b)
    are a live loop's, so they are left to the inspections taken while the session runs.

    Returns what it did, and `reap`: the hard stop due for reaping, or None. Only the lease holder acts on `reap`.
    """
    from seldon.core.dispatch import spend_tokens, parse_headers, HEADER_SPEND

    now = now or datetime.now(timezone.utc)
    launch = last_launch(events, task_id)
    if launch is None:
        return {"task_id": task_id, "error": "no dispatch_launched for this task", "reap": None}
    lp = launch["payload"]
    since = _ts(launch)
    records = task_records(events, task_id, since)
    task_file = Path(project_dir) / lp["source_file"]
    text = task_file.read_text(encoding="utf-8", errors="surrogateescape") if task_file.is_file() else ""
    estimate = spend_tokens(parse_headers(text)[HEADER_SPEND]) if text else None
    parts = task_parts(text)
    answered = {(e.get("payload") or {}).get("answers") for e in records}
    reserve = int((estimate or 0) * scfg["inspection_reserve_share"])
    judge = judge or (lambda: (_ for _ in ()).throw(RuntimeError("no checker wired")))
    out = {"task_id": task_id, "milestones": [], "first_articles": [], "stops": [], "huddles": [], "reap": None,
           "looks": [], "points_passed": [], "kills": [], "band": band, "points": points, "exited": exited}

    def stop(station: str, kind: str, reason: str, **extra) -> None:
        payload = {"task_id": task_id, "station": station, "kind": kind, "reason": reason, "by": "dispatcher",
                   **extra}
        emit(EVENT_SESSION_STOP, payload)
        out["stops"].append(payload)

    def huddle(reading: str, opened_by: str, **extra) -> None:
        payload = huddle_payload(task_id, reading, opened_by, **extra)
        emit(EVENT_HUDDLE, payload)
        out["huddles"].append(payload)

    # (c) milestones, in the order the session wrote them.
    part_records = [e for e in records if e.get("event_type") == EVENT_PART_COMPLETE]
    spent_inspection = 0
    for e in part_records:
        p = e.get("payload") or {}
        if e["event_id"] in answered:
            continue
        crit = part_criteria(text, p.get("part"))
        # FRICTION-002 Part C: the station runs no check of its own. The session's Stop hook runs the Part's checks
        # in the session's tree when it tries to end and records `stop_gate`; the milestone is the reading of that
        # record, and waits, unanswered, until a Stop has run them. A failure there keeps the session working
        # (the hook refuses the end), so it is recorded here as a defect and is not a line stop.
        gate = gate_reading(records, e["event_id"])
        if gate is None:
            continue
        results = gate["checks"]
        value = cpi(parts["parts"], complete_by(part_records, e), p.get("tokens"), estimate)
        plan = judgment_plan(crit["judgments"], (reserve - spent_inspection) / reserve if reserve else 0.0,
                             scfg["judgment_sample_rate"], judge)
        defects = [r for r in results if r["outcome"] == "fail"]
        unrunnable = [r for r in results if r["outcome"] == "unrunnable"]
        milestone = {"task_id": task_id, "answers": e["event_id"], "part": p.get("part"),
                     "checks_source": "stop_gate", "stop_gate_event_id": gate["stop_gate_event_id"],
                     "planned_share": p.get("planned_share"), "tokens": p.get("tokens"), "estimate": estimate,
                     **value, "checks": results, "section_found": crit["section_found"], "defect": bool(defects),
                     "judgment": plan,
                     "inspection": {"check_seconds": round(sum(r["seconds"] for r in results), 3),
                                    "model_tokens": plan["model_calls"], "reserve_tokens": reserve,
                                    "share_of_estimate": 0.0 if estimate else None}}
        if parts["defaulted"]:
            milestone["parts_defaulted"] = True
        emit(EVENT_MILESTONE, milestone)
        out["milestones"].append(milestone)
        for r in unrunnable:
            extra = {"reason": r["reason"], "missing": r["missing"], "cwd": r["cwd"]} if r.get("reason") else {}
            huddle(f"check could not run at Part {p.get('part')}: `{r['command']}` exit {r['exit']}"
                   + (f" ({r['reason']}: {', '.join(r['missing'])} absent from {r['cwd']})" if extra else ""),
                   "check_unrunnable", part=p.get("part"), **extra)
        # SEL-204 (AD-037-R36): no CPI reading opens a huddle. The 0.8 line had no measured basis (R6 c); the reading
        # is this milestone's row on R8's chart, and the launch's spend signal is SEL-158's `spend_estimate_passed`.

    # (b) first articles: a live loop's, so not after exit (SEL-204).
    declared = {fa["loop"]: fa["command"] for fa in parse_first_articles(text)}
    for e in ([] if exited else records):
        if e.get("event_type") != EVENT_FIRST_ARTICLE or e["event_id"] in answered:
            continue
        p = e.get("payload") or {}
        command = declared.get(p.get("loop"))
        if command is None:
            stop("first_article", "line", "first_article_undeclared", answers=e["event_id"], loop=p.get("loop"))
            continue
        where = Path(p["cwd"]) if p.get("cwd") and Path(p["cwd"]).is_dir() else Path(project_dir)
        r = run(command, where, scfg["check_timeout_s"], output=p.get("output"), **interpreter_kw(scfg))
        r = read_missing_files(r, command.replace("{output}", p.get("output") or ""), where, p.get("branch"))
        row = {"task_id": task_id, "answers": e["event_id"], "loop": p.get("loop"), "output": p.get("output"),
               "check": r}
        out["first_articles"].append(row)
        if r["outcome"] == "pass":
            emit(EVENT_FIRST_ARTICLE_PASS, row)
        elif r.get("reason") in (REASON_WRONG_TREE, REASON_MISSING_FILE):
            # AD-038-R4: a file absent from the tree is a huddle, never a stop.
            huddle(f"first-article check could not run for loop {p.get('loop')!r}: {r['reason']}: "
                   f"{', '.join(r['missing'])} absent from {r['cwd']}", "check_unrunnable", loop=p.get("loop"),
                   answers=e["event_id"], reason=r["reason"], missing=r["missing"], cwd=r["cwd"])
        else:
            stop("first_article", "line", f"first_article_{r['outcome']}", answers=e["event_id"], loop=p.get("loop"),
                 check=r)

    # (d) the dispatcher's hard stops: the spend kill point (off unless set) and the disk ceiling. One per reason per
    # launch.
    hard_reasons = {(e.get("payload") or {}).get("reason") for e in records
                    if e.get("event_type") == EVENT_SESSION_STOP and (e.get("payload") or {}).get("kind") == "hard"}
    log = Path(project_dir) / lp["log_path"] if lp.get("log_path") else None
    used = launch_tokens(log, lp) if log else None
    # DISP-001R Part B step 1: the look point is never below the measured cost of loading a session.
    floor = (spend_floor(project_dir, events, poll_interval_s, scfg["floor_launches"],
                         exclude_session=lp.get("child_session_id")) if estimate is not None else None)
    limit = spend_ceiling(estimate, scfg["spend_ceiling_factor"], floor)
    out["ceiling"] = limit
    cls = task_class(text, lp.get("source_file"))
    child = lp.get("child_session_id")
    # SEL-158 (factory F-079): past the look point is a measurement and a point to look, once per launch (`records`
    # are this launch's), never a stop.
    looked = any(e.get("event_type") == EVENT_SPEND_ESTIMATE_PASSED
                 and (e.get("payload") or {}).get("child_session_id") == lp.get("child_session_id") for e in records)
    if limit["ceiling"] is not None and used is not None and used > limit["ceiling"] and not looked:
        look = {"task_id": task_id, "child_session_id": lp.get("child_session_id"),
                "source_file": lp.get("source_file"), "estimate": estimate, "tokens": used,
                "ratio": spend_measure(estimate, used)["ratio"], "look_at": limit["ceiling"],
                "factor": scfg["spend_ceiling_factor"], "binding": limit.get("binding"),
                "floor": (limit.get("floor") or {}).get("value"),
                "class": cls, "band": band, "point": "factor"}
        emit(EVENT_SPEND_ESTIMATE_PASSED, look)
        out["looks"].append(look)
    # SEL-170: the deviation points and the band, each a record the first time it is passed in this launch, nothing more.
    seen = {(e.get("payload") or {}).get("point") for e in records if e.get("event_type") == EVENT_SPEND_POINT_PASSED
            and (e.get("payload") or {}).get("child_session_id") == child}
    if used is not None:
        common = {"task_id": task_id, "child_session_id": child, "source_file": lp.get("source_file"),
                  "estimate": estimate, "tokens": used, "ratio": spend_measure(estimate, used)["ratio"], "class": cls}
        from seldon.core import qc as QC
        resolved = QC.points_for(points, cls) if points is not None else None
        for name in SPEND_POINT_SD:
            multiple = (resolved or {}).get("multiples", {}).get(name)
            at = spend_ceiling(estimate, multiple, floor)["ceiling"] if multiple is not None else None
            if at is not None and used > at and name not in seen:
                rec = {**common, "point": name, "multiple": multiple, "at": at,
                       "binding": spend_ceiling(estimate, multiple, floor)["binding"],
                       "basis": resolved["basis"], "basis_n": resolved["n"], "computed": resolved["computed"]}
                emit(EVENT_SPEND_POINT_PASSED, rec)
                out["points_passed"].append(rec)
        if band is not None and used > band and SPEND_POINT_BAND not in seen:
            rec = {**common, "point": SPEND_POINT_BAND, "multiple": None, "at": band}
            emit(EVENT_SPEND_POINT_PASSED, rec)
            out["points_passed"].append(rec)
    if exited:
        # SEL-204 (AD-037-R36): the session is gone; no stop is written and nothing is reaped.
        return out
    # SEL-170 ADDENDUM 01: the one spend stop, the kill point, off unless `spend_kill_multiple` is set.
    multiple = scfg.get("spend_kill_multiple")
    if multiple is not None and used is not None and STOP_REASON_SPEND_KILL not in hard_reasons:
        kill = spend_ceiling(estimate, multiple, floor)
        if kill["ceiling"] is not None and used > kill["ceiling"]:
            reading = {"tokens": used, "estimate": estimate, "multiple": multiple, "kill_at": kill["ceiling"],
                       "binding": kill["binding"], "floor": (kill.get("floor") or {}).get("value")}
            killed = {"task_id": task_id, "child_session_id": child, "source_file": lp.get("source_file"),
                      **reading, "ratio": spend_measure(estimate, used)["ratio"], "class": cls,
                      "last_actions": last_actions(log) if log else []}
            emit(EVENT_SPEND_KILLED, killed)
            out["kills"].append(killed)
            stop("dispatcher", "hard", STOP_REASON_SPEND_KILL, reading=reading)
    if disk is not None and "disk_ceiling" not in hard_reasons:
        d = disk()
        if not d.get("ok", True):
            stop("dispatcher", "hard", "disk_ceiling", reading=d)
    # SEL-034 Part A (AD-037-R16): a task moved to a terminal state by another hand while its session runs. The
    # transition's own signal usually wrote this stop already; this covers one that came another way.
    term = terminal_stop_due(events, task_id)
    if term is not None:
        emit(EVENT_SESSION_STOP, term)
        out["stops"].append(term)

    # (d) the reap: a hard stop with no `andon_halted` within the reap interval, of a session whose log has not
    # grown for that interval either (DISP-001R Part B step 3). A session writing to its log is alive and is given
    # its tool boundary, where the PreToolUse gate delivers the stop (`tool_gate`); the reap is the backstop.
    # Read over the records as they stood when this inspection began: a stop written just now is not yet due.
    halted = {(e.get("payload") or {}).get("stop_event_id") for e in records
              if e.get("event_type") in (EVENT_ANDON_HALTED, EVENT_ANDON_REAPED)}
    wait_s = scfg["reap_after_intervals"] * poll_interval_s
    for e in records:
        p = e.get("payload") or {}
        if e.get("event_type") == EVENT_SESSION_STOP and p.get("kind") == "hard" and e.get("event_id") not in halted:
            written = _parse_ts(_ts(e))
            # SEL-072 (F-21): a hard stop whose time does not parse cannot be waited out, and it is still unanswered:
            # it is due now (the wait exists for the tool gate to deliver it, and a hard stop is the dispatcher's own).
            age = wait_s if written is None else (now - written).total_seconds()
            if age < wait_s:
                continue
            growth = log_growth_s(log, now)
            # SEL-034 (AD-037-R16): a terminal task's session is not given more time for writing to its log. Its
            # work is unwanted, and HB-140's log grew the whole ninety minutes it ran on after its withdrawal.
            if growth is not None and growth < wait_s and p.get("reason") != STOP_REASON_TASK_TERMINAL:
                out["reap_deferred"] = {"stop_event_id": e["event_id"], "age_s": round(age, 1), "wait_s": wait_s,
                                        "last_log_growth_s": round(growth, 1)}
                break
            out["reap"] = {"stop_event_id": e["event_id"], "reason": p.get("reason"), "age_s": round(age, 1),
                           "wait_s": wait_s, "last_log_growth_s": None if growth is None else round(growth, 1)}
            break
    return out


# ------------------------------------------------------------------------------------------- station (a)

def environment_repositories(project_dir: Path, config: dict, scfg: dict) -> dict:
    """`{name: path}` of the repositories this project's environment names (premise `environment_in_flight`).

    `dispatch.stations.environment_ref` (`path#key`, a list of sibling repository names, e.g. squiddy's
    `squiddy/kit.yaml#environment_packages`) when set; otherwise `decisions.repositories` (seldon's squiddy and
    arnold). A name resolves to the sibling directory of that name beside this project's PRIMARY checkout, and the
    ref's file against that checkout (SEL-018): from a linked worktree, the worktree's parent is `.claude/worktrees`."""
    from seldon.core import worktree as WT
    # `Path('.').parent` is `.`: resolve before taking the parent
    project_dir = WT.anchor(Path(project_dir)).resolve()
    ref = scfg.get("environment_ref")
    if ref:
        path, _, key = str(ref).partition("#")
        data = WP.parsed_yaml((project_dir / path).read_text(encoding="utf-8")) or {}
        names = data
        for part in key.split("."):
            names = (names or {}).get(part) if isinstance(names, dict) else None
        if not isinstance(names, list):
            raise StationsConfigError(f"dispatch.stations.environment_ref {ref!r} does not name a list")
        return {str(n): str((project_dir.parent / str(n)).resolve()) for n in names}
    repos = ((config or {}).get("decisions") or {}).get("repositories") or {}
    return {str(n): str((project_dir / p).resolve()) for n, p in repos.items()}


#: SEL-043 (AD-037-R17): the pass-lease phases in which a producer's dispatcher writes its own primary checkout, which
#: is what every consumer imports (Part A: each consumer's seldon and squiddy are editable installs of the producers'
#: primary checkouts). A lease with no phase (a holder running code from before R17) is read as writing: fail-safe.
HOLDING_PHASES = ("pass", "merge")
#: SEL-218 (AD-037 ADDENDUM 16, Amendment 16.2 of AD-037-R17): the stretches of the `pass` phase that do not hold a
#: consumer pinned to a release (`seldon.core.dispatch.PASS_STRETCHES`, named here as HOLDING_PHASES names its phases):
#: they write nothing under the producer's primary checkout, and what they write outside it (the releases home,
#: `current`) a pinned consumer does not run. Measured on 2026-12-09: 5 of factory's 16 refused passes fell in the
#: release stretch (docs/evidence/pass_phase_holds/replay.md).
PINNED_PASS_STRETCHES = ("release",)
#: SEL-375 (AD-037 ADDENDUM 23): the stretches of the `pass` phase that hold no consumer, pinned or not: they change no
#: file a consumer's launch reads and do not move `current` (what each is: `dispatch.STRETCH_OPENING`). The rest of
#: `pass` still holds: it commits tracked files (a cadence's `seldon.yaml`, the OODA source's addenda, the prior-art
#: log, task files) or can merge.
QUIET_PASS_STRETCHES = ("opening", "sweep", "queue", "launch")


def _pinned(consumer: Path) -> bool:
    """Whether `consumer` runs its own seldon release link (SEL-161, AD-037-R33), so a promotion does not move what it
    runs. `seldon.release` is standard library only and reads no configuration.

    A link that points at something that is not a release (`ReleaseError`) is read as not pinned, so the stretch holds
    (fail-safe). The broken link itself is `repin()`'s to refuse when this project's next process starts."""
    from seldon import release as REL
    try:
        return REL.consumer_release(REL.home(), consumer) is not None
    except REL.ReleaseError:
        return False


def _holds(body: dict, consumer: Path, reads: dict, pinned: bool = False) -> str | None:
    """Why a producer's held lease holds this consumer now, or None when it does not (AD-037-R17).

    It holds while the producer writes its primary checkout (`HOLDING_PHASES`, or no phase recorded), and, in any
    phase, while its session writes by path into this consumer or into a repository this consumer reads (`writes`,
    the task's Repo line, DISP-004R).

    SEL-218 (Amendment 16.2): in the `pass` phase, a stretch in `PINNED_PASS_STRETCHES` does not hold a consumer that
    is `pinned` to a release; it holds one that is not, and an unknown stretch holds as the phase does.
    SEL-375 (ADDENDUM 23): one in `QUIET_PASS_STRETCHES` holds neither."""
    phase = body.get("phase")
    if phase is None:
        return "the holder records no phase (code from before AD-037-R17), so it may be writing its primary checkout"
    stretch = body.get("stretch")
    if phase == "pass" and stretch in PINNED_PASS_STRETCHES + QUIET_PASS_STRETCHES:
        if stretch in PINNED_PASS_STRETCHES and not pinned:
            return (f"the holder is in its pass phase, in its {stretch} stretch, and this project is not pinned to a "
                    f"release, so the promotion moves what its next process runs (AD-037 ADDENDUM 16)")
    elif phase in HOLDING_PHASES:
        return f"the holder is in its {phase} phase, in which it writes its primary checkout"
    mine = {str(Path(consumer).resolve()): "this project"} | {str(Path(p).resolve()): n for n, p in reads.items()}
    hit = sorted(mine[str(Path(w).resolve())] for w in body.get("writes") or [] if str(Path(w).resolve()) in mine)
    if hit:
        return f"the holder's task writes {', '.join(hit)} by path during its {phase}"
    return None


def environment_pin(repo: Path) -> dict:
    """AD-037-R18: the revision of a producer's primary checkout a launch reads, `{head, branch, dirty}`; a path that
    is not a git checkout pins `head: None`. A consumer imports the producer's working tree live, so this is the
    version it ran against, and `dirty` says whether that tree was its commit."""
    def git(*a):
        return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True)
    head = git("rev-parse", "HEAD")
    if head.returncode != 0:
        return {"head": None, "branch": None, "dirty": None}
    status = git("status", "--porcelain", "--untracked-files=no")
    return {"head": head.stdout.strip(), "branch": git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip() or None,
            "dirty": bool(status.stdout.strip()) if status.returncode == 0 else None}


def _lease_view(body: dict, path: str, why: str) -> dict:
    """What a refusal record and `seldon dispatch status` say about a producer's lease (AD-037-R17)."""
    return {"path": path, "holder": body.get("holder"), "task": body.get("task"), "acquired_at": body.get("acquired_at"),
            "phase": body.get("phase"), "phase_since": body.get("phase_since"), "stretch": body.get("stretch"),
            "writes": body.get("writes") or [],
            "gate": gate_progress(body.get("gate")) if body.get("gate") else None, "why": why}


def environment_premise(project_dir: Path, config: dict, scfg: dict, lease_held: Callable[[Path], dict | None], *,
                        pinned: Callable[[Path], bool] | None = None) -> dict:
    """The premise the dispatcher adds to every task (QC-002 Part B step 3, from SQ-015's kit pass), narrowed by
    SEL-043 (AD-037-R17): no other project's dispatcher is changing what this task reads from a repository its
    environment names. `lease_held(repo)` returns the holding lease body or None. `pinned(project)` says whether this
    project runs its own seldon release link (SEL-218; default `_pinned`), read only when a lease names a stretch.

    `held` names each lease that holds this task now (`_holds`), with its holder, task, phase, stretch, since when and
    its gate's progress; `not_holding` names each held lease that does not, and why; `pins` is each producer's revision
    as this review read it (AD-037-R18)."""
    from seldon.core import worktree as WT
    here = WT.anchor(Path(project_dir)).resolve()
    reads = {n: p for n, p in environment_repositories(project_dir, config, scfg).items()
             if Path(p).resolve() != here}
    held, not_holding, pins = {}, {}, {}
    is_pinned = None
    for name, path in reads.items():
        pins[name] = environment_pin(Path(path))
        body = lease_held(Path(path))
        if not body:
            continue
        stretch = body.get("stretch")
        if stretch and is_pinned is None:
            is_pinned = bool((pinned or _pinned)(here))
        why = _holds(body, here, reads, pinned=bool(is_pinned))
        if why:
            held[name] = _lease_view(body, path, why)
        elif stretch in QUIET_PASS_STRETCHES and body.get("phase") == "pass":
            not_holding[name] = _lease_view(body, path, (
                f"the holder is in its pass phase, in its {stretch} stretch, which changes no file this project reads "
                f"(AD-037 ADDENDUM 23)"))
        elif stretch and body.get("phase") == "pass":
            not_holding[name] = _lease_view(body, path, (
                f"the holder is in its pass phase, in its {stretch} stretch, which writes nothing under its primary "
                f"checkout, and this project is pinned to a release the stretch does not move (AD-037 ADDENDUM 16)"))
        else:
            not_holding[name] = _lease_view(body, path, f"the holder is in its {body.get('phase')} phase, which "
                                                         f"changes nothing this project reads (AD-037-R17)")
    return {"statement": "no other project's dispatcher is changing what this task reads from a repository its "
                         "environment names (AD-037-R17)",
            "kind": "check", "source": "dispatcher", "outcome": "false" if held else "true", "held": held,
            "not_holding": not_holding, "pins": pins}


def gate_progress(gate: dict | None, now: str | None = None) -> dict | None:
    """How far a running gate has got, read from its log (AD-037-R20): wall seconds since it started, the lines it
    has written since `offset`, its last non-empty line, how long ago the log last grew, and whether it has written
    its `EXIT=` line. A gate whose log is missing reads zero lines. `now` is an ISO time, for tests."""
    if not gate:
        return None
    log = Path(gate.get("log") or "")
    offset = int(gate.get("offset") or 0)
    text, age = "", None
    if log.is_file():
        with log.open("rb") as fh:
            fh.seek(offset)
            text = fh.read().decode("utf-8", "replace")
        age = round(max(0.0, time.time() - log.stat().st_mtime), 1)
    lines = [x for x in text.splitlines() if x.strip()]
    content = [x for x in lines if not x.startswith("=== ") and not x.startswith("EXIT=")]
    started = _parse_ts(gate.get("started_at"))
    at = _parse_ts(now) if now else datetime.now(timezone.utc)
    return {"call_site": gate.get("call_site"), "log": str(log), "started_at": gate.get("started_at"),
            "elapsed_wall_s": round((at - started).total_seconds(), 1) if started else None,
            "lines": len(lines), "last_line": (content[-1][:200] if content else None),
            "last_output_age_s": age, "finished": any(x.startswith("EXIT=") for x in lines)}


def check_outcome(r: dict) -> str:
    """A premise's outcome from its check's run (`run_check`'s row): `true` (it passed), `false` (it ran and failed) or
    `unrunnable` (it gave no reading). The one rule for task premises (`review_premises`) and project premises
    (`lane.review_project_premises`); what each path then does with an outcome is its ruling's (AD-038-R27, R42).

    SEL-070 (REVIEW-002 F-02): a check killed at `check_timeout_s` gave no reading, so it is `unrunnable`, not `false`,
    though `run_check` records it `fail` with `timed_out`. SEL-077 (REVIEW-004 F-06): the project path read it `false`."""
    if r.get("timed_out"):
        return "unrunnable"
    return "true" if r.get("outcome") == "pass" else ("false" if r.get("outcome") == "fail" else "unrunnable")


def review_premises(project_dir: Path, text: str, scfg: dict, run: Callable[..., dict] = run_check,
                    stage: str = "launch") -> dict:
    """Station (a) over the task's own `**Premises:**` block. `check:` premises run; `judgment:` ones are listed for
    the R2 checker and not evaluated. `ok` is False on any false, unrunnable or unreadable premise.

    `stage` is `launch` (station (a), the default: every premise is evaluated) or `registration` (AD-038-R5), where a
    premise marked `at: launch` is recorded `at_launch` and not run (SEL-040 Part D, AD-038-R27)."""
    if stage not in ("launch", "registration"):
        raise ValueError(f"review_premises stage must be launch or registration, got {stage!r}")
    parsed = parse_premises(text)
    rows = []
    for p in parsed["premises"]:
        if stage == "registration" and p.get("at") == "launch":
            rows.append({**p, "outcome": "at_launch", "evaluated_by": "station (a), before the session starts"})
        elif p["kind"] == "check":
            r = run(p["command"], Path(project_dir), scfg["check_timeout_s"], **interpreter_kw(scfg))
            outcome = check_outcome(r)
            if outcome == "false" and p.get("at") == "launch" and stage == "launch":
                # SEL-065 (factory 009d7ff2, AD-038-R47): a launch premise that does not hold yet is a wait, not a
                # factual error. Only a check that RAN and failed waits; an unrunnable one is a defect as before.
                rows.append({**p, "outcome": WAITING, "until": premise_until(p), "check": r})
                continue
            rows.append({**p, "outcome": outcome, "check": r})
        else:
            rows.append({**p, "outcome": "not_evaluated", "evaluated_by": "R2 checker (QC-003)"})
    for err in parsed["errors"]:
        rows.append({"line": err["line"], "statement": err["text"], "kind": "unreadable", "outcome": "unreadable"})
    false = [r for r in rows if r["outcome"] in ("false", "unrunnable", "unreadable")]
    waiting = [r for r in rows if r["outcome"] == WAITING]
    # `waiting` only when a premise waits: `dispatch_launched` records this review, and a launch with nothing waiting
    # is recorded byte for byte as before (`tests/test_dispatch_serial_transcript.py`).
    return {"declared": parsed["declared"], "premises": rows, "false": false,
            **({"waiting": waiting} if waiting else {}),
            "judgment": [r for r in rows if r["kind"] == "judgment"], "ok": not false and not waiting}


#: SEL-065 (AD-038-R47): the outcome of a launch premise that does not hold yet, and station (a)'s refusal reason for
#: a task whose only unmet premises are such waits. No Issue is filed; the premise is run again on every pass.
WAITING = "waiting"
REFUSED_PREMISE_WAITING = "premise_waiting"
#: A date or moment a waiting premise names, in its statement or its command. ISO: `2026-12-05`, or an RFC 3339 moment
#: `2026-12-16T18:03Z` / `2026-12-16T18:03:00-05:00` (a space for the `T`, seconds and the offset optional). Compact:
#: the `20261205` that `date +%Y%m%d` compares against (SEL-061's form), and the `2026121023` / `202612161803` /
#: `20261216180300` of `date +%Y%m%d%H`, `%H%M` and `%H%M%S` (factory FAC-341, FAC-468; SEL-261). Read by
#: `premise_until`; never evaluated. A word character after the value ends no match, so `2026-12-16T18` (an hour with
#: no minute) and a longer digit run are not read.
_ISO_DATE_RE = re.compile(r"\b(?P<y>\d{4})-(?P<m>\d{2})-(?P<d>\d{2})"
                          r"(?:[T ](?P<H>\d{2}):(?P<M>\d{2})(?::(?P<S>\d{2})(?:\.\d+)?)?(?P<z>Z|[+-]\d{2}:\d{2})?)?"
                          r"(?!\w)")
_COMPACT_DATE_RE = re.compile(r"\b(?P<y>20\d{2})(?P<m>\d{2})(?P<d>\d{2})(?:(?P<H>\d{2})(?:(?P<M>\d{2})(?P<S>\d{2})?)?)?\b")
#: A command that runs `date` with a format (`date +%Y...`, `date -u +%Y...`): only such a command compares a compact
#: value that carries an hour, so a long number in any other command is not read as a time (SEL-261).
_DATE_FORMAT_RE = re.compile(r"\bdate\b(?:\s+-{1,2}[\w=-]+)*\s+['\"]?\+")
#: The same command run in UTC: `date -u`, `--utc`, `--universal`, or under `TZ=UTC`/`TZ=GMT`. Any other `date` runs in
#: the machine's zone, the one its check compares in (FAC-465).
_DATE_UTC_RE = re.compile(r"\bdate\b(?:\s+-{1,2}[\w=-]+)*?\s+(?:-\w*u\w*|--utc|--universal)\b"
                          r"|\bTZ=['\"]?(?:UTC|GMT|Z)\w*['\"]?\s+(?:\S+\s+)*?date\b")


def _until_values(text: str, *, is_command: bool) -> list:
    """The valid dates and moments in one text, each `(moment, answer)`: a whole local day's moment is the machine's
    midnight and its answer the bare `YYYY-MM-DD`; any other answer is an RFC 3339 moment with its offset."""
    utc = is_command and bool(_DATE_UTC_RE.search(text))
    runs_date = is_command and bool(_DATE_FORMAT_RE.search(text))
    out = []
    for rx in (_ISO_DATE_RE, _COMPACT_DATE_RE):
        for m in rx.finditer(text):
            g = m.groupdict()
            timed = g.get("H") is not None
            if rx is _COMPACT_DATE_RE and timed and not runs_date:
                continue
            try:
                naive = datetime(int(g["y"]), int(g["m"]), int(g["d"]), int(g.get("H") or 0), int(g.get("M") or 0),
                                 int(g.get("S") or 0))
                if g.get("z"):
                    moment = naive.replace(tzinfo=_offset(g["z"]))
                elif utc:
                    moment = naive.replace(tzinfo=timezone.utc)
                else:
                    # A bare date, a compact value under a local `date`, or an ISO moment with no offset (RFC 3339
                    # section 4.4, an unknown local offset): read in the machine's zone, the one its check runs in.
                    moment = naive.astimezone()
            except ValueError:
                continue
            if not timed and not utc:
                out.append((moment, naive.date().isoformat()))
            else:
                out.append((moment, _rfc3339(moment)))
    return out


def _offset(z: str) -> timezone:
    """An RFC 3339 `time-offset` (`Z` or `+HH:MM`/`-HH:MM`) as a zone; written out because Python 3.10's
    `fromisoformat` reads no `Z` (requires-python is 3.10). An hour past 23 or a minute past 59 raises `ValueError`."""
    if z == "Z":
        return timezone.utc
    hours, minutes = int(z[1:3]), int(z[4:6])
    if hours > 23 or minutes > 59:
        raise ValueError(f"offset out of range: {z}")
    sign = -1 if z[0] == "-" else 1
    return timezone(sign * timedelta(hours=hours, minutes=minutes))


def _rfc3339(moment: datetime) -> str:
    """`moment` as RFC 3339 (section 5.6) to the second, UTC written `Z`."""
    s = moment.isoformat(timespec="seconds")
    return s[:-6] + "Z" if s.endswith("+00:00") else s


def premise_until(premise: dict) -> str | None:
    """When a waiting premise is expected to end, or None: the bare `YYYY-MM-DD` when its check compares a whole day in
    the machine's zone, else an RFC 3339 moment with its offset (a check that compares an hour or minute, or a whole
    day under `date -u`, which is UTC midnight; SEL-261, DIAG-012). A compact value with an hour is read only from a
    command that runs `date +`, and in UTC only when that `date` runs in UTC; a moment written with its offset keeps it.

    The command's value comes first, because it is the one the check compares against (SEL-061's `date +%Y%m%d -ge
    YYYYMMDD` form); a statement is prose and may name a reference date too (factory FAC-349: "opted in on 2026-12-08
    (2026-12-16 or later)", SEL-247, filing 4eb6980e). When the command names no valid value, the latest valid one in
    the statement is taken, the due date of a wait being the last one it names. Within one text the latest valid value
    is taken as well, days and moments compared as moments. Prior art: Airflow's `DateTimeSensor`, whose UI and
    `timeout` read the `target_time` its `poke` compares against; RFC 3339 sections 4.4 and 5.6.

    Whether the wait is over is the check's to say, run every pass, not this reading's. But this value is not display
    only: SEL-070's `premise_wait_expired` counts a wait's timeout from it, `dispatch status` shows it under
    `premise_waits`, and factory
    reads it to tell a dated wait from live queue work (FAC-189, FAC-422R, FAC-429, FAC-465's `premise_until_time`,
    which takes both forms). `until_moment` reads either answer back."""
    for text, is_command in ((premise.get("command") or "", True), (premise.get("statement") or "", False)):
        values = _until_values(text, is_command=is_command)
        if values:
            return max(values, key=lambda v: v[0])[1]
    return None


def until_moment(until: str | None) -> datetime | None:
    """`premise_until`'s answer as an aware moment, or None: a bare date is the machine's midnight (the zone its check
    compares in, FAC-465), a moment keeps its offset (`Z` read as UTC on Python 3.10)."""
    if not until:
        return None
    try:
        if len(until) == 10:
            return datetime.fromisoformat(until).astimezone()
        moment = datetime.fromisoformat(until[:-1] + "+00:00" if until.endswith("Z") else until)
    except ValueError:
        return None
    return moment if moment.tzinfo is not None else moment.astimezone()


#: SEL-261: the line registration prints for an `at: launch` check that runs `date +` and whose moment
#: `premise_until` cannot read. A line, not a refusal: the task registers as before.
UNDATED_WAIT_NOTICE = "undated_wait"


def undated_wait_lines(text: str) -> list:
    """One line per `at: launch` check premise whose command runs `date +` but whose date or time `premise_until`
    cannot read (SEL-261, DIAG-012): its wait will be read as undated, so SEL-070's timeout counts from its first wait,
    `seldon cc return` sequences a return after it, and factory's age watch counts it as work that could launch. Read
    at registration, never evaluated; empty for a task with no such premise."""
    out = []
    for p in parse_premises(text)["premises"]:
        cmd = p.get("command") or ""
        if p.get("kind") == "check" and p.get("at") == "launch" and _DATE_FORMAT_RE.search(cmd) \
                and premise_until(p) is None:
            out.append(f"  {UNDATED_WAIT_NOTICE}: line {p['line']}: `{cmd}` runs `date +` but names no date or time "
                       f"`premise_until` can read, so its wait will be read as undated (SEL-261): its timeout counts "
                       f"from its first wait, a return may be sequenced after it, and an age watch reads it as work "
                       f"that could launch. Compare against `YYYYMMDD`, `YYYYMMDDHH` or `YYYYMMDDHHMM`")
    return out


#: SEL-070 (REVIEW-002 F-02, AD-038-R27 as amended by ADDENDUM 20): the outcome a waiting launch premise is recorded
#: with when its wait passed `premise_wait_timeout_s`: a false premise with its Issue, which c13 holds.
WAIT_EXPIRED = "wait_expired"


def premise_wait_expired(since: str | None, until: str | None, timeout_s: float, now: datetime) -> bool:
    """Whether a launch-premise wait that began at `since` (the episode's first `premise_waiting` record) has passed
    `timeout_s`. A premise that names a date (`until`) is expected to wait until then, so its timeout counts from that
    date when it is later than `since`. Prior art: Airflow's sensor `timeout`, measured from the sensor's first poke.
    A wait with no recorded start has not started, so it has not expired."""
    start = _parse_ts(since)
    if start is None:
        return False
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    if until:
        # A bare date counts from UTC midnight, as since SEL-070; a moment keeps the offset it was given (SEL-261).
        if len(until) == 10:
            try:
                named = datetime.fromisoformat(until).replace(tzinfo=timezone.utc)
            except ValueError:
                named = None
        else:
            named = until_moment(until)
        if named is not None and named > start:
            start = named
    return (now - start).total_seconds() > timeout_s


def premise_key(row: dict) -> str:
    """A premise's identity across passes (`line|statement`), as the wait and Issue episodes compare it."""
    return f"{row.get('line')}|{row.get('statement')}"


def timed_out_premise(row: dict) -> bool:
    """Whether a reviewed premise row is `unrunnable` because its check was killed at `check_timeout_s`."""
    return row.get("outcome") == "unrunnable" and bool((row.get("check") or {}).get("timed_out"))


def premise_timeout_streaks(events: list, task_id: str) -> dict:
    """`all_premise_timeout_streaks` for one task, `{}` when it has none."""
    return all_premise_timeout_streaks(events).get(task_id, {})


def all_premise_timeout_streaks(events: list) -> dict:
    """SEL-072 (REVIEW-003 F-20): `{task_id: {premise_key: n}}`, the consecutive passes on which each of a task's premise
    checks timed out, for every task with a streak (SEL-358: one reading of the store answers for all of them). It is read
    from the task's newest `premise_timed_out` record after its newest launch. A record with empty `counts` (a pass on
    which every check gave a reading) ends every streak of the task, and a launch ends the episode.

    A `premise_false` refusal is the escalation of the premises it names (its `false` rows): it ends THEIR counts, so
    once its Issue is resolved a timeout of one of them starts a new count. SEL-077 (REVIEW-004 F-05): it ended every
    premise's count, so premise B's consecutive timeouts started again whenever an unrelated premise A was refused
    false, and B's escalation was put off by A's. Each premise's streak is its own count, as each Kubernetes probe's
    `failureThreshold` counts that probe's consecutive failures alone (AD-038 ADDENDUM 21's prior art). A refusal
    recorded without `false` rows cannot say whose escalation it was, so it still ends every count."""
    streaks: dict = {}
    for e in events:
        p = e.get("payload") or {}
        tid = p.get("task_id")
        if e.get("event_type") == EVENT_PREMISE_TIMED_OUT:
            streaks[tid] = dict(p.get("counts") or {})
        elif e.get("event_type") == "dispatch_launched":
            streaks.pop(tid, None)
        elif e.get("event_type") == "dispatch_refused" and p.get("reason") == REFUSED_PREMISE_FALSE:
            named = p.get("false")
            if not named:
                streaks.pop(tid, None)
            for row in named or []:
                streaks.get(tid, {}).pop(premise_key(row), None)
    return {tid: counts for tid, counts in streaks.items() if counts}


def is_wait_premise(premises: list, row: dict) -> bool:
    """Whether a recorded false premise `row` (line and statement) is a `check:` premise marked `at: launch` in the
    task file's current `premises`: one AD-038-R47 reads as a wait. c13 uses it to release a task held by an Issue
    station (a) filed for such a premise before R47 (SEL-061's Issue 0e13405d).

    SEL-070 (REVIEW-002 F-03): only a row recorded `false` (its check ran and failed) reads as a wait. An `unrunnable`
    row is a defect R47 never made a wait, and a `wait_expired` row is a wait that ended; releasing either made station
    (a) refuse it again and file a fresh Issue on every pass."""
    if row.get("outcome") != "false":
        return False
    return any(p.get("kind") == "check" and p.get("at") == "launch" and p.get("statement") == row.get("statement")
               for p in premises)


# ------------------------------------------------------------------------------------------- R8's chart

def xmr_limits(values: list) -> dict:
    """Wheeler's individuals chart: centre line the mean, natural process limits mean ± 2.66 × the mean moving
    range (2.66 = 3 / d2, d2 = 1.128 for subgroups of 2)."""
    mean = sum(values) / len(values)
    mr = [abs(b - a) for a, b in zip(values, values[1:])]
    mr_bar = sum(mr) / len(mr) if mr else 0.0
    return {"mean": round(mean, 4), "mr_bar": round(mr_bar, 4), "unpl": round(mean + 2.66 * mr_bar, 4),
            "lnpl": round(mean - 2.66 * mr_bar, 4)}


def chart(events: list, project: str, seed: list | None = None, min_points: int = 10) -> dict:
    """AD-037-R8's per-project reading: premise-false rate, first-article reject rate, milestone defect rate, CPI
    per task and huddles per task, from the event store, plus seed rows (tasks measured before the stations ran,
    CPI only). A first reading is reported, not gated."""
    def n(kind, pred=lambda p: True):
        return [e for e in events if e.get("event_type") == kind and pred(e.get("payload") or {})]

    reviews = n("dispatch_launched", lambda p: "premises" in p) + n(
        "dispatch_refused", lambda p: p.get("reason") in (REFUSED_PREMISE_FALSE, REFUSED_ENVIRONMENT_IN_FLIGHT))
    premise_false = n("dispatch_refused", lambda p: p.get("reason") == REFUSED_PREMISE_FALSE)
    articles = n(EVENT_FIRST_ARTICLE)
    rejects = n(EVENT_SESSION_STOP, lambda p: p.get("station") == "first_article")
    milestones = n(EVENT_MILESTONE)
    defects = [m for m in milestones if (m.get("payload") or {}).get("defect")]

    def rate(k, d):
        return {"k": len(k), "n": len(d), "rate": round(len(k) / len(d), 4) if d else None}

    by_task: dict[str, dict] = {}
    for m in milestones:
        p = m["payload"]
        row = by_task.setdefault(p["task_id"], {"task": p["task_id"][:8], "project": project, "source": "milestone"})
        row.update({"estimate": p.get("estimate"), "actual_tokens": p.get("tokens"), "cpi": p.get("cpi"),
                    "earned": p.get("earned"),
                    "inspection_share": (p.get("inspection") or {}).get("share_of_estimate")})
    for h in n(EVENT_HUDDLE):
        tid = (h.get("payload") or {}).get("task_id")
        if tid:
            by_task.setdefault(tid, {"task": tid[:8], "project": project, "source": "huddle"})
            by_task[tid]["huddles"] = by_task[tid].get("huddles", 0) + 1
    rows = list(seed or []) + list(by_task.values())
    cpis = [r["cpi"] for r in rows if isinstance(r.get("cpi"), (int, float))]
    individuals = ({"drawn": True, "n": len(cpis), **xmr_limits(cpis)} if len(cpis) >= min_points
                   else {"drawn": False, "n": len(cpis), "needs": min_points})
    return {"project": project, "premise_false_rate": rate(premise_false, reviews),
            "first_article_reject_rate": rate(rejects, articles), "milestone_defect_rate": rate(defects, milestones),
            "tasks": rows, "huddles": len(n(EVENT_HUDDLE)), "individuals_chart": individuals,
            "classifier": classifier_per_launch(events)}


def classifier_per_launch(events: list) -> list:
    """FRICTION-002 Part D step 2: per launch, its permission mode, how many actions the auto-mode classifier blocked
    (`classifier_block`) and whether its breaker stopped the session (`session_stop` from station `classifier`).
    A launch in another mode is listed with its mode, so a zero is never read as "auto mode blocked nothing"."""
    rows, by_child = [], {}
    for e in events:
        p = e.get("payload") or {}
        if e.get("event_type") == "dispatch_launched":
            row = {"task": (p.get("task_id") or "")[:8], "task_id": p.get("task_id"),
                   "child_session_id": p.get("child_session_id"), "launched_at": p.get("launched_at"),
                   "permission_mode": p.get("permission_mode"), "blocks": 0, "breaker": False}
            rows.append(row)
            if p.get("child_session_id"):
                by_child[p["child_session_id"]] = row
        elif e.get("event_type") == EVENT_CLASSIFIER_BLOCK and p.get("child_session_id") in by_child:
            by_child[p["child_session_id"]]["blocks"] += 1
        elif e.get("event_type") == EVENT_SESSION_STOP and p.get("station") == "classifier":
            for row in reversed(rows):
                if row["task_id"] == p.get("task_id"):
                    row["breaker"] = True
                    break
    return rows


def load_seed(path: Path) -> list:
    """The pre-station CPI rows (`qc.chart_seed`): each `{task, project, estimate, actual, basis}`; CPI is
    estimate over actual, the completed task's earned value (1.0) over its actual share."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    rows = []
    for r in data.get("tasks") or []:
        est, act = float(r["estimate"]), float(r["actual"])
        rows.append({"task": r["task"], "project": r["project"], "source": "seed", "estimate": est,
                     "actual_tokens": act, "ratio": round(act / est, 4), "cpi": round(est / act, 4),
                     "lower_bound": bool(r.get("lower_bound")), "basis": r.get("basis")})
    return rows


#: The registration refusal for a task with no readable `**Parts:**` header (QC-002 Part A step 4).
PARTS_REFUSAL = "parts_undeclared"


def parts_baseline(project_dir: Path, config: dict) -> set[str]:
    """Task paths registered before QC-002's merge (`qc.parts_baseline` in seldon.yaml), which are not re-checked,
    as `criterion_unmarked`'s baseline is (QC-001 Part E)."""
    rel = ((config or {}).get("qc") or {}).get("parts_baseline")
    if not rel:
        return set()
    path = Path(project_dir) / rel
    if not path.is_file():
        raise FileNotFoundError(f"seldon.yaml qc.parts_baseline names {path}, which does not exist")
    return {ln.strip() for ln in path.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.lstrip().startswith("#")}


def parts_registration_refusal(task_path: Path, project_dir: Path, config: dict) -> str | None:
    """`parts_undeclared` for a task with no `**Parts:**` header, or one that does not parse; None otherwise.

    A check that needs a shell is not this gate's: `checks_registration_refusal` refuses it in every project (SEL-146;
    SEL-110 had put it here, after this gate's return for a project with no baseline, REVIEW-013 F-02).

    Without the header station (c) has no planned shares and CPI cannot be computed (AD-037-R6 c).

    A project is held to the gate once it names its baseline (`qc.parts_baseline`), because absence is the refusal:
    a project whose registered tasks were never listed would have every one of them refused at once. Seldon names
    its baseline in QC-002; each other project opts in by writing its own from its own graph."""
    if not ((config or {}).get("qc") or {}).get("parts_baseline"):
        return None
    try:
        rel = str(Path(task_path).resolve().relative_to(Path(project_dir).resolve()))
    except ValueError:
        rel = str(task_path)
    if rel in parts_baseline(project_dir, config):
        return None
    text = Path(task_path).read_text(encoding="utf-8", errors="replace")
    parsed = parse_parts(text)
    if parsed["declared"] and not parsed["error"]:
        # SEL-065 (factory b251a249, AD-037-R24): a declared Part whose checks no station would run is refused too.
        return parts_section_refusal(text)
    why = parsed["error"] or "no `**Parts:**` header"
    return (f"{PARTS_REFUSAL}: {why}. A task lists each Part's share of its estimate, e.g. "
            f"`**Parts:** A 0.35, B 0.25, C 0.25, D 0.15.`, so station (c) can compute CPI (AD-037-R6 c, QC-002). "
            f"The header is read from this file only: an addendum cannot supply it, so a committed file that lacks "
            f"it is re-filed as a new task file (AD-038-R11)")


#: AD-038-R5's refusal at registration: a `check:` premise that is false when the task is registered.
PREMISE_REGISTRATION_REFUSAL = "premise_false"
#: SEL-040 Part D (AD-038-R28): a premise that says only that a predecessor the After header names has finished.
PREMISE_RESTATES_AFTER = "premise_restates_after"
#: What a premise says when it states a predecessor FINISHED rather than something about its output. Matched,
#: case-insensitively, in the premise's statement or command together with the predecessor's stem or number.
_FINISHED_WORDS_RE = re.compile(r"\bRESULT\b|\bcomplet(?:e|ed|es|ion)\b|\bfinish(?:ed|es)?\b|\bmerged\b|\bdone\b",
                                re.IGNORECASE)


def after_restating_premises(text: str) -> list:
    """The premises that only restate the `**After:**` header (AD-038-R28): each names a predecessor the header lists
    (its file stem or its number, e.g. `HB-189`) and says it finished (`RESULT`, complete, finished, merged, done).

    A premise about what the predecessor PRODUCED (an export, a table) names the predecessor but not its finishing,
    and is kept: that is a fact worth checking, at launch. hazbrief HB-192's premise "HB-189's RESULT exists" is the
    case (2026-11-16), refused at registration while HB-189 ran."""
    from seldon.core import dispatch as D
    from seldon.core import numbering

    parsed = D.parse_after(D._header_value(text, D.HEADER_AFTER))
    if parsed["kind"] != "refs":
        return []
    names = set()
    for ref in parsed["refs"]:
        stem = ref.split(":", 1)[1] if ":" in ref else ref
        names.add(stem.lower())
        tok = numbering.file_token(stem + ".md")
        if tok is not None:
            names.add(tok.identity.lower())
    out = []
    for p in parse_premises(text)["premises"]:
        said = " ".join(str(p.get(k) or "") for k in ("statement", "command", "why"))
        low = said.lower()
        if any(re.search(r"(?<![A-Za-z0-9])" + re.escape(n) + r"(?![0-9])", low) for n in names) \
                and _FINISHED_WORDS_RE.search(said):
            out.append(p)
    return out


def premises_registration_refusal(task_path: Path, project_dir: Path, config: dict,
                                  run: Callable[..., dict] = run_check) -> str | None:
    """AD-038-R5: run the task's `check:` premises at registration; None when every one holds.

    A false, unrunnable or unreadable premise refuses with each command's exit and the tail of its output, so the
    author sees it in the same turn (SQ-016 waited 19 hours at the dispatcher for a one-line path error). Run in the
    registering project with station (a)'s timeout. Dispatch keeps its own review: the environment may change between.
    `judgment:` premises are not evaluated here either (station (a) lists them for the R2 checker).
    """
    text = Path(task_path).read_text(encoding="utf-8", errors="replace")
    parsed = parse_premises(text)
    if not parsed["declared"]:
        return None
    # SEL-110 (AD-037-R24 as amended): a premise is run by exec too (AD-038-R5), so one that needs a shell is refused before it
    # runs, every one of them, `at: launch` included. AD-038-R18's sh_c rule is this refusal's mechanical retry.
    shell = check_shell_refusal([p["command"] for p in parsed["premises"] if p["kind"] == "check"], what="premise")
    if shell:
        return shell
    restated = after_restating_premises(text)
    if restated:
        return (f"{PREMISE_RESTATES_AFTER}: {len(restated)} premise(s) only restate that a task this one is After has "
                f"finished: " + "; ".join(f"line {r['line']}: {r['statement']}" for r in restated)
                + ". The `**After:**` header already carries that: the dispatcher holds this task until each "
                  "predecessor completes (and its OODA, AD-038-R16). Drop the premise; a fact about the predecessor's "
                  "OUTPUT can stay as a premise marked `| at: launch` (AD-038-R28)")
    try:
        scfg = load_stations_config((config or {}).get("dispatch") or {}, Path(project_dir))
    except StationsConfigError:
        scfg = dict(STATIONS_DEFAULTS)
    review = review_premises(Path(project_dir), text, scfg, run=run, stage="registration")
    if review["ok"]:
        return None
    lines = []
    for r in review["false"]:
        chk = r.get("check") or {}
        tail = " ".join((chk.get("tail") or "").split())[-300:]
        lines.append(f"`{r.get('command') or r.get('statement')}` is {r['outcome']}"
                     + (f" (exit {chk.get('exit')})" if chk else "") + (f": {tail}" if tail else "")
                     + f" [premise: {r.get('statement')}]")
    return (f"{PREMISE_REGISTRATION_REFUSAL}: {len(lines)} premise(s) do not hold at registration (AD-038-R5): "
            + "; ".join(lines))


def stations_live() -> dict:
    """AD-037-R9's first precondition, read from the code path: each station's records are written by a function
    that exists here. `tests/test_dispatch_parallel_held.py` drives each one."""
    import seldon.core.dispatch as D
    from seldon.commands import dispatch as cmd
    from seldon.commands import dispatch_stations as st
    from seldon.commands import dispatch_worktree as wt
    live = {
        "a": (hasattr(cmd, "_premise_review") and REFUSED_PREMISE_FALSE in D.REFUSAL_REASONS
              and REFUSED_ENVIRONMENT_IN_FLIGHT in D.REFUSAL_REASONS),
        "b": hasattr(st, "first_article_command") and hasattr(st, "inspect_in_flight"),
        "c": hasattr(st, "part_complete_command") and hasattr(st, "holder_inspector"),
        "d": all(hasattr(st, n) for n in ("stop_command", "huddle_command", "boundary_command", "record_reap")),
        # SEL-068: the parallel supervisor (SEL-004) inspects its session with the serial holder's inspector. Its
        # session's records reach the primary's store (AD-038-R4 for part-complete, boundary and first-article;
        # AD-037-R25 for stop and huddle), and `dispatch_worktree._supervise` builds its `_run` inspector from
        # `SUPERVISOR_INSPECTOR`. Parallel dispatch is what R9 gates, so this reads that binding.
        "worktree": getattr(wt, "SUPERVISOR_INSPECTOR", None) is st.holder_inspector,
    }
    # SEL-204 (AD-037-R36): whether both launchers take the reading after their session exits. Reported beside R9's
    # precondition, not part of it: a reading is a row, and its absence holds no dispatch (F-079).
    exited = getattr(wt, "SUPERVISOR_EXIT_INSPECTOR", None) is getattr(st, "inspect_after_exit", object())
    return {**live, "all": all(live.values()), "exited": exited}
